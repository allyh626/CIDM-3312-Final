"""The public Search page lists every cat as a photo card."""

from django.urls import reverse

from cats.feed import API_URL
from cats.tests.conftest import feed_row


def search(client):
    return client.get(reverse("cats:search")).content.decode()


def test_search_is_public_and_lists_every_cat_as_a_card(client, feed):
    feed.get(API_URL, json=[feed_row("A1", petname="*JULIUS"), feed_row("A2", petname="STAR")])

    page = search(client)

    assert page.count('data-animal-id="') == 2
    assert "Julius" in page and "Star" in page
    assert "Showing 1–2 of 2 cats" in page


def test_a_card_shows_photo_name_age_sex_and_coat(client, feed):
    feed.get(
        API_URL,
        json=[
            feed_row(
                "A544735", petname="*ROMAN", petage="1 YEAR 6 MONTHS", sex="S", breed="DOMESTIC LH"
            )
        ],
    )

    page = search(client)

    assert 'src="https://petharbor.com/get_image.asp?res=DETAIL&amp;id=A544735' in page
    assert "Roman" in page
    assert "1 year 6 months" in page
    assert "Female (spayed)" in page
    assert "Longhair" in page
    assert "petharbor.com" in page and "http://www.petharbor.com" not in page


def test_photos_lazy_load_and_fall_back_to_the_local_placeholder(client, feed):
    feed.get(API_URL, json=[feed_row()])

    page = search(client)

    assert 'loading="lazy"' in page
    assert "onerror=" in page and "img/cat-placeholder.svg" in page


def test_a_cat_with_no_photo_shows_the_placeholder(client, feed):
    feed.get(API_URL, json=[feed_row(url=None)])

    assert 'src="/static/img/cat-placeholder.svg"' in search(client)


def test_an_empty_list_says_so_plainly(client, feed):
    feed.get(API_URL, json=[])

    assert "The shelter has no cats listed right now" in search(client)


def test_the_crossing_location_is_never_shown(client, feed):
    feed.get(API_URL, json=[feed_row(crossing="10500 CONNECTICUT AVE, KENSINGTON MD 20895")])

    assert "CONNECTICUT" not in search(client).upper()
