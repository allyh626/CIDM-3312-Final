"""Every error a visitor can reach is a friendly page in the site's layout, with the disclaimer."""

import pytest
from django.test import Client
from django.urls import reverse

from tests.test_site import DISCLAIMER

pytestmark = pytest.mark.django_db

PASSWORD = "tabby-cat-window-42"


def assert_friendly(response, status, text):
    page = response.content.decode()
    assert response.status_code == status
    assert text in page
    assert DISCLAIMER in page
    assert "css/site.css" in page
    assert "CSRF verification failed" not in page and "Traceback" not in page


def test_a_form_from_an_out_of_date_tab_gets_a_friendly_page(django_user_model):
    django_user_model.objects.create_user("ally", password=PASSWORD)
    strict = Client(enforce_csrf_checks=True)

    response = strict.post(reverse("login"), {"username": "ally", "password": PASSWORD})

    assert_friendly(response, 403, "This form has expired")
    assert 'href="/"' in response.content.decode()


def test_the_expired_form_page_keeps_the_signed_in_navigation(django_user_model):
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(django_user_model.objects.create_user("ally"))

    page = strict.post(reverse("logout")).content.decode()

    assert "Signed in as <strong>ally</strong>" in page
    assert 'name="csrfmiddlewaretoken"' in page, "the page's Sign out button needs a fresh token"


def test_a_bad_host_name_gets_a_friendly_page():
    response = Client().get("/", HTTP_HOST="evil.example")

    assert_friendly(response, 400, "couldn")


def test_a_permission_error_gets_a_friendly_page(rf):
    from django.views.defaults import permission_denied

    response = permission_denied(rf.get("/"), exception=None)

    assert_friendly(response, 403, "allowed")


def test_opening_sign_out_directly_when_signed_in_asks_to_confirm(client, django_user_model):
    client.force_login(django_user_model.objects.create_user("ally"))

    response = client.get(reverse("logout"))

    assert_friendly(response, 200, "Sign out of Cat Finder?")
    assert "_auth_user_id" in client.session, "opening the page alone must not sign out"
    assert f'action="{reverse("logout")}"' in response.content.decode()


def test_opening_sign_out_directly_when_signed_out_goes_to_search(client):
    response = client.get(reverse("logout"))

    assert response.status_code == 302
    assert response["Location"] == reverse("cats:search")
