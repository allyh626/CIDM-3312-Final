"""The one HTTP client for the Montgomery County "Adoptable Pets" feed (SODA 2.1).

Adapted from scripts/check_api.py. Every failure is raised as FeedError, whose
message is plain language, ready to show to a user.
"""

import logging

import requests
from django.conf import settings
from django.core.cache import cache

from .mapping import map_row

logger = logging.getLogger(__name__)

# SODA 2.1. Do not switch to SODA3 (/api/v3/...): it refuses requests without a token.
API_URL = "https://data.montgomerycountymd.gov/resource/e54u-qx42.json"
TIMEOUT_SECONDS = 10
USER_AGENT = "cat-finder/1.0 (student project)"

CACHE_KEY = "cats:listed"
CACHE_SECONDS = 10 * 60

# One request returns every cat (about 50), newest arrivals first. No paging.
QUERY = {
    "$select": "animalid, petname, petage, sex, breed, color, indate, url",
    "$where": "animaltype = 'CAT'",
    "$order": "indate DESC, animalid",
    "$limit": 1000,
}


UNREACHABLE = "We couldn't reach the shelter's listing service. Please try again in a few minutes."
BUSY = "The shelter's listing service is busy. Please try again in a minute."
CONFIG_PROBLEM = "The shelter's cat list is temporarily unavailable. Please try again later."
APP_BUG = "Something went wrong with our search. Please try again later."
UNAVAILABLE = "The shelter's listing service isn't available right now. Please try again later."


class FeedError(Exception):
    """The feed could not be used. The message is plain language."""


def describe_error(response):
    """The plain-language message for an unsuccessful response. A 400 is logged."""
    status = response.status_code
    if status == 429:
        return BUSY
    if status == 403:
        # A rejected app token: a configuration problem, not the visitor's.
        logger.error("County feed refused the request (403). Check SOCRATA_APP_TOKEN.")
        return CONFIG_PROBLEM
    if status == 400:
        # The app sent a query the feed didn't understand: a bug in this app.
        try:
            detail = response.json().get("message", "")
        except ValueError, AttributeError:
            detail = response.text[:500]
        logger.error("County feed rejected the query (400): %s", detail)
        return APP_BUG
    return UNAVAILABLE


def fetch_rows():
    """Every cat row from the feed, or FeedError."""
    headers = {"User-Agent": USER_AGENT}
    if settings.SOCRATA_APP_TOKEN:
        headers["X-App-Token"] = settings.SOCRATA_APP_TOKEN
    try:
        response = requests.get(API_URL, params=QUERY, headers=headers, timeout=TIMEOUT_SECONDS)
    except requests.RequestException:
        raise FeedError(UNREACHABLE) from None
    if not response.ok:
        raise FeedError(describe_error(response))
    try:
        rows = response.json()
    except ValueError:
        raise FeedError(UNAVAILABLE) from None
    if not isinstance(rows, list):
        raise FeedError(UNAVAILABLE)
    return rows


def get_cats():
    """Every listed cat, mapped for display, newest arrivals first. Raises FeedError.

    The list is cached for 10 minutes; the first use after that fetches it again.
    A failure is never cached, and there is no backup copy.
    """
    cats = cache.get(CACHE_KEY)
    if cats is None:
        cats = [cat for cat in map(map_row, fetch_rows()) if cat is not None]
        cache.set(CACHE_KEY, cats, CACHE_SECONDS)
    return cats
