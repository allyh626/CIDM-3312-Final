"""Creating, renaming, deleting and viewing collections, and choosing them when saving."""

import re

import pytest
from django.db import IntegrityError
from django.urls import reverse

from cats.feed import API_URL
from cats.forms import CollectionForm
from cats.models import Cat, Collection, SavedCat
from cats.saving import CollectionGone, save_cat
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db


@pytest.fixture
def ally(django_user_model):
    return django_user_model.objects.create_user("ally")


@pytest.fixture
def sam(django_user_model):
    return django_user_model.objects.create_user("sam")


def saved(user, animal_id="A544735", name="Roman"):
    cat, _ = Cat.objects.get_or_create(animal_id=animal_id, defaults={"name": name})
    return SavedCat.objects.create(user=user, cat=cat)


def test_creating_a_collection_opens_it(empty_feed, client, ally):
    client.force_login(ally)

    response = client.post(reverse("cats:collection-new"), {"name": "Kittens"}, follow=True)

    collection = Collection.objects.get(user=ally)
    assert collection.name == "Kittens"
    assert response.redirect_chain == [(reverse("cats:collection", args=[collection.pk]), 302)]
    assert "Created the collection “Kittens”." in response.content.decode()


def test_a_duplicate_name_shows_a_form_error_on_the_page(client, ally):
    Collection.objects.create(user=ally, name="Kittens")
    client.force_login(ally)

    response = client.post(reverse("cats:collection-new"), {"name": "KITTENS"})

    assert response.status_code == 200
    assert "You already have a collection named “Kittens”." in response.content.decode()
    assert Collection.objects.count() == 1


def test_the_database_also_refuses_a_duplicate_name_ignoring_case(ally):
    Collection.objects.create(user=ally, name="Kittens")

    with pytest.raises(IntegrityError):
        Collection.objects.create(user=ally, name="kittens")


def test_renaming_works_including_a_change_of_capitals_only(client, ally):
    collection = Collection.objects.create(user=ally, name="kittens")
    client.force_login(ally)
    edit = reverse("cats:collection-edit", args=[collection.pk])

    response = client.post(edit, {"name": "Kittens"})

    collection.refresh_from_db()
    assert response.status_code == 302
    assert collection.name == "Kittens"


def test_deleting_asks_first_and_keeps_the_cats_saved(empty_feed, client, ally):
    collection = Collection.objects.create(user=ally, name="Kittens")
    roman = saved(ally)
    collection.saved_cats.add(roman)
    client.force_login(ally)
    delete = reverse("cats:collection-delete", args=[collection.pk])

    confirm = client.get(delete)
    response = client.post(delete, follow=True)

    assert "will stay saved" in confirm.content.decode()
    assert Collection.objects.filter(pk=collection.pk).exists() is False
    assert SavedCat.objects.filter(pk=roman.pk).exists()
    assert response.redirect_chain == [(reverse("cats:my-collections"), 302)]
    assert "Its cats are still in Saved Cats." in response.content.decode()


def test_saved_cats_lists_every_cat_and_a_collection_lists_only_its_own(empty_feed, client, ally):
    kittens = Collection.objects.create(user=ally, name="Kittens")
    roman = saved(ally)
    julius = saved(ally, "A542376", "Julius")
    kittens.saved_cats.add(roman)
    client.force_login(ally)

    everything = client.get(reverse("cats:my-collections")).content.decode()
    one = client.get(reverse("cats:collection", args=[kittens.pk])).content.decode()

    assert f'data-saved-cat="{roman.pk}"' in everything
    assert f'data-saved-cat="{julius.pk}"' in everything
    assert f'data-saved-cat="{roman.pk}"' in one
    assert f'data-saved-cat="{julius.pk}"' not in one
    assert reverse("cats:collection", args=[kittens.pk]) in everything


def test_saved_cats_offers_no_rename_or_delete(empty_feed, client, ally):
    Collection.objects.create(user=ally, name="Kittens")
    client.force_login(ally)

    page = client.get(reverse("cats:my-collections")).content.decode()

    assert 'id="rename-collection"' not in page
    assert 'id="delete-collection"' not in page


