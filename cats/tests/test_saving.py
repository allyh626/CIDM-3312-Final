"""The shared save function: one shared Cat, one SavedCat per user."""

from datetime import date

import pytest
from django.db.models import ProtectedError

from cats.feed import API_URL, FeedError
from cats.models import Cat, SavedCat
from cats.saving import NOT_LISTED, AlreadySaved, CatNotListed, save_cat
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db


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


def test_saving_a_listed_cat_creates_one_shared_cat_and_a_saved_cat_per_user(
    feed, django_user_model
):
    feed.get(API_URL, json=[feed_row("A1"), roman()])
    ally = django_user_model.objects.create_user("ally")
    sam = django_user_model.objects.create_user("sam")

    first = save_cat(ally, "A544735")
    second = save_cat(sam, "A544735")

    assert Cat.objects.count() == 1
    cat = Cat.objects.get()
    assert cat.animal_id == "A544735"
    assert cat.name == "Roman"
    assert cat.age_text == "1 year 6 months"
    assert cat.sex == "Female (spayed)"
    assert cat.breed == "Domestic Longhair"
    assert cat.color == "Brown Tabby / White"
    assert cat.arrived == date(2026, 11, 3)
    assert cat.photo_url.startswith("https://petharbor.com/get_image.asp")
    assert cat.status == Cat.Status.AVAILABLE
    assert cat.last_checked is not None
    assert [saved.user for saved in SavedCat.objects.order_by("pk")] == [ally, sam]
    assert first.cat == second.cat == cat


def test_saving_a_cat_that_is_not_listed_is_refused_and_adds_nothing(feed, django_user_model):
    feed.get(API_URL, json=[feed_row("A1")])
    ally = django_user_model.objects.create_user("ally")

    with pytest.raises(CatNotListed) as refused:
        save_cat(ally, "A544735")

    assert str(refused.value) == NOT_LISTED
    assert not Cat.objects.exists()
    assert not SavedCat.objects.exists()


def test_saving_a_cat_twice_is_refused_and_points_to_the_saved_copy(feed, django_user_model):
    feed.get(API_URL, json=[roman()])
    ally = django_user_model.objects.create_user("ally")
    first = save_cat(ally, "A544735")

    with pytest.raises(AlreadySaved) as refused:
        save_cat(ally, "a544735")

    assert refused.value.saved_cat == first
    assert str(refused.value) == "You've already saved Roman, so nothing new was added."
    assert SavedCat.objects.count() == 1


def test_a_feed_failure_while_saving_raises_a_plain_feed_error(feed, django_user_model):
    feed.get(API_URL, status=503)
    ally = django_user_model.objects.create_user("ally")

    with pytest.raises(FeedError):
        save_cat(ally, "A544735")

    assert not SavedCat.objects.exists()


def test_saving_refreshes_an_existing_cats_snapshot(feed, django_user_model):
    feed.get(API_URL, json=[roman()])
    Cat.objects.create(
        animal_id="A544735", name="Old name", age_text="1 year", status=Cat.Status.GONE
    )

    save_cat(django_user_model.objects.create_user("ally"), "A544735")

    cat = Cat.objects.get()
    assert (cat.name, cat.age_text, cat.status) == ("Roman", "1 year 6 months", "available")


def test_a_cat_that_saved_cats_point_to_cannot_be_deleted(feed, django_user_model):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(django_user_model.objects.create_user("ally"), "A544735")

    with pytest.raises(ProtectedError):
        saved.cat.delete()

    assert Cat.objects.count() == 1


def test_deleting_a_user_deletes_their_saved_cats_but_keeps_the_cat(feed, django_user_model):
    feed.get(API_URL, json=[roman()])
    ally = django_user_model.objects.create_user("ally")
    save_cat(ally, "A544735")

    ally.delete()

    assert not SavedCat.objects.exists()
    assert Cat.objects.count() == 1


def test_a_new_saved_cat_has_a_blank_note_and_no_edited_time(feed, django_user_model):
    feed.get(API_URL, json=[roman()])

    saved = save_cat(django_user_model.objects.create_user("ally"), "A544735")

    saved.refresh_from_db()
    assert saved.note == ""
    assert saved.note_edited is None


def test_over_long_feed_values_are_trimmed_to_fit_their_columns(feed, django_user_model):
    feed.get(
        API_URL,
        json=[
            feed_row(
                "A544735",
                petname="*" + "R" * 150,
                color="BLK " * 60,
                url={"url": "http://www.petharbor.com/get_image.asp?id=" + "9" * 600},
            )
        ],
    )

    save_cat(django_user_model.objects.create_user("ally"), "A544735")

    cat = Cat.objects.get()
    assert len(cat.name) == 100
    assert len(cat.color) <= 100
    assert cat.photo_url == ""
