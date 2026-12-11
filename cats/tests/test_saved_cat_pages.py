"""Saved Cats, a saved cat's page, and removing a saved cat."""

from datetime import UTC, date, datetime

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.models import Cat, SavedCat

pytestmark = pytest.mark.django_db


@pytest.fixture
def ally(django_user_model):
    return django_user_model.objects.create_user("ally")


def make_saved(user, animal_id="A544735", name="Roman", **cat_fields):
    cat, _ = Cat.objects.get_or_create(animal_id=animal_id, defaults={"name": name, **cat_fields})
    return SavedCat.objects.create(user=user, cat=cat)


@pytest.mark.parametrize(
    "url",
    [reverse("cats:my-collections"), "/saved-cats/1/", "/saved-cats/1/delete/"],
)
def test_visitors_are_sent_to_sign_in(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert response["Location"] == f"{reverse('login')}?next={url}"


def test_saved_cats_lists_every_cat_the_user_saved_and_no_one_elses(
    empty_feed, client, ally, django_user_model
):
    make_saved(ally, "A1", "Roman")
    make_saved(ally, "A2", "Milo")
    make_saved(django_user_model.objects.create_user("sam"), "A3", "Biscuit")
    client.force_login(ally)

    page = client.get(reverse("cats:my-collections")).content.decode()

    assert "Saved Cats" in page
    assert "Roman" in page and "Milo" in page
    assert "Biscuit" not in page


def test_saved_cats_with_nothing_saved_points_to_search(empty_feed, client, ally):
    client.force_login(ally)

    page = client.get(reverse("cats:my-collections")).content.decode()

    assert "You haven't saved any cats yet." in page
    assert f'href="{reverse("cats:search")}"' in page


def test_the_saved_cat_page_keeps_the_snapshot_after_the_cat_leaves(empty_feed, client, ally):
    # The feed lists no cats, so the check marks Roman No longer listed but keeps his details.
    saved = make_saved(
        ally,
        age_text="1 year 6 months",
        sex="Female (spayed)",
        breed="Domestic Longhair",
        color="Brown Tabby / White",
        arrived=date(2026, 11, 3),
        photo_url="https://petharbor.com/get_image.asp?id=A544735",
        status=Cat.Status.GONE,
    )
    client.force_login(ally)

    page = client.get(reverse("cats:saved-cat", args=[saved.pk])).content.decode()

    for text in [
        "Roman",
        "1 year 6 months",
        "Female (spayed)",
        "Domestic Longhair",
        "Brown Tabby / White",
        "November 3, 2026",
        "No longer listed",
    ]:
        assert text in page
    # A gone cat's public page would only say it's gone.
    assert 'id="public-cat-page"' not in page


def test_the_note_edited_time_is_shown_in_central_time(empty_feed, client, ally):
    saved = make_saved(ally)
    SavedCat.objects.filter(pk=saved.pk).update(
        note="Shy", note_edited=datetime(2026, 12, 10, 18, 30, tzinfo=UTC)
    )
    client.force_login(ally)

    page = client.get(reverse("cats:saved-cat", args=[saved.pk])).content.decode()

    assert "Last edited December 10, 2026, 12:30 p.m." in page


def test_a_note_can_be_cleared_and_is_stored_as_blank(client, ally):
    saved = make_saved(ally)
    SavedCat.objects.filter(pk=saved.pk).update(note="Shy")
    client.force_login(ally)

    client.post(reverse("cats:saved-cat", args=[saved.pk]), {"note": ""})

    saved.refresh_from_db()
    assert saved.note == ""


def test_remove_asks_first_and_warns_about_the_note_and_collections(client, ally):
    saved = make_saved(ally)
    client.force_login(ally)

    response = client.get(reverse("cats:saved-cat-delete", args=[saved.pk]))

    page = response.content.decode()
    assert response.status_code == 200
    assert "note" in page and "collection links will be lost" in page
    assert SavedCat.objects.filter(pk=saved.pk).exists()


def test_removing_deletes_only_the_saved_cat_and_keeps_the_cat(
    empty_feed, client, ally, django_user_model
):
    saved = make_saved(ally)
    make_saved(django_user_model.objects.create_user("sam"))
    client.force_login(ally)

    response = client.post(reverse("cats:saved-cat-delete", args=[saved.pk]), follow=True)

    assert response.redirect_chain == [(reverse("cats:my-collections"), 302)]
    assert "Roman was removed from your saved cats." in response.content.decode()
    assert not SavedCat.objects.filter(pk=saved.pk).exists()
    assert SavedCat.objects.count() == 1
    assert Cat.objects.filter(animal_id="A544735").exists()


def test_the_nav_links_signed_in_users_to_my_collections(client, ally, feed):
    feed.get(API_URL, json=[])
    client.force_login(ally)

    page = client.get(reverse("cats:search")).content.decode()

    assert f'href="{reverse("cats:my-collections")}"' in page
