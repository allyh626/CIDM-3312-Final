"""The collection API: the signed-in user's named collections."""

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.models import Collection, SavedCat
from cats.saving import save_cat
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db


@pytest.fixture
def ally(client, django_user_model):
    user = django_user_model.objects.create_user("ally", password="pw-12345-long")
    client.force_login(user)
    return user


def test_create_read_rename_and_delete(client, ally):
    url = reverse("api:collection-list")

    created = client.post(url, {"name": "Kittens"}, content_type="application/json")
    pk = created.json()["id"]
    detail = reverse("api:collection-detail", args=[pk])
    read = client.get(detail)
    renamed = client.patch(detail, {"name": "Kittens to visit"}, content_type="application/json")
    deleted = client.delete(detail)

    assert created.status_code == 201
    assert created.json() == {"id": pk, "name": "Kittens", "saved_cats": []}
    assert read.json()["name"] == "Kittens"
    assert renamed.status_code == 200 and renamed.json()["name"] == "Kittens to visit"
    assert deleted.status_code == 204
    assert not Collection.objects.exists()


def test_a_name_matching_another_of_mine_ignoring_case_is_a_400_on_name(
    client, ally, django_user_model
):
    Collection.objects.create(user=ally, name="Kittens")
    saturday = Collection.objects.create(user=ally, name="Saturday")
    # Another user's names don't clash with mine.
    Collection.objects.create(user=django_user_model.objects.create_user("sam"), name="Seniors")

    created = client.post(
        reverse("api:collection-list"), {"name": "KITTENS"}, content_type="application/json"
    )
    renamed = client.patch(
        reverse("api:collection-detail", args=[saturday.pk]),
        {"name": "kittens"},
        content_type="application/json",
    )
    recased = client.patch(
        reverse("api:collection-detail", args=[saturday.pk]),
        {"name": "SATURDAY"},
        content_type="application/json",
    )
    theirs = client.post(
        reverse("api:collection-list"), {"name": "seniors"}, content_type="application/json"
    )

    assert created.status_code == 400
    assert created.json() == {"name": ["You already have a collection named “Kittens”."]}
    assert renamed.status_code == 400 and "name" in renamed.json()
    assert recased.status_code == 200
    assert theirs.status_code == 201


def test_a_collection_lists_its_saved_cats_and_deleting_it_keeps_them_saved(client, feed, ally):
    feed.get(API_URL, json=[feed_row("A1")])
    saved = save_cat(ally, "A1")
    kittens = Collection.objects.create(user=ally, name="Kittens")
    kittens.saved_cats.add(saved)
    detail = reverse("api:collection-detail", args=[kittens.pk])

    assert client.get(detail).json()["saved_cats"] == [saved.pk]
    client.delete(detail)

    assert SavedCat.objects.filter(pk=saved.pk).exists()


def test_the_list_holds_10_and_a_bad_page_clamps(client, ally):
    for n in range(12):
        Collection.objects.create(user=ally, name=f"List {n:02}")
    url = reverse("api:collection-list")

    first = client.get(url).json()
    past_end = client.get(url + "?page=5").json()

    assert first["count"] == 12 and len(first["results"]) == 10
    assert [c["name"] for c in past_end["results"]] == ["List 10", "List 11"]
