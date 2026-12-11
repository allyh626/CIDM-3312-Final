"""Signing in and out with Django's built-in views, and the navigation that reflects it."""

import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

PASSWORD = "tabby-cat-window-42"


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("ally", password=PASSWORD)


def nav(client):
    """A page that skips the feed, so its navigation can be read."""
    return client.get(reverse("login")).content.decode()


def test_signing_in_goes_to_search(client, user):
    response = client.post(reverse("login"), {"username": "ally", "password": PASSWORD})

    assert response["Location"] == reverse("cats:search")
    assert client.session.get("_auth_user_id") == str(user.pk)


def test_a_wrong_password_shows_a_clear_error(client, user):
    response = client.post(reverse("login"), {"username": "ally", "password": "wrong"})

    page = response.content.decode()
    assert response.status_code == 200
    assert "Please enter a correct username and password." in page
    assert "_auth_user_id" not in client.session


def test_a_sign_in_next_on_another_site_is_ignored(client, user):
    response = client.post(
        reverse("login"),
        {"username": "ally", "password": PASSWORD, "next": "https://evil.example/"},
    )

    assert response["Location"] == reverse("cats:search")


def test_visitors_see_sign_in_and_sign_up_in_the_navigation(client):
    page = nav(client)

    assert 'id="nav-sign-in"' in page and 'id="nav-sign-up"' in page
    assert 'id="sign-out-form"' not in page


def test_signed_in_users_see_their_name_and_sign_out(client, user):
    client.force_login(user)

    page = nav(client)

    assert "Signed in as <strong>ally</strong>" in page
    assert 'id="sign-out-form"' in page
    assert 'id="nav-sign-in"' not in page and 'id="nav-sign-up"' not in page


def test_signing_out_ends_the_session_and_goes_to_search(client, user):
    client.force_login(user)

    response = client.post(reverse("logout"))

    assert response["Location"] == reverse("cats:search")
    assert "_auth_user_id" not in client.session
    assert 'id="nav-sign-in"' in nav(client)


@pytest.mark.parametrize("path", ["/accounts/password_reset/", "/accounts/password_change/"])
def test_password_reset_and_change_pages_are_not_offered(client, path):
    # Out of scope in the PRD, and there is no email set up to send resets.
    assert client.get(path).status_code == 404
