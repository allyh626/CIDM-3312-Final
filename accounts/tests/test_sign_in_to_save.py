"""A visitor on a cat's page signs in to save it and lands back on that cat."""

import re
from html import unescape

import pytest
from django.urls import reverse

from cats.feed import API_URL
from cats.tests.conftest import feed_row

pytestmark = pytest.mark.django_db

PASSWORD = "tabby-cat-window-42"


def link_href(page, element_id):
    match = re.search(rf'<a href="([^"]*)"[^>]*id="{element_id}"', page)
    assert match, f"no link with id {element_id}"
    return unescape(match.group(1))


def hidden_next(page):
    match = re.search(r'<input type="hidden" name="next" value="([^"]*)"', page)
    assert match, "the sign-in form doesn't carry next"
    return unescape(match.group(1))


def test_sign_in_to_save_returns_the_visitor_to_the_same_cat(client, feed, django_user_model):
    feed.get(API_URL, json=[feed_row("A542376")])
    django_user_model.objects.create_user("ally", password=PASSWORD)
    cat_page = reverse("cats:detail", args=["A542376"])

    sign_in_url = link_href(client.get(cat_page).content.decode(), "sign-in-to-save")
    sign_in_page = client.get(sign_in_url).content.decode()
    response = client.post(
        reverse("login"),
        {"username": "ally", "password": PASSWORD, "next": hidden_next(sign_in_page)},
    )

    assert response.status_code == 302
    assert response["Location"] == cat_page