def test_another_users_collection_returns_404_everywhere(client, ally, sam):
    theirs = Collection.objects.create(user=sam, name="Sam's list")
    client.force_login(ally)

    codes = {
        "view": client.get(reverse("cats:collection", args=[theirs.pk])).status_code,
        "rename": client.post(
            reverse("cats:collection-edit", args=[theirs.pk]), {"name": "Mine now"}
        ).status_code,
        "delete": client.post(reverse("cats:collection-delete", args=[theirs.pk])).status_code,
    }

    assert codes == {"view": 404, "rename": 404, "delete": 404}
    theirs.refresh_from_db()
    assert theirs.name == "Sam's list"


@pytest.mark.parametrize(
    "url", ["/my-collections/new/", "/my-collections/1/", "/my-collections/1/edit/"]
)
def test_visitors_are_sent_to_sign_in(client, url):
    response = client.get(url)

    assert response.status_code == 302
    assert response["Location"].startswith(reverse("login"))


def test_the_save_form_offers_only_my_collections(client, feed, ally, sam):
    feed.get(API_URL, json=[feed_row("A544735", petname="*ROMAN")])
    mine = Collection.objects.create(user=ally, name="Kittens")
    theirs = Collection.objects.create(user=sam, name="Sam's list")
    client.force_login(ally)

    page = client.get(reverse("cats:detail", args=["A544735"])).content.decode()

    assert f'value="{mine.pk}"' in page
    assert "Kittens" in page
    assert "Sam&#x27;s list" not in page and f'value="{theirs.pk}"' not in page


def test_saving_from_the_page_into_chosen_collections(client, feed, ally):
    feed.get(API_URL, json=[feed_row("A544735", petname="*ROMAN")])
    kittens = Collection.objects.create(user=ally, name="Kittens")
    saturday = Collection.objects.create(user=ally, name="Visit Saturday")
    client.force_login(ally)

    client.post(reverse("cats:save", args=["A544735"]), {"collections": [kittens.pk, saturday.pk]})

    roman = SavedCat.objects.get(user=ally)
    assert set(roman.collections.all()) == {kittens, saturday}


def test_saving_with_another_users_collection_saves_nothing(client, feed, ally, sam):
    feed.get(API_URL, json=[feed_row("A544735", petname="*ROMAN")])
    theirs = Collection.objects.create(user=sam, name="Sam's list")
    client.force_login(ally)

    response = client.post(
        reverse("cats:save", args=["A544735"]), {"collections": [theirs.pk]}, follow=True
    )

    assert not SavedCat.objects.exists()
    assert "no longer exists" in response.content.decode()


def test_save_cat_refuses_another_users_collection(feed, ally, sam):
    feed.get(API_URL, json=[feed_row("A544735")])
    theirs = Collection.objects.create(user=sam, name="Sam's list")

    with pytest.raises(ValueError):
        save_cat(ally, "A544735", collections=[theirs])

    assert not SavedCat.objects.exists()


def test_the_saved_cat_page_shows_its_collections_ticked(empty_feed, client, ally):
    kittens = Collection.objects.create(user=ally, name="Kittens")
    Collection.objects.create(user=ally, name="Visit Saturday")
    roman = saved(ally)
    kittens.saved_cats.add(roman)
    client.force_login(ally)

    page = client.get(reverse("cats:saved-cat", args=[roman.pk])).content.decode()

    ticked = re.findall(r'<input type="checkbox"[^>]*value="(\d+)"[^>]*\schecked>', page)
    assert ticked == [str(kittens.pk)]


def test_a_name_taken_in_another_tab_after_checking_becomes_a_form_error(ally):
    form = CollectionForm({"name": "Kittens"}, user=ally)
    assert form.is_valid()
    Collection.objects.create(user=ally, name="KITTENS")  # The other tab wins the race.

    assert form.save() is None
    assert form.errors["name"] == ["You already have a collection named “Kittens”."]
    assert Collection.objects.count() == 1


def test_a_collection_deleted_mid_save_refuses_plainly_and_saves_nothing(feed, ally):
    feed.get(API_URL, json=[feed_row("A544735")])
    kittens = Collection.objects.create(user=ally, name="Kittens")
    Collection.objects.filter(pk=kittens.pk).delete()  # Deleted in another tab.

    with pytest.raises(CollectionGone):
        save_cat(ally, "A544735", collections=[kittens])

    assert not SavedCat.objects.exists()
