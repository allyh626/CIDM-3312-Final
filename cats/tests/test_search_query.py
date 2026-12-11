"""Search reads its filters, sort and page from the address."""

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.tests.conftest import feed_row
from cats.tests.test_search_paging import ids_on


@pytest.fixture
def three_cats(feed):
    feed.get(
        API_URL,
        json=[
            feed_row("A1", indate="2026-12-09T00:00:00.000"),
            feed_row("A2", indate="2026-12-01T00:00:00.000", sex="S", petage="3 MONTHS"),
            feed_row("A3", indate="2026-11-20T00:00:00.000", breed="DOMESTIC LH"),
        ],
    )


def get(client, query=""):
    return client.get(reverse("cats:search") + query)


def test_invalid_values_in_the_address_are_ignored(client, three_cats):
    plain = ids_on(get(client))

    response = get(client, "?age=puppy&sex=X&coat=fur&color=purple&sort=bogus")

    assert response.status_code == 200
    assert ids_on(response) == plain == ["A1", "A2", "A3"]


def test_filters_in_the_address_narrow_the_cards(client, three_cats):
    assert ids_on(get(client, "?sex=female&age=kitten")) == ["A2"]
    assert ids_on(get(client, "?coat=long")) == ["A3"]


def test_the_sort_in_the_address_orders_the_cards(client, three_cats):
    response = get(client, "?sort=longest")

    assert ids_on(response) == ["A3", "A2", "A1"]
    assert "sorted by longest at shelter" in response.content.decode()


def test_the_form_shows_the_current_filters_and_sort(client, three_cats):
    page = get(client, "?sex=female&color=orange&name=jul&sort=oldest").content.decode()

    assert '<option value="female" selected>Female</option>' in page
    assert '<option value="orange" selected>Orange</option>' in page
    assert '<option value="oldest" selected>Oldest</option>' in page
    assert 'name="name" value="jul"' in page


def test_a_bookmarked_address_reproduces_the_same_results(client, three_cats):
    address = "?sex=female&sort=longest"

    assert ids_on(get(client, address)) == ids_on(get(client, address)) == ["A2"]


def test_page_links_keep_the_filters_and_sort(client, feed):
    feed.get(API_URL, json=[feed_row(f"A{n}", sex="S") for n in range(101, 131)])

    page = get(client, "?sex=female&sort=longest").content.decode()

    assert 'href="?sex=female&amp;sort=longest&amp;page=2"' in page
    assert "Showing 1–24 of 30 cats" in page


def test_no_matches_shows_a_helpful_message_and_clear_filters(client, three_cats):
    page = get(client, "?coat=medium&sort=oldest").content.decode()

    assert 'id="no-matches"' in page
    assert "No cats match these filters" in page
    assert 'href="/?sort=oldest" class="btn btn-sm">Clear filters</a>' in page
    assert "no cats listed right now" not in page


def test_an_empty_shelter_is_not_blamed_on_the_filters(client, feed):
    feed.get(API_URL, json=[])

    page = get(client).content.decode()

    assert "no cats listed right now" in page
    assert "Clear filters" not in page


def test_the_clear_link_only_shows_when_filtering(client, three_cats):
    assert ">Clear</a>" not in get(client, "?sort=oldest").content.decode()
    assert 'href="/" class="btn btn-ghost">Clear</a>' in get(client, "?name=a").content.decode()


def test_filters_apply_before_paging(client, feed):
    rows = [feed_row(f"A{n}", sex="S" if n % 2 else "N") for n in range(101, 161)]
    feed.get(API_URL, json=rows)

    response = get(client, "?sex=male&page=2")

    assert "Showing 25–30 of 30 cats" in response.content.decode()
    assert all(int(animal_id[1:]) % 2 == 0 for animal_id in ids_on(response))


def test_the_color_menu_offers_tabby_not_brown_tabby(client, three_cats):
    page = client.get(reverse("cats:search")).content.decode()

    assert '<option value="tabby">Tabby</option>' in page
    assert "Brown" not in page.split('name="color"')[1].split("</select>")[0]


def test_the_tabby_filter_includes_brown_gray_and_orange_tabbies(client, feed):
    feed.get(
        API_URL,
        json=[
            feed_row("A1", color="BRN TABBY"),
            feed_row("A2", color="GRAY TAB / WHITE"),
            feed_row("A3", color="ORANGE TAB"),
            feed_row("A4", color="BLACK"),
        ],
    )

    response = client.get(reverse("cats:search") + "?color=tabby")

    assert sorted(ids_on(response)) == ["A1", "A2", "A3"]
