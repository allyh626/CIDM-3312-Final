"""Fixtures for every test package: a fresh cache and a faked county feed."""

import pytest
import responses as responses_lib
from django.core.cache import cache


@pytest.fixture(autouse=True)
def clear_cache():
    """Each test starts with no cached cat list."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def feed():
    """Fakes the county feed. Any request that wasn't registered fails the test."""
    with responses_lib.RequestsMock(assert_all_requests_are_fired=False) as mock:
        yield mock
