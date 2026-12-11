"""The county cat list is fetched at most once every 10 minutes."""

import time

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.tests.conftest import feed_row


@pytest.fixture
def clock(monkeypatch):
    """Lets a test move time forward. Starts at the real time."""
    real_time = time.time
    state = {"offset": 0.0}
    monkeypatch.setattr(time, "time", lambda: real_time() + state["offset"])

    def advance(seconds):
        state["offset"] += seconds

    return advance


def test_search_reuses_the_cat_list_for_ten_minutes(client, feed, clock):
    call = feed.get(API_URL, json=[feed_row("A542376")])
    url = reverse("cats:search")

    first = client.get(url)
    client.get(url)
    assert call.call_count == 1
    assert 'data-animal-id="A542376"' in first.content.decode()

    clock(9 * 60 + 50)
    client.get(url)
    assert call.call_count == 1, "the list should still be cached just under 10 minutes"

    clock(20)
    client.get(url)
    assert call.call_count == 2, "the list should be fetched again after 10 minutes"
