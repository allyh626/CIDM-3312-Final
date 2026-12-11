"""Saving a cat from its page, and the "Saved" / "Already saved" markers."""

import pytest
from django.core.cache import cache
from django.urls import reverse

from cats.feed import API_URL
from cats.models import Cat, SavedCat
from cats.saving import save_cat
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db


def roman():
    return feed_row("A544735", petname="*ROMAN")


@pytest.fixture
def ally(django_user_model):
    return django_user_model.objects.create_user("ally")


def save_url(animal_id="A544735"):
    return reverse("cats:save", args=[animal_id])


def detail_url(animal_id="A544735"):
    return reverse("cats:detail", args=[animal_id])


def test_saving_from_the_cat_page_confirms_with_a_link_to_the_saved_copy(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    client.force_login(ally)

    response = client.post(save_url(), follow=True)

    saved = SavedCat.objects.get(user=ally)
    page = response.content.decode()
    assert response.redirect_chain == [(detail_url(), 302)]
    assert "Roman was saved." in page
    assert f'href="{reverse("cats:saved-cat", args=[saved.pk])}"' in page


def test_a_signed_in_user_sees_a_save_form_for_a_cat_they_have_not_saved(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    client.force_login(ally)

    page = client.get(detail_url()).content.decode()

    assert 'id="save-form"' in page
    assert f'action="{save_url()}"' in page
    assert 'id="already-saved"' not in page


def test_a_saved_cats_page_shows_already_saved_instead_of_the_form(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")
    client.force_login(ally)

    page = client.get(detail_url()).content.decode()

    assert "Already saved" in page
    assert f'href="{reverse("cats:saved-cat", args=[saved.pk])}"' in page
    assert 'id="save-form"' not in page


def test_saving_again_from_an_old_tab_explains_and_adds_nothing(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")
    client.force_login(ally)

    response = client.post(save_url(), follow=True)

    page = response.content.decode()
    assert SavedCat.objects.count() == 1
    assert "You&#x27;ve already saved Roman, so nothing new was added." in page
    assert f'href="{reverse("cats:saved-cat", args=[saved.pk])}"' in page


def test_saving_a_cat_that_just_left_explains_why(client, feed, ally):
    feed.get(API_URL, json=[feed_row("A1")])
    client.force_login(ally)

    response = client.post(save_url(), follow=True)

    page = response.content.decode()
    assert not SavedCat.objects.exists()
    assert "no longer listed at the shelter, so it couldn&#x27;t be saved" in page


def test_a_feed_failure_while_saving_shows_a_plain_message(client, feed, ally):
    feed.get(API_URL, status=503)
    client.force_login(ally)

    response = client.post(save_url())

    page = response.content.decode()
    assert response.status_code == 503
    assert "isn&#x27;t available right now" in page
    assert "Traceback" not in page
    assert not SavedCat.objects.exists()


def test_visitors_who_post_save_are_sent_to_sign_in(client, feed):
    response = client.post(save_url())

    assert response.status_code == 302
    assert response["Location"].startswith(reverse("login"))
    assert not SavedCat.objects.exists()


def test_opening_the_save_address_directly_goes_back_to_the_cat(client, ally):
    client.force_login(ally)

    response = client.get(save_url())

    assert response.status_code == 302
    assert response["Location"] == detail_url()
    assert not SavedCat.objects.exists()


def test_search_cards_mark_only_the_users_own_saved_cats(client, feed, ally, django_user_model):
    feed.get(API_URL, json=[roman(), feed_row("A1", petname="*MILO")])
    save_cat(ally, "A544735")
    sam = django_user_model.objects.create_user("sam")
    save_cat(sam, "A1")
    client.force_login(ally)

    page = client.get(reverse("cats:search")).content.decode()

    cards = {
        animal_id: card
        for animal_id, card in (
            (chunk.split('"', 1)[0], chunk) for chunk in page.split('data-animal-id="')[1:]
        )
    }
    assert "data-saved-marker" in cards["A544735"]
    assert "data-saved-marker" not in cards["A1"]


def test_visitors_see_no_saved_markers(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    save_cat(ally, "A544735")

    page = client.get(reverse("cats:search")).content.decode()

    assert "data-saved-marker" not in page


def test_a_gone_cats_page_links_the_user_who_saved_it_to_their_copy(client, feed, ally):
    feed.get(API_URL, json=[roman()])
    saved = save_cat(ally, "A544735")
    # The cat leaves the shelter, and the cached list expires.
    feed.replace("GET", API_URL, json=[feed_row("A1")])
    cache.clear()
    client.force_login(ally)

    response = client.get(detail_url())

    page = response.content.decode()
    assert response.status_code == 404
    assert "This cat is no longer listed at the shelter." in page
    assert f'href="{reverse("cats:saved-cat", args=[saved.pk])}"' in page


def test_a_gone_cats_page_has_no_saved_copy_link_for_other_users(
    client, feed, ally, django_user_model
):
    Cat.objects.create(animal_id="A544735", name="Roman")
    SavedCat.objects.create(user=ally, cat=Cat.objects.get())
    feed.get(API_URL, json=[feed_row("A1")])
    client.force_login(django_user_model.objects.create_user("sam"))

    page = client.get(detail_url()).content.decode()

    assert 'id="gone-saved-copy"' not in page
