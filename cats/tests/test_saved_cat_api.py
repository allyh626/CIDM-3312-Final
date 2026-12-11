"""The saved-cat API: the signed-in user's saved cats, through the same functions as the pages."""

from datetime import UTC, datetime

import pytest
import responses
from django.core.cache import cache
from django.urls import reverse
from rest_framework.exceptions import ValidationError

from cats.feed import API_URL, UNAVAILABLE
from cats.models import Cat, Collection, SavedCat
from cats.saving import NOT_LISTED, save_cat
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db


@pytest.fixture
def ally(client, django_user_model):
    user = django_user_model.objects.create_user("ally", password="pw-12345-long")
    client.force_login(user)
    return user


def roman():
    return feed_row(
        "A544735",
        petname="*ROMAN",
        petage="1 YEAR 6 MONTHS",
        sex="S",
        breed="DOMESTIC LH",
        color="BRN TABBY / WHITE",
        indate="2026-11-03T00:00:00.000",
    )


def test_saving_needs_only_an_animal_id_and_refuses_a_duplicate_or_a_cat_that_has_left(
    client, feed, ally
):
    feed.get(API_URL, json=[roman()])
    url = reverse("api:saved-cat-list")

    created = client.post(url, {"animal_id": "A544735"}, content_type="application/json")
    duplicate = client.post(url, {"animal_id": "A544735"}, content_type="application/json")
    gone = client.post(url, {"animal_id": "A999999"}, content_type="application/json")

    assert created.status_code == 201
    cat = created.json()["cat"]
    assert cat["animal_id"] == "A544735"
    assert cat["name"] == "Roman"
    assert cat["age"] == "1 year 6 months"
    assert cat["sex"] == "Female (spayed)"
    assert cat["breed"] == "Domestic Longhair"
    assert cat["color"] == "Brown Tabby / White"
    assert cat["arrived"] == "2026-11-03"
    assert cat["photo_url"].startswith("https://petharbor.com/")
    assert cat["status_label"] == "Available"
    assert created.json()["note"] == ""
    assert created.json()["collections"] == []

    assert duplicate.status_code == 400
    assert duplicate.json() == {
        "animal_id": ["You've already saved Roman, so nothing new was added."]
    }
    assert gone.status_code == 400
    assert gone.json() == {"animal_id": [NOT_LISTED]}
    assert SavedCat.objects.filter(user=ally).count() == 1
    assert Cat.objects.count() == 1


def test_a_partial_update_changes_only_what_was_sent_and_dates_only_a_changed_note(
    client, feed, ally
):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")
    first_edit = datetime(2026, 12, 1, 15, 0, tzinfo=UTC)
    SavedCat.objects.filter(pk=saved.pk).update(note="Shy at first", note_edited=first_edit)
    kittens = Collection.objects.create(user=ally, name="Kittens to visit")
    url = reverse("api:saved-cat-detail", args=[saved.pk])

    def patch(data):
        response = client.patch(url, data, content_type="application/json")
        assert response.status_code == 200
        saved.refresh_from_db()
        return response.json()

    # Collections only: the note and its date stay as they were.
    patch({"collections": [kittens.pk]})
    assert list(saved.collections.all()) == [kittens]
    assert saved.note == "Shy at first"
    assert saved.note_edited == first_edit

    # The same note text again: not an edit, so the date stays.
    patch({"note": "Shy at first"})
    assert saved.note_edited == first_edit

    # A changed note gets a new date, and the collections sent earlier are kept.
    body = patch({"note": "Purred on the second visit"})
    assert saved.note == "Purred on the second visit"
    assert saved.note_edited > first_edit
    assert list(saved.collections.all()) == [kittens]
    assert body["collections"] == [kittens.pk]
    assert body["note"] == "Purred on the second visit"


def test_reading_a_saved_cat_checks_it_against_the_feed_or_is_a_503_when_the_feed_is_down(
    client, feed, ally
):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")
    url = reverse("api:saved-cat-detail", args=[saved.pk])
    # Roman has left the shelter: the next read of the list no longer has him.
    cache.clear()
    feed.replace(responses.GET, API_URL, json=[feed_row("A1")])

    checked = client.get(url)

    assert checked.status_code == 200
    cat = checked.json()["cat"]
    assert cat["status"] == "gone"
    assert cat["status_label"] == "No longer listed"
    assert cat["name"] == "Roman"  # The snapshot is kept.

    # Now the feed is down.
    cache.clear()
    feed.replace(responses.GET, API_URL, status=503)
    client.raise_request_exception = False

    down = client.get(url)

    assert down.status_code == 503
    assert down.json() == {"detail": UNAVAILABLE}


