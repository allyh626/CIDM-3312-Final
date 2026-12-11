"""How the app talks to the county feed."""

import pytest
from django.test import override_settings
from django.urls import reverse

from cats.feed import API_URL, FeedError, get_cats
from cats.tests.conftest import feed_row


def test_the_request_uses_soda_2_1_with_a_timeout_and_user_agent(feed):
    feed.get(API_URL, json=[feed_row()])

    get_cats()

    request = feed.calls[0].request
    assert request.url.startswith("https://data.montgomerycountymd.gov/resource/e54u-qx42.json?")
    assert "animaltype" in request.url and "CAT" in request.url
    assert request.headers["User-Agent"].startswith("cat-finder/")
    assert feed.calls[0].request.req_kwargs["timeout"] == 10


def test_no_app_token_header_is_sent_when_the_setting_is_blank(feed):
    feed.get(API_URL, json=[])

    with override_settings(SOCRATA_APP_TOKEN=""):
        get_cats()

    assert "X-App-Token" not in feed.calls[0].request.headers


def test_the_app_token_header_is_sent_when_the_setting_is_set(feed):
    feed.get(API_URL, json=[])

    with override_settings(SOCRATA_APP_TOKEN="my-token"):
        get_cats()

    assert feed.calls[0].request.headers["X-App-Token"] == "my-token"


def test_a_failed_fetch_is_not_cached(feed, client):
    feed.get(API_URL, status=503)
    with pytest.raises(FeedError):
        get_cats()

    feed.replace("GET", API_URL, json=[feed_row("A542376")])
    response = client.get(reverse("cats:search"))

    assert 'data-animal-id="A542376"' in response.content.decode()
    assert len(feed.calls) == 2


def test_a_body_that_is_not_json_is_unavailable(feed):
    feed.get(API_URL, body="<html>maintenance</html>", content_type="text/html")
    with pytest.raises(FeedError, match="isn't available right now"):
        get_cats()


def test_rows_without_an_animal_id_are_dropped(feed):
    feed.get(API_URL, json=[feed_row("A1"), {"petname": "GHOST"}])
    assert [cat.animal_id for cat in get_cats()] == ["A1"]
