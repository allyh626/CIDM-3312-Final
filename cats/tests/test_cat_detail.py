"""The public cat detail page."""

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.tests.conftest import feed_row

GONE_MESSAGE = "This cat is no longer listed at the shelter. It may have been adopted."


def test_a_cat_that_is_not_listed_gets_a_plain_message_and_a_way_back(client, feed):
    feed.get(API_URL, json=[feed_row("A1")])

    response = client.get(reverse("cats:detail", args=["A999"]))

    page = response.content.decode()
    assert response.status_code == 404
    assert GONE_MESSAGE in page
    assert f'href="{reverse("cats:search")}"' in page
    assert "24petconnect.com" not in page


def detail(client, animal_id="A544735"):
    return client.get(reverse("cats:detail", args=[animal_id]))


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


def test_a_listed_cat_shows_every_mapped_field_and_the_arrival_date(client, feed):
    feed.get(API_URL, json=[feed_row("A1"), roman()])

    response = detail(client)

    page = response.content.decode()
    assert response.status_code == 200
    assert "<h1" in page and "Roman" in page
    assert "1 year 6 months" in page
    assert "Young (1–2)" in page
    assert "Female (spayed)" in page
    assert "Domestic Longhair (Longhair)" in page
    assert "Brown Tabby / White" in page
    assert "November 3, 2026" in page
    assert "Julius" not in page


def test_the_photo_is_rewritten_lazy_loaded_and_falls_back(client, feed):
    feed.get(API_URL, json=[roman()])

    page = detail(client).content.decode()

    assert 'src="https://petharbor.com/get_image.asp?res=DETAIL&amp;id=A544735' in page
    assert "http://www.petharbor.com" not in page
    assert 'loading="lazy"' in page
    assert "onerror=" in page and "img/cat-placeholder.svg" in page


def test_view_at_shelter_links_to_the_cats_24petconnect_page(client, feed):
    feed.get(API_URL, json=[roman()])

    page = detail(client).content.decode()

    assert (
        'href="https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/A544735"' in page
    )
    assert "View at shelter" in page


def test_the_shelter_box_shows_name_address_phone_and_how_to_adopt(client, feed):
    feed.get(API_URL, json=[roman()])

    page = detail(client).content.decode()

    assert "Montgomery County Animal Services and Adoption Center" in page
    assert "7315 Muncaster Mill Road" in page
    assert "Derwood, MD 20855" in page
    assert "240-773-5900" in page
    assert (
        'href="https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/how-adopt"'
        in page
    )


def test_a_feed_failure_shows_a_plain_message_not_an_error_page(client, feed):
    feed.get(API_URL, status=503)

    response = detail(client)

    page = response.content.decode()
    assert response.status_code == 200
    assert "The shelter&#x27;s listing service isn&#x27;t available right now." in page
    assert "Traceback" not in page
    assert "24petconnect.com" not in page


def test_the_detail_page_uses_the_cached_list(client, feed):
    call = feed.get(API_URL, json=[roman()])

    detail(client)
    detail(client)
    client.get(reverse("cats:search"))

    assert call.call_count == 1


def test_search_cards_link_to_each_cats_page(client, feed):
    feed.get(API_URL, json=[roman()])

    page = client.get(reverse("cats:search")).content.decode()

    assert f'href="{reverse("cats:detail", args=["A544735"])}"' in page


@pytest.mark.django_db
def test_signed_in_users_do_not_see_sign_in_to_save(client, feed, django_user_model):
    feed.get(API_URL, json=[roman()])
    client.force_login(django_user_model.objects.create_user("ally"))

    assert 'id="sign-in-to-save"' not in detail(client).content.decode()


def test_visitors_see_sign_in_to_save(client, feed):
    feed.get(API_URL, json=[roman()])

    assert 'id="sign-in-to-save"' in detail(client).content.decode()


def test_a_listed_cat_with_its_id_in_the_wrong_case_goes_to_its_page(client, feed):
    feed.get(API_URL, json=[roman()])

    response = client.get(reverse("cats:detail", args=["a544735"]))

    assert response.status_code == 301
    assert response["Location"] == reverse("cats:detail", args=["A544735"])


def test_a_403_from_the_feed_reads_sensibly_on_a_cat_page(client, feed):
    feed.get(API_URL, status=403)

    page = detail(client).content.decode()

    assert "temporarily unavailable" in page
    assert "Search is" not in page
