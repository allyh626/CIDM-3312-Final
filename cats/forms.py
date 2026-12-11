from django import forms
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Collection, SavedCat

NOTE_MAX_LENGTH = 5000


class NoteForm(forms.ModelForm):
    """The one note on a saved cat. Blank is allowed and stored as an empty string."""

    note = forms.CharField(
        label="Your note",
        required=False,
        max_length=NOTE_MAX_LENGTH,
        widget=forms.Textarea(attrs={"rows": 5}),
    )

    class Meta:
        model = SavedCat
        fields = ["note"]

    def save(self, commit=True):
        # The edited time records a change to the note's text, not every submit.
        if "note" in self.changed_data:
            self.instance.note_edited = timezone.now()
        return super().save(commit)


class CollectionForm(forms.ModelForm):
    """Create or rename one of the user's collections."""

    class Meta:
        model = Collection
        fields = ["name"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user

    def clean_name(self):
        # The form has no user field, so Django skips the database constraint here:
        # check the user's own names, ignoring case, before saving.
        name = self.cleaned_data["name"]
        clash = (
            Collection.objects.filter(user=self.instance.user, name__iexact=name)
            .exclude(pk=self.instance.pk)
            .first()
        )
        if clash is not None:
            raise forms.ValidationError(self.duplicate_message(clash.name))
        return name

    @staticmethod
    def duplicate_message(name):
        return f"You already have a collection named “{name}”."

    def save(self, commit=True):
        """Save, or return None with a name error when another tab took the name a moment ago.

        clean_name checks first, but two requests can both pass it; the database
        constraint then refuses the second, and that becomes the same form error.
        """
        try:
            with transaction.atomic():
                return super().save(commit)
        except IntegrityError:
            self.add_error("name", self.duplicate_message(self.cleaned_data["name"]))
            return None


def my_collections_field(user, label):
    """A multi-select of the user's own collections only. Any other ID is an invalid choice."""
    return forms.ModelMultipleChoiceField(
        queryset=Collection.objects.filter(user=user),
        required=False,
        label=label,
        widget=forms.CheckboxSelectMultiple,
    )


class SavedCatCollectionsForm(forms.Form):
    """Which of the user's collections a saved cat is in. None is fine."""

    def __init__(self, *args, saved_cat, **kwargs):
        super().__init__(*args, **kwargs)
        self.saved_cat = saved_cat
        self.fields["collections"] = my_collections_field(saved_cat.user, "Collections")
        if not self.is_bound:
            self.initial["collections"] = list(saved_cat.collections.all())

    def save(self):
        self.saved_cat.collections.set(self.cleaned_data["collections"])


class SaveCatForm(forms.Form):
    """The Save button's optional choice of the user's collections. Choosing none is fine."""

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["collections"] = my_collections_field(user, "Add to collections (optional)")
