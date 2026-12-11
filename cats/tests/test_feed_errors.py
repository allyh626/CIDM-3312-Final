"""When the county feed fails, Search shows a plain-language message, never an error page."""

import logging

import pytest
import requests
from django.urls import reverse
from django.utils.html import escape

from cats.feed import API_URL

UNREACHABLE = "We couldn't reach the shelter's listing service. Please try again in a few minutes."
BUSY = "The shelter's listing service is busy. Please try again in a minute."
CONFIG_PROBLEM = "The shelter's cat list is temporarily unavailable. Please try again later."
APP_BUG = "Something went wrong with our search. Please try again later."
UNAVAILABLE = "The shelter's listing service isn't available right now. Please try again later."


def fake_failure(feed, failure):
    kind, value = failure
    if kind == "raise":
        feed.get(API_URL, body=value)
    elif kind == "status":
        feed.get(API_URL, status=value, json={"error": True, "message": "nope"})
    else:
        feed.get(API_URL, json=value)


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (("raise", requests.Timeout()), UNREACHABLE),
        (("raise", requests.ConnectionError()), UNREACHABLE),
        (("status", 429), BUSY),
        (("status", 403), CONFIG_PROBLEM),
        (("status", 400), APP_BUG),
        (("status", 404), UNAVAILABLE),
        (("status", 500), UNAVAILABLE),
        (("status", 503), UNAVAILABLE),
        (("json", {"message": "not a list"}), UNAVAILABLE),
    ],
    ids=["timeout", "connection", "429", "403", "400", "404", "500", "503", "not-a-list"],
)
def test_search_explains_feed_failures_in_plain_language(client, feed, failure, message):
    fake_failure(feed, failure)

    response = client.get(reverse("cats:search"))

    assert response.status_code == 200
    assert escape(message) in response.content.decode()
    assert 'data-animal-id="' not in response.content.decode()


def test_a_400_from_the_feed_is_logged_as_an_app_bug(client, feed, caplog):
    feed.get(API_URL, status=400, json={"message": "Could not parse SoQL query"})

    with caplog.at_level(logging.ERROR, logger="cats.feed"):
        client.get(reverse("cats:search"))

    errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
    assert errors, "a 400 from the feed should be logged as an error"
    assert "Could not parse SoQL query" in errors[0].getMessage()
