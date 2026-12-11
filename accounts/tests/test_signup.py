"""Creating an account."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

pytestmark = pytest.mark.django_db

PASSWORD = "tabby-cat-window-42"


def test_signing_up_creates_the_account_and_signs_the_user_in(client):
    response = client.post(
        reverse("accounts:signup"),
        {"username": "ally", "password1": PASSWORD, "password2": PASSWORD},
    )

    user = get_user_model().objects.get(username="ally")
    assert response.status_code == 302
    assert client.session.get("_auth_user_id") == str(user.pk)
    # The next request (any page that skips the feed) is made as the new user.
    assert client.get(reverse("accounts:signup")).wsgi_request.user == user


def sign_up(client, username="ally", password=PASSWORD, confirm=None, query=""):
    return client.post(
        reverse("accounts:signup") + query,
        {"username": username, "password1": password, "password2": confirm or password},
    )


def test_signing_up_goes_to_search_by_default(client):
    assert sign_up(client)["Location"] == reverse("cats:search")


def test_signing_up_from_sign_in_to_save_returns_to_the_cat(client):
    response = sign_up(client, query="?next=/cats/A542376/")

    assert response["Location"] == "/cats/A542376/"


def test_the_sign_up_form_carries_next_forward(client):
    page = client.get(reverse("accounts:signup") + "?next=/cats/A542376/").content.decode()

    assert '<input type="hidden" name="next" value="/cats/A542376/">' in page


def test_a_next_address_on_another_site_is_ignored(client):
    response = sign_up(client, query="?next=https://evil.example/")

    assert response["Location"] == reverse("cats:search")


def test_mismatched_passwords_show_a_clear_error_and_create_nothing(client):
    response = sign_up(client, confirm="something-else-entirely")

    page = response.content.decode()
    assert response.status_code == 200
    assert "The two password fields didn" in page
    assert not get_user_model().objects.exists()
    assert "_auth_user_id" not in client.session


def test_a_weak_password_is_rejected_with_the_reason(client):
    page = sign_up(client, password="password").content.decode()

    assert "This password is too common." in page
    assert not get_user_model().objects.exists()


def test_a_taken_username_is_rejected(client, django_user_model):
    django_user_model.objects.create_user("ally", password=PASSWORD)

    page = sign_up(client).content.decode()

    assert "A user with that username already exists." in page
    assert django_user_model.objects.count() == 1


def test_the_username_box_keeps_what_was_typed_after_an_error(client):
    page = sign_up(client, confirm="something-else-entirely").content.decode()

    assert 'value="ally"' in page
    assert PASSWORD not in page
