"""JSON shapes for the API."""

from rest_framework import serializers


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
