"""A saved cat's page changes which of the user's collections it belongs to."""

import pytest
from django.urls import reverse

from cats.models import Cat, Collection, SavedCat

pytestmark = pytest.mark.django_db


def test_the_saved_cat_page_changes_collections_and_accepts_only_my_own(
    empty_feed, client, django_user_model
):
    ally = django_user_model.objects.create_user("ally")
    sam = django_user_model.objects.create_user("sam")
    kittens = Collection.objects.create(user=ally, name="Kittens")
    saturday = Collection.objects.create(user=ally, name="Visit Saturday")
    sams = Collection.objects.create(user=sam, name="Sam's list")
    saved = SavedCat.objects.create(
        user=ally, cat=Cat.objects.create(animal_id="A544735", name="Roman"), note="Shy"
    )
    saved.collections.add(kittens)
    page = reverse("cats:saved-cat", args=[saved.pk])
    client.force_login(ally)

    changed = client.post(page, {"form": "collections", "collections": [saturday.pk]})
    after_change = set(saved.collections.all())
    refused = client.post(page, {"form": "collections", "collections": [kittens.pk, sams.pk]})

    assert changed.status_code == 302
    assert after_change == {saturday}
    assert refused.status_code == 200
    assert "not one of the available choices" in refused.content.decode()
    assert set(saved.collections.all()) == {saturday}
    assert set(sams.saved_cats.all()) == set()
    saved.refresh_from_db()
    assert saved.note == "Shy"
