"""Collection names are unique within one user's account, ignoring capital letters."""

import pytest

from cats.forms import CollectionForm
from cats.models import Collection

pytestmark = pytest.mark.django_db


def test_a_name_matching_one_of_my_collections_ignoring_case_is_rejected(django_user_model):
    ally = django_user_model.objects.create_user("ally")
    sam = django_user_model.objects.create_user("sam")
    Collection.objects.create(user=ally, name="Kittens")

    mine = CollectionForm({"name": "  kittens "}, user=ally)
    theirs = CollectionForm({"name": "kittens"}, user=sam)

    assert not mine.is_valid()
    assert mine.errors["name"] == ["You already have a collection named “Kittens”."]
    assert theirs.is_valid()
