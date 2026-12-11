"""Filtering, sorting and paging a user's saved cats, shared by the pages and the API."""

from datetime import UTC, date, datetime

import pytest
from django.urls import reverse

from cats.browsing import filter_saved_cats, parse_saved_query
from cats.feed import API_URL
from cats.models import Cat, Collection, SavedCat

from .conftest import feed_row

pytestmark = pytest.mark.django_db


@pytest.fixture
def ally(django_user_model):
    return django_user_model.objects.create_user("ally")


def make_saved(user, animal_id, name, **cat_fields):
    cat = Cat.objects.create(animal_id=animal_id, name=name, **cat_fields)
    return SavedCat.objects.create(user=user, cat=cat)


def names(saved_cats):
    return [saved.cat.name for saved in saved_cats]


def test_the_status_filter_narrows_the_list_and_an_invalid_value_is_ignored(ally):
    make_saved(ally, "A1", "Roman", status=Cat.Status.AVAILABLE)
    make_saved(ally, "A2", "Milo", status=Cat.Status.GONE)
    make_saved(ally, "A3", "Julius", status=Cat.Status.AVAILABLE)

    def shown(params):
        return set(names(filter_saved_cats(ally.saved_cats.all(), parse_saved_query(params))))

    assert shown({"status": "available"}) == {"Roman", "Julius"}
    assert shown({"status": "gone"}) == {"Milo"}
    assert shown({}) == {"Roman", "Milo", "Julius"}
    assert shown({"status": "adopted"}) == {"Roman", "Milo", "Julius"}


def test_each_sort_orders_the_list_and_the_default_is_newest_saves_first(ally):
    # Saved in this order (oldest save first); Julius's arrival date is unknown.
    for animal_id, name, arrived, saved_at in [
        ("A1", "Milo", date(2026, 11, 1), datetime(2026, 12, 1, tzinfo=UTC)),
        ("A2", "Julius", None, datetime(2026, 12, 2, tzinfo=UTC)),
        ("A3", "Roman", date(2026, 12, 5), datetime(2026, 12, 3, tzinfo=UTC)),
        ("A4", "Ash", date(2026, 10, 20), datetime(2026, 12, 4, tzinfo=UTC)),
    ]:
        saved = make_saved(ally, animal_id, name, arrived=arrived)
        SavedCat.objects.filter(pk=saved.pk).update(saved_at=saved_at)

    def shown(params):
        return names(filter_saved_cats(ally.saved_cats.all(), parse_saved_query(params)))

    assert shown({}) == ["Ash", "Roman", "Julius", "Milo"]
    assert shown({"sort": "saved-newest"}) == ["Ash", "Roman", "Julius", "Milo"]
    assert shown({"sort": "saved-oldest"}) == ["Milo", "Julius", "Roman", "Ash"]
    assert shown({"sort": "name"}) == ["Ash", "Julius", "Milo", "Roman"]
    # Newest arrivals first; an unknown arrival date goes last.
    assert shown({"sort": "arrived"}) == ["Roman", "Milo", "Ash", "Julius"]
    assert shown({"sort": "cutest"}) == ["Ash", "Roman", "Julius", "Milo"]


def test_going_to_a_saved_cat_and_back_restores_the_filters_sort_and_page(client, feed, ally):
    ids = [f"A{100 + n}" for n in range(11)]
    for animal_id in ids:
        make_saved(ally, animal_id, f"Cat {animal_id}")
    feed.get(API_URL, json=[feed_row(animal_id) for animal_id in ids])
    client.force_login(ally)
    list_url = reverse("cats:my-collections") + "?status=available&sort=name&page=2"

    client.get(list_url)
    response = client.get(reverse("cats:saved-cat", args=[SavedCat.objects.first().pk]))

    back_link = 'href="/my-collections/?status=available&amp;sort=name&amp;page=2"'
    assert back_link in response.content.decode()


@pytest.fixture
def eleven_saved(ally, feed):
    """Eleven listed saved cats, A100 to A110, so the list has two pages."""
    ids = [f"A{100 + n}" for n in range(11)]
    for animal_id in ids:
        make_saved(ally, animal_id, f"Cat {animal_id}")
    feed.get(API_URL, json=[feed_row(animal_id) for animal_id in ids])
    return ids


def cards(response):
    return response.content.decode().count("data-saved-cat=")


def test_saved_cats_show_ten_per_page_with_a_count(client, ally, eleven_saved):
    client.force_login(ally)

    first = client.get(reverse("cats:my-collections"))
    second = client.get(reverse("cats:my-collections") + "?page=2")

    assert cards(first) == 10
    assert "Showing 1–10 of 11 saved cats" in first.content.decode()
    assert cards(second) == 1
    assert "Showing 11–11 of 11 saved cats" in second.content.decode()


