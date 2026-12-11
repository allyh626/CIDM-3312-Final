"""JSON shapes for the API."""

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from .forms import NOTE_MAX_LENGTH, CollectionForm
from .models import Collection, SavedCat
from .saving import CollectionGone, SaveError, save_cat


class ListedCatSerializer(serializers.Serializer):
    """One cat as the shelter lists it now (a ListedCat from the cached feed). Read-only."""

    animal_id = serializers.CharField()
    name = serializers.CharField()
    age = serializers.CharField(source="age_text")
    age_months = serializers.IntegerField(allow_null=True)
    age_group = serializers.CharField(allow_null=True)
    age_group_label = serializers.CharField()
    sex_code = serializers.CharField()
    sex = serializers.CharField(source="sex_label")
    breed = serializers.CharField()
    coat = serializers.CharField(allow_null=True)
    color = serializers.CharField()
    color_families = serializers.ListField(child=serializers.CharField())
    photo_url = serializers.CharField(allow_null=True)
    listing_url = serializers.CharField()
    arrived = serializers.DateField(allow_null=True)


class SavedCatSnapshotSerializer(serializers.Serializer):
    """A saved cat's stored details (the shared Cat row), as last seen in the feed."""

    animal_id = serializers.CharField()
    name = serializers.CharField()
    age = serializers.CharField(source="age_text")
    sex = serializers.CharField()
    breed = serializers.CharField()
    color = serializers.CharField()
    photo_url = serializers.CharField()
    arrived = serializers.DateField()
    status = serializers.CharField()
    status_label = serializers.CharField(source="get_status_display")
    last_checked = serializers.DateTimeField()


class MyCollectionsField(serializers.PrimaryKeyRelatedField):
    """Collection IDs, from the requesting user's own collections only."""

    def get_queryset(self):
        return Collection.objects.filter(user=self.context["request"].user)


class SavedCatSerializer(serializers.ModelSerializer):
    """One of the user's saved cats. Created from an animal ID alone: the server fills in
    the cat's details from the shelter's feed."""

    animal_id = serializers.CharField(write_only=True, max_length=20)
    cat = SavedCatSnapshotSerializer(read_only=True)
    note = serializers.CharField(required=False, allow_blank=True, max_length=NOTE_MAX_LENGTH)
    collections = MyCollectionsField(many=True, required=False)

    class Meta:
        model = SavedCat
        fields = ["id", "animal_id", "cat", "note", "note_edited", "collections", "saved_at"]
        read_only_fields = ["note_edited", "saved_at"]

    def create(self, validated_data):
        """Save the cat through the same function as the Save button.

        A duplicate or a cat that has left the shelter is a 400 on animal_id; a feed
        failure (FeedError) is left for the API's handler, which makes it a 503.
        """
        try:
            saved = save_cat(
                self.context["request"].user,
                validated_data["animal_id"],
                collections=validated_data.get("collections", ()),
            )
        except CollectionGone as exc:
            raise serializers.ValidationError({"collections": [str(exc)]}) from exc
        except SaveError as exc:
            raise serializers.ValidationError({"animal_id": [str(exc)]}) from exc
        note = validated_data.get("note", "")
        if note:
            saved.note = note
            saved.note_edited = timezone.now()
            saved.save(update_fields=["note", "note_edited"])
        return saved

    def update(self, instance, validated_data):
        """Change only the fields sent. The cat itself can't be swapped for another.

        As on the saved cat's page, the edited time records a change to the note's text,
        not every update.
        """
        validated_data.pop("animal_id", None)
        if "note" in validated_data and validated_data["note"] != instance.note:
            instance.note_edited = timezone.now()
        with transaction.atomic():
            if "collections" in validated_data:
                # Lock the chosen collections so none can be deleted mid-update, as save_cat
                # does; one deleted since validation (say, in another tab) is a 400.
                ids = {collection.pk for collection in validated_data["collections"]}
                found = Collection.objects.select_for_update().filter(
                    pk__in=ids, user=instance.user
                )
                if found.count() != len(ids):
                    raise serializers.ValidationError({"collections": [str(CollectionGone())]})
            return super().update(instance, validated_data)


class CollectionSerializer(serializers.ModelSerializer):
    """One of the user's named collections. saved_cats lists its saved cats' IDs; cats are
    added and removed through each saved cat's collections."""

    class Meta:
        model = Collection
        fields = ["id", "name", "saved_cats"]
        read_only_fields = ["saved_cats"]

    def validate_name(self, name):
        # The serializer has no user field, so DRF can't check the database constraint
        # itself: check the user's own names, ignoring case, as the page form does.
        clash = (
            Collection.objects.filter(user=self.context["request"].user, name__iexact=name)
            .exclude(pk=getattr(self.instance, "pk", None))
            .first()
        )
        if clash is not None:
            raise serializers.ValidationError(CollectionForm.duplicate_message(clash.name))
        return name

    def save(self, **kwargs):
        """Save, or a 400 on name when another request took the name a moment ago."""
        try:
            with transaction.atomic():
                return super().save(**kwargs)
        except IntegrityError as exc:
            message = CollectionForm.duplicate_message(self.validated_data["name"])
            raise serializers.ValidationError({"name": [message]}) from exc
