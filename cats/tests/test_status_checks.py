"""Saved cats are checked against the shelter's current list whenever their pages open."""

from datetime import UTC, date, datetime

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.models import Cat, Collection, SavedCat

from .conftest import feed_row

pytestmark = pytest.mark.django_db


@pytest.fixture
def ally(django_user_model):
    return django_user_model.objects.create_user("ally")


def make_saved(user, animal_id="A544735", name="Roman", **cat_fields):
    cat, _ = Cat.objects.get_or_create(animal_id=animal_id, defaults={"name": name, **cat_fields})
    return SavedCat.objects.create(user=user, cat=cat)


def test_a_cat_missing_from_the_feed_becomes_no_longer_listed_and_keeps_its_details(
    client, feed, ally
):
    make_saved(
        ally,
        age_text="1 year 6 months",
        color="Brown Tabby / White",
        arrived=date(2026, 11, 3),
        status=Cat.Status.AVAILABLE,
    )
    feed.get(API_URL, json=[feed_row("A999999", petname="*MILO")])
    client.force_login(ally)

    client.get(reverse("cats:my-collections"))

    cat = Cat.objects.get(animal_id="A544735")
    assert cat.status == Cat.Status.GONE
    assert cat.last_checked is not None
    assert (cat.name, cat.age_text, cat.color, cat.arrived) == (
        "Roman",
        "1 year 6 months",
        "Brown Tabby / White",
        date(2026, 11, 3),
    )


def test_a_no_longer_listed_cat_that_returns_becomes_available_with_fresh_details(
    client, feed, ally
):
    make_saved(ally, age_text="5 years", status=Cat.Status.GONE)
    feed.get(API_URL, json=[feed_row("A544735", petname="*ROMAN", petage="6 YEARS")])
    client.force_login(ally)

    client.get(reverse("cats:my-collections"))

    cat = Cat.objects.get(animal_id="A544735")
    assert cat.status == Cat.Status.AVAILABLE
    assert cat.last_checked is not None
    assert cat.age_text == "6 years"


def test_when_the_feed_fails_nothing_changes_and_the_page_says_so(client, feed, ally):
    make_saved(ally, status=Cat.Status.AVAILABLE)
    feed.get(API_URL, status=503)
    client.force_login(ally)

    response = client.get(reverse("cats:my-collections"))

    page = response.content.decode()
    assert response.status_code == 200
    assert "Couldn't check the shelter just now" in page
    assert "Roman" in page
    cat = Cat.objects.get(animal_id="A544735")
    assert (cat.status, cat.last_checked) == (Cat.Status.AVAILABLE, None)


def test_opening_a_saved_cats_page_checks_it(client, feed, ally):
    saved = make_saved(ally, status=Cat.Status.AVAILABLE)
    feed.get(API_URL, json=[])
    client.force_login(ally)

    page = client.get(reverse("cats:saved-cat", args=[saved.pk])).content.decode()

    assert Cat.objects.get(animal_id="A544735").status == Cat.Status.GONE
    assert "No longer listed" in page


def test_opening_a_collection_checks_its_cats(client, feed, ally):
    saved = make_saved(ally, status=Cat.Status.AVAILABLE)
    collection = Collection.objects.create(user=ally, name="Saturday")
    collection.saved_cats.add(saved)
    feed.get(API_URL, json=[])
    client.force_login(ally)

    client.get(reverse("cats:collection", args=[collection.pk]))

    assert Cat.objects.get(animal_id="A544735").status == Cat.Status.GONE


def test_listed_cats_show_their_photo_and_gone_cats_show_the_no_longer_listed_image(
    client, feed, ally
):
    make_saved(ally, "A1", "Roman", photo_url="https://petharbor.com/get_image.asp?id=A1")
    make_saved(ally, "A2", "Milo", photo_url="https://petharbor.com/get_image.asp?id=A2")
    feed.get(API_URL, json=[feed_row("A1", petname="*ROMAN")])
    client.force_login(ally)

    page = client.get(reverse("cats:my-collections")).content.decode()

    assert "https://petharbor.com/get_image.asp?res=DETAIL&amp;id=A1" in page
    assert "id=A2" not in page
    assert "img/cat-no-longer-listed.svg" in page
    assert 'alt="Milo: adopted or no longer listed"' in page