@pytest.mark.parametrize(("page", "shown"), [("99", 2), ("0", 1), ("-3", 1), ("two", 1), ("", 1)])
def test_an_out_of_range_or_invalid_page_clamps_instead_of_failing(
    client, ally, eleven_saved, page, shown
):
    client.force_login(ally)

    response = client.get(reverse("cats:my-collections"), {"page": page})

    assert response.status_code == 200
    assert response.context["page"].number == shown


def test_invalid_query_values_are_ignored(client, ally, eleven_saved):
    client.force_login(ally)

    response = client.get(reverse("cats:my-collections"), {"status": "x", "sort": "y"})

    assert response.status_code == 200
    assert "Showing 1–10 of 11 saved cats" in response.content.decode()


def test_page_links_keep_the_status_and_sort(client, ally, eleven_saved):
    client.force_login(ally)

    response = client.get(reverse("cats:my-collections"), {"status": "available", "sort": "name"})

    assert 'href="/my-collections/?status=available&amp;sort=name&amp;page=2"' in (
        response.content.decode()
    )


def test_a_collection_view_is_filtered_and_sorted_too(client, feed, ally):
    roman = make_saved(ally, "A1", "Roman")
    ash = make_saved(ally, "A2", "Ash")
    milo = make_saved(ally, "A3", "Milo")
    visits = Collection.objects.create(user=ally, name="Visits")
    visits.saved_cats.add(roman, ash)
    feed.get(API_URL, json=[feed_row("A1", petname="ROMAN"), feed_row("A3", petname="MILO")])
    client.force_login(ally)

    gone = client.get(reverse("cats:collection", args=[visits.pk]), {"status": "gone"})
    by_name = client.get(reverse("cats:collection", args=[visits.pk]), {"sort": "name"})

    assert names(gone.context["page"]) == ["Ash"]
    assert names(by_name.context["page"]) == ["Ash", "Roman"]
    assert milo not in by_name.context["page"]


def test_a_status_with_no_matches_says_so_and_offers_to_show_all(client, ally, eleven_saved):
    client.force_login(ally)

    response = client.get(reverse("cats:my-collections"), {"status": "gone", "sort": "name"})

    page = response.content.decode()
    assert "None of the saved cats here are marked “No longer listed”." in page
    assert 'href="/my-collections/?sort=name"' in page


def test_the_back_link_returns_to_the_collection_by_its_current_name(client, feed, ally):
    saved = make_saved(ally, "A1", "Roman")
    visits = Collection.objects.create(user=ally, name="Visits")
    visits.saved_cats.add(saved)
    feed.get(API_URL, json=[feed_row("A1")])
    client.force_login(ally)

    client.get(reverse("cats:collection", args=[visits.pk]), {"sort": "name"})
    visits.name = "Saturday visits"
    visits.save()
    response = client.get(reverse("cats:saved-cat", args=[saved.pk]))

    page = response.content.decode()
    assert f'href="/my-collections/{visits.pk}/?sort=name"' in page
    assert "« Back to Saturday visits" in page


def test_the_back_link_falls_back_to_saved_cats_when_the_collection_is_gone(client, feed, ally):
    saved = make_saved(ally, "A1", "Roman")
    visits = Collection.objects.create(user=ally, name="Visits")
    visits.saved_cats.add(saved)
    feed.get(API_URL, json=[feed_row("A1")])
    client.force_login(ally)

    client.get(reverse("cats:collection", args=[visits.pk]), {"sort": "name"})
    visits.delete()
    response = client.get(reverse("cats:saved-cat", args=[saved.pk]))

    page = response.content.decode()
    assert 'href="/my-collections/?sort=name"' in page
    assert "« Back to Saved Cats" in page


def test_without_a_remembered_list_the_back_link_goes_to_saved_cats(client, feed, ally):
    saved = make_saved(ally, "A1", "Roman")
    feed.get(API_URL, json=[feed_row("A1")])
    client.force_login(ally)

    response = client.get(reverse("cats:saved-cat", args=[saved.pk]))

    assert 'href="/my-collections/" class="link" id="back-to-list">« Back to Saved Cats' in (
        response.content.decode()
    )


def test_removing_a_saved_cat_returns_to_the_remembered_list(client, ally, eleven_saved):
    client.force_login(ally)
    client.get(reverse("cats:my-collections"), {"sort": "name"})
    saved = SavedCat.objects.first()

    response = client.post(reverse("cats:saved-cat-delete", args=[saved.pk]))

    assert response.status_code == 302
    assert response.url == "/my-collections/?sort=name"
