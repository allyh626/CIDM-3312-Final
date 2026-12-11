"""Search shows 24 cats per page, with page controls and a "Showing X–Y of Z" count."""

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.tests.conftest import feed_row


@pytest.fixture
def thirty_cats(feed):
    """30 cats, A101 (newest) to A130, in the feed's newest-first order."""
    feed.get(API_URL, json=[feed_row(f"A{n}") for n in range(101, 131)])


def ids_on(response):
    page = response.content.decode()
    return [part.split('"', 1)[0] for part in page.split('data-animal-id="')[1:]]


def get(client, query=""):
    return client.get(reverse("cats:search") + query)


def test_the_first_page_shows_the_first_24_cats(client, thirty_cats):
    response = get(client)

    assert ids_on(response) == [f"A{n}" for n in range(101, 125)]
    assert "Showing 1–24 of 30 cats" in response.content.decode()


def test_the_second_page_shows_the_rest(client, thirty_cats):
    response = get(client, "?page=2")

    assert ids_on(response) == [f"A{n}" for n in range(125, 131)]
    assert "Showing 25–30 of 30 cats" in response.content.decode()


def test_page_controls_link_to_each_page_and_mark_the_current_one(client, thirty_cats):
    page = get(client, "?page=2").content.decode()

    assert 'aria-current="page">2<' in page
    assert 'href="?page=1"' in page
    assert 'rel="prev"' in page
    assert 'rel="next"' not in page


@pytest.mark.parametrize("bad", ["0", "abc", "-1", "", "2.5"])
def test_an_invalid_or_too_low_page_shows_the_first_page(client, thirty_cats, bad):
    assert ids_on(get(client, f"?page={bad}"))[0] == "A101"


def test_a_page_past_the_end_shows_the_last_page(client, thirty_cats):
    response = get(client, "?page=99")

    assert ids_on(response)[0] == "A125"
    assert "Showing 25–30 of 30 cats" in response.content.decode()


def test_page_links_keep_the_rest_of_the_address(client, thirty_cats):
    page = get(client, "?sort=newest&page=1").content.decode()

    assert 'href="?sort=newest&amp;page=2"' in page


def test_one_page_of_results_has_no_page_controls(client, feed):
    feed.get(API_URL, json=[feed_row(f"A{n}") for n in range(1, 25)])

    page = get(client).content.decode()

    assert "Showing 1–24 of 24 cats" in page
    assert 'aria-label="Pages of results"' not in page