# --- Creating ---------------------------------------------------------------------------


def test_saving_with_a_note_and_collections_stores_both(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    kittens = Collection.objects.create(user=ally, name="Kittens")
    saturday = Collection.objects.create(user=ally, name="Saturday")

    response = client.post(
        reverse("api:saved-cat-list"),
        {"animal_id": "A544735", "note": "Ask about FIV", "collections": [kittens.pk, saturday.pk]},
        content_type="application/json",
    )

    assert response.status_code == 201
    saved = SavedCat.objects.get()
    assert saved.note == "Ask about FIV"
    assert saved.note_edited is not None
    assert set(saved.collections.all()) == {kittens, saturday}


def test_saving_into_another_users_collection_is_refused(client, feed, ally, django_user_model):
    feed.get(API_URL, json=[roman()])
    sam = django_user_model.objects.create_user("sam")
    theirs = Collection.objects.create(user=sam, name="Sam's")

    response = client.post(
        reverse("api:saved-cat-list"),
        {"animal_id": "A544735", "collections": [theirs.pk]},
        content_type="application/json",
    )

    assert response.status_code == 400
    assert "collections" in response.json()
    assert not SavedCat.objects.exists()


def test_saving_while_the_feed_is_down_is_a_503(client, feed, ally):
    feed.get(API_URL, status=500)
    client.raise_request_exception = False

    response = client.post(
        reverse("api:saved-cat-list"), {"animal_id": "A544735"}, content_type="application/json"
    )

    assert response.status_code == 503
    assert response.json() == {"detail": UNAVAILABLE}
    assert not SavedCat.objects.exists()


def test_a_missing_animal_id_or_too_long_note_names_the_field(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    url = reverse("api:saved-cat-list")

    missing = client.post(url, {}, content_type="application/json")
    long_note = client.post(
        url, {"animal_id": "A544735", "note": "x" * 5001}, content_type="application/json"
    )

    assert missing.status_code == 400 and "animal_id" in missing.json()
    assert long_note.status_code == 400 and "note" in long_note.json()


# --- Updating and deleting --------------------------------------------------------------


def test_a_patch_cannot_swap_the_cat_and_put_is_not_offered(client, feed, ally):
    feed.get(API_URL, json=[roman(), feed_row("A1")])
    saved = save_cat(ally, "A544735")
    url = reverse("api:saved-cat-detail", args=[saved.pk])

    patched = client.patch(url, {"animal_id": "A1"}, content_type="application/json")
    put = client.put(url, {"animal_id": "A1"}, content_type="application/json")

    assert patched.status_code == 200
    saved.refresh_from_db()
    assert saved.cat.animal_id == "A544735"
    assert put.status_code == 405


def test_deleting_a_saved_cat_keeps_the_shared_cat(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")

    response = client.delete(reverse("api:saved-cat-detail", args=[saved.pk]))

    assert response.status_code == 204
    assert not SavedCat.objects.exists()
    assert Cat.objects.count() == 1


# --- Listing ----------------------------------------------------------------------------


def save_several(user, count):
    """Save count cats (A001…), each saved a minute after the one before."""
    saved = []
    for n in range(1, count + 1):
        item = save_cat(user, f"A{n:03}")
        SavedCat.objects.filter(pk=item.pk).update(
            saved_at=datetime(2026, 12, 1, 12, n % 60, tzinfo=UTC)
        )
        saved.append(item)
    return saved


def ids(response):
    return [item["cat"]["animal_id"] for item in response.json()["results"]]


def test_the_list_is_checked_filtered_by_status_and_sorted(client, feed, ally):
    feed.get(API_URL, json=[feed_row("A001", petname="*ZED"), feed_row("A002", petname="AMY")])
    save_several(ally, 2)
    # A001 leaves the shelter before the list is read.
    cache.clear()
    feed.replace(responses.GET, API_URL, json=[feed_row("A002", petname="AMY")])
    url = reverse("api:saved-cat-list")

    everything = client.get(url)
    gone = client.get(url + "?status=gone")
    by_name = client.get(url + "?sort=name")
    oldest = client.get(url + "?sort=saved-oldest")

    assert everything.json()["check_failed"] is False
    assert ids(everything) == ["A002", "A001"]  # Date saved, newest first.
    assert ids(gone) == ["A001"]
    assert ids(by_name) == ["A002", "A001"]  # Amy, then Zed.
    assert ids(oldest) == ["A001", "A002"]


def test_the_list_filters_by_one_of_my_collections_and_ignores_invalid_values(
    client, feed, ally, django_user_model
):
    feed.get(API_URL, json=[feed_row("A001"), feed_row("A002")])
    first, _second = save_several(ally, 2)
    kittens = Collection.objects.create(user=ally, name="Kittens")
    kittens.saved_cats.add(first)
    theirs = Collection.objects.create(user=django_user_model.objects.create_user("sam"), name="x")
    url = reverse("api:saved-cat-list")

    in_kittens = client.get(url + f"?collection={kittens.pk}")
    invalid = client.get(url + f"?collection={theirs.pk}&status=adopted&sort=random")
    not_a_number = client.get(url + "?collection=abc")

    assert ids(in_kittens) == ["A001"]
    assert invalid.status_code == 200 and ids(invalid) == ["A002", "A001"]
    assert ids(not_a_number) == ["A002", "A001"]


def test_the_list_holds_10_and_a_bad_page_clamps(client, feed, ally):
    feed.get(API_URL, json=[feed_row(f"A{n:03}") for n in range(1, 13)])
    save_several(ally, 12)
    url = reverse("api:saved-cat-list")

    first = client.get(url)
    past_end = client.get(url + "?page=9")
    not_a_number = client.get(url + "?page=x")

    assert first.json()["count"] == 12 and len(ids(first)) == 10
    assert ids(past_end) == ["A002", "A001"]
    assert ids(not_a_number) == ids(first)


def test_the_list_still_works_with_stored_details_when_the_feed_is_down(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    save_cat(ally, "A544735")
    cache.clear()
    feed.replace(responses.GET, API_URL, status=429)

    response = client.get(reverse("api:saved-cat-list"))

    assert response.status_code == 200
    assert response.json()["check_failed"] is True
    assert response.json()["results"][0]["cat"]["name"] == "Roman"
    assert response.json()["results"][0]["cat"]["status"] == "available"


# --- Access -----------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["api:saved-cat-list", "api:collection-list"])
def test_a_visitor_is_refused(client, empty_feed, name):
    assert client.get(reverse(name)).status_code == 403
    assert client.post(reverse(name), {}, content_type="application/json").status_code == 403


def test_another_users_saved_cat_and_collection_are_not_found(
    client, feed, ally, django_user_model
):
    feed.get(API_URL, json=[roman()])
    sam = django_user_model.objects.create_user("sam")
    theirs = save_cat(sam, "A544735")
    their_collection = Collection.objects.create(user=sam, name="Sam's")
    urls = [
        reverse("api:saved-cat-detail", args=[theirs.pk]),
        reverse("api:collection-detail", args=[their_collection.pk]),
    ]

    for url in urls:
        assert client.get(url).status_code == 404
        assert (
            client.patch(url, {"note": "mine"}, content_type="application/json").status_code == 404
        )
        assert client.delete(url).status_code == 404
    assert client.get(reverse("api:saved-cat-list")).json()["count"] == 0
    assert client.get(reverse("api:collection-list")).json()["count"] == 0
    assert SavedCat.objects.filter(pk=theirs.pk, note="").exists()
    assert Collection.objects.filter(pk=their_collection.pk).exists()


def test_writes_without_the_csrf_header_are_refused(feed, django_user_model):
    from django.test import Client

    feed.get(API_URL, json=[roman()])
    client = Client(enforce_csrf_checks=True)
    client.force_login(django_user_model.objects.create_user("ally"))
    client.get(reverse("login"))  # A page with a form sets the CSRF cookie.
    url = reverse("api:saved-cat-list")
    body = {"animal_id": "A544735"}

    without = client.post(url, body, content_type="application/json")
    token = client.cookies["csrftoken"].value
    with_header = client.post(
        url, body, content_type="application/json", headers={"X-CSRFToken": token}
    )

    assert without.status_code == 403
    assert "CSRF" in without.json()["detail"]
    assert with_header.status_code == 201


def test_a_collection_deleted_during_an_update_is_a_400_and_changes_nothing(rf, feed, ally):
    from cats.serializers import SavedCatSerializer

    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")
    kittens = Collection.objects.create(user=ally, name="Kittens")
    request = rf.patch("/")
    request.user = ally
    serializer = SavedCatSerializer(
        saved,
        data={"note": "New note", "collections": [kittens.pk]},
        partial=True,
        context={"request": request},
    )
    assert serializer.is_valid()
    kittens.delete()  # In another tab, after the request was checked.

    with pytest.raises(ValidationError) as refused:
        serializer.save()

    assert "collections" in refused.value.detail
    saved.refresh_from_db()
    assert saved.note == ""
