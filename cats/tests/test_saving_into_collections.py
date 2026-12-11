"""Saving a cat can put it straight into any of the user's collections, or none."""

import pytest

from cats.feed import API_URL
from cats.models import Collection
from cats.saving import save_cat
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db


def test_a_cat_can_be_saved_into_zero_one_or_several_collections(feed, django_user_model):
    feed.get(API_URL, json=[feed_row("A1"), feed_row("A2"), feed_row("A3")])
    ally = django_user_model.objects.create_user("ally")
    kittens = Collection.objects.create(user=ally, name="Kittens")
    saturday = Collection.objects.create(user=ally, name="Visit Saturday")

    none = save_cat(ally, "A1")
    one = save_cat(ally, "A2", collections=[kittens])
    several = save_cat(ally, "A3", collections=[kittens, saturday])

    assert set(none.collections.all()) == set()
    assert set(one.collections.all()) == {kittens}
    assert set(several.collections.all()) == {kittens, saturday}
    assert set(ally.saved_cats.all()) == {none, one, several}
