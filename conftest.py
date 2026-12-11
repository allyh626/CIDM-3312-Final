"""Fixtures for every test package: a fresh cache and a faked county feed."""

import socket

import pytest
import responses as responses_lib
from django.core.cache import cache


@pytest.fixture(autouse=True)
def clear_cache():
    """Each test starts with no cached cat list."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests never reach the real county feed: any outgoing connection fails the test.

    The feed fixture fakes requests before they open a connection, so it still works.
    """

    def refuse(*args, **kwargs):
        raise RuntimeError("Tests must not use the network. Use the feed fixture.")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture
def feed():
    """Fakes the county feed. Any request that wasn't registered fails the test."""
    with responses_lib.RequestsMock(assert_all_requests_are_fired=False) as mock:
        yield mock


@pytest.fixture
def empty_feed(feed):
    """A faked feed that lists no cats, for pages that check saved cats but don't care."""
    from cats.feed import API_URL

    feed.get(API_URL, json=[])
    return feed