def test_the_last_checked_time_is_shown_in_central_time(client, feed, ally):
    saved = make_saved(ally)
    feed.get(API_URL, status=503)  # A failed check leaves the stored time alone.
    Cat.objects.update(last_checked=datetime(2026, 12, 10, 18, 30, tzinfo=UTC))
    client.force_login(ally)

    detail = client.get(reverse("cats:saved-cat", args=[saved.pk])).content.decode()
    listing = client.get(reverse("cats:my-collections")).content.decode()

    assert "December 10, 2026, 12:30 p.m. (Central)" in detail
    assert "Checked Dec 10, 12:30 p.m. (Central)" in listing


def test_when_the_feed_fails_the_saved_cat_page_says_so_and_notes_still_save(client, feed, ally):
    saved = make_saved(ally, status=Cat.Status.AVAILABLE)
    feed.get(API_URL, status=503)
    client.force_login(ally)
    url = reverse("cats:saved-cat", args=[saved.pk])

    response = client.post(url, {"note": "Met him Saturday"}, follow=True)

    page = response.content.decode()
    assert response.status_code == 200
    assert "Couldn't check the shelter just now" in page
    assert "Your note was saved." in page
    saved.refresh_from_db()
    assert saved.note == "Met him Saturday"
    assert Cat.objects.get(animal_id="A544735").status == Cat.Status.AVAILABLE


def test_the_check_changes_only_my_saved_cats(client, feed, ally, django_user_model):
    make_saved(ally, "A1", "Roman")
    make_saved(django_user_model.objects.create_user("sam"), "A2", "Milo")
    feed.get(API_URL, json=[])
    client.force_login(ally)

    client.get(reverse("cats:my-collections"))

    assert Cat.objects.get(animal_id="A1").status == Cat.Status.GONE
    milo = Cat.objects.get(animal_id="A2")
    assert (milo.status, milo.last_checked) == (Cat.Status.AVAILABLE, None)


def test_another_users_saved_cat_is_404_without_checking_the_feed(client, ally, django_user_model):
    # No feed fixture: a feed request would fail the test instead of returning 404.
    theirs = make_saved(django_user_model.objects.create_user("sam"))
    client.force_login(ally)

    assert client.get(reverse("cats:saved-cat", args=[theirs.pk])).status_code == 404


def test_when_the_feed_fails_collections_can_still_be_changed(client, feed, ally):
    saved = make_saved(ally)
    collection = Collection.objects.create(user=ally, name="Saturday")
    feed.get(API_URL, status=503)
    client.force_login(ally)

    response = client.post(
        reverse("cats:saved-cat", args=[saved.pk]),
        {"form": "collections", "collections": [collection.pk]},
        follow=True,
    )

    page = response.content.decode()
    assert "Your collections were updated." in page
    assert "Couldn't check the shelter just now" in page
    assert list(saved.collections.all()) == [collection]


def test_with_no_saved_cats_the_feed_is_not_asked_and_no_warning_shows(client, ally):
    # No feed fixture: a feed request would fail the test.
    client.force_login(ally)

    page = client.get(reverse("cats:my-collections")).content.decode()

    assert "You haven't saved any cats yet." in page
    assert 'id="check-failed"' not in page


def test_animal_ids_match_the_feed_ignoring_case(client, feed, ally):
    make_saved(ally, animal_id="a544735", status=Cat.Status.AVAILABLE)
    feed.get(API_URL, json=[feed_row("A544735", petname="*ROMAN")])
    client.force_login(ally)

    client.get(reverse("cats:my-collections"))

    assert Cat.objects.get().status == Cat.Status.AVAILABLE
