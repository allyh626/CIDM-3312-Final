"""The public, read-only cat API: the same search as the Search page, as JSON."""

import re

import pytest
from django.urls import reverse, reverse_lazy

from cats.feed import API_URL, BUSY
from cats.tests.conftest import feed_row


def page_ids(client, query):
    page = client.get(reverse("cats:search") + query).content.decode()
    return re.findall(r'data-animal-id="([^"]+)"', page)


def test_the_api_returns_the_same_cats_in_the_same_order_as_the_search_page(client, feed):
    # 30 male tabbies of different ages, plus cats the filters should drop.
    rows = [
        feed_row(f"A{n:03}", sex="N" if n % 2 else "M", color="BRN TABBY", petage=f"{n} MONTHS")
        for n in range(1, 31)
    ]
    rows += [feed_row("B001", sex="S", color="BRN TABBY"), feed_row("B002", color="BLACK")]
    feed.get(API_URL, json=rows)
    query = "?sex=male&color=tabby&sort=oldest&page=2"

    response = client.get(reverse("api:cat-list") + query)

    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 30
    api_ids = [cat["animal_id"] for cat in data["results"]]
    assert api_ids == page_ids(client, query)
    assert api_ids == [f"A{n:03}" for n in range(6, 0, -1)]


def test_one_cat_by_animal_id_or_a_readable_404_when_it_isnt_listed(client, feed):
    feed.get(API_URL, json=[feed_row("A542376", petname="*JULIUS")])

    found = client.get(reverse("api:cat-detail", args=["A542376"]))
    gone = client.get(reverse("api:cat-detail", args=["A999999"]))

    assert found.status_code == 200
    assert found.json()["animal_id"] == "A542376"
    assert found.json()["name"] == "Julius"
    assert gone.status_code == 404
    assert gone.json() == {
        "detail": "This cat is no longer listed at the shelter. It may have been adopted."
    }


@pytest.mark.parametrize(
    "url", [reverse_lazy("api:cat-list"), reverse_lazy("api:cat-detail", args=["A1"])]
)
def test_a_feed_failure_is_a_503_with_the_plain_language_message(client, feed, url):
    feed.get(API_URL, status=429)
    # See what a real API client would see, instead of the test client re-raising errors.
    client.raise_request_exception = False

    response = client.get(url)

    assert response.status_code == 503
    assert response.json() == {"detail": BUSY}


def test_the_cat_api_needs_no_sign_in_and_the_root_lists_it(client, feed):
    feed.get(API_URL, json=[feed_row("A1")])

    assert client.get(reverse("api:cat-list")).status_code == 200
    assert client.get(reverse("api:cat-detail", args=["A1"])).status_code == 200
    assert "cats" in client.get(reverse("api:api-root")).json()


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_write_methods_are_rejected(client, django_user_model, feed, method):
    feed.get(API_URL, json=[feed_row("A1")])
    client.force_login(django_user_model.objects.create_user("ally", password="pw-12345-long"))

    list_response = getattr(client, method)(reverse("api:cat-list"), {}, "application/json")
    detail_response = getattr(client, method)(
        reverse("api:cat-detail", args=["A1"]), {}, "application/json"
    )

    assert list_response.status_code == 405
    assert detail_response.status_code == 405


def test_a_result_has_every_mapped_field(client, feed):
    feed.get(
        API_URL,
        json=[
            feed_row(
                "A544735",
                petname="*ROMAN",
                petage="1 YEAR 6 MONTHS",
                sex="S",
                breed="DOMESTIC LH",
                color="BRN TABBY / WHITE",
                indate="2026-11-02T00:00:00.000",
            )
        ],
    )

    (cat,) = client.get(reverse("api:cat-list")).json()["results"]

    assert cat == {
        "animal_id": "A544735",
        "name": "Roman",
        "age": "1 year 6 months",
        "age_months": 18,
        "age_group": "young",
        "age_group_label": "Young (1–2)",
        "sex_code": "S",
        "sex": "Female (spayed)",
        "breed": "Domestic Longhair",
        "coat": "Longhair",
        "color": "Brown Tabby / White",
        "color_families": ["Tabby", "White"],
        "photo_url": "https://petharbor.com/get_image.asp?res=DETAIL&id=A544735&location=MONT",
        "listing_url": "https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/A544735",
        "arrived": "2026-11-02",
    }


def test_pages_hold_24_and_an_out_of_range_or_invalid_page_clamps(client, feed):
    feed.get(API_URL, json=[feed_row(f"A{n:03}") for n in range(30)])
    url = reverse("api:cat-list")

    first = client.get(url).json()
    past_end = client.get(url + "?page=99").json()
    not_a_number = client.get(url + "?page=abc").json()

    assert first["count"] == 30 and len(first["results"]) == 24
    assert first["next"] is not None and first["previous"] is None
    assert len(past_end["results"]) == 6
    assert not_a_number["results"] == first["results"]


def test_invalid_filter_and_sort_values_are_ignored(client, feed):
    feed.get(API_URL, json=[feed_row("A1"), feed_row("A2")])

    response = client.get(reverse("api:cat-list") + "?age=puppy&sex=x&color=plaid&sort=random")

    assert response.status_code == 200
    assert response.json()["count"] == 2


def test_a_cat_id_in_a_different_case_still_finds_the_cat(client, feed):
    feed.get(API_URL, json=[feed_row("A542376")])

    response = client.get(reverse("api:cat-detail", args=["a542376"]))

    assert response.status_code == 200
    assert response.json()["animal_id"] == "A542376"


def test_the_browsable_page_reads_the_cat_list_once(client, feed, monkeypatch):
    # The list works once, then the feed fails (as when the cache expires mid-request).
    from cats import api
    from cats.feed import FeedError, get_cats

    feed.get(API_URL, json=[feed_row("A1")])
    calls = []

    def get_cats_once():
        calls.append(1)
        if len(calls) > 1:
            raise FeedError(BUSY)
        return get_cats()

    monkeypatch.setattr(api, "get_cats", get_cats_once)

    response = client.get(reverse("api:cat-list"), headers={"accept": "text/html"})

    assert response.status_code == 200
    assert "A1" in response.content.decode()
