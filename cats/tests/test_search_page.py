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


def test_a_row_with_an_unsafe_animal_id_never_breaks_search(client, feed):
    feed.get(API_URL, json=[feed_row("A1"), feed_row("A12/34")])

    response = client.get(reverse("cats:search"))

    assert response.status_code == 200
    assert response.content.decode().count('data-animal-id="') == 1


def test_search_shows_the_shelters_location_at_the_top(client, feed):
    feed.get(API_URL, json=[feed_row()])

    page = search(client)

    location = page[page.index('id="shelter-location"') :]
    assert page.index('id="shelter-location"') < page.index('data-animal-id="')
    shelter = "Montgomery County Animal Services and Adoption Center"
    assert f"All cats located at the {shelter}" in location
    assert "7315 Muncaster Mill Road, Derwood, MD 20855" in location
    assert "240-773-5900" in location
    assert "adopt-pet/how-adopt" in location


def test_the_shelters_location_shows_even_when_the_feed_fails(client, feed):
    feed.get(API_URL, status=500)

    page = search(client)

    assert 'id="shelter-location"' in page
    assert "7315 Muncaster Mill Road" in page
