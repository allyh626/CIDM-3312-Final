"""Site-wide behaviour: settings, the required disclaimer, and friendly error pages."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
import responses
from django.test import RequestFactory
from django.views.defaults import server_error

from cats.feed import API_URL
from cats.tests.conftest import feed_row

ROOT = Path(__file__).resolve().parent.parent

DISCLAIMER = (
    "The data made available here has been modified for use from its original source, which is "
    'Montgomery County, Maryland ("the County"). THE COUNTY MAKES NO REPRESENTATIONS OR '
    "WARRANTIES AS TO THE COMPLETENESS, ACCURACY, OR TIMELINESS OF ANY DATA. THE COUNTY "
    "EXPRESSLY DISCLAIMS ALL WARRANTIES, WHETHER EXPRESS OR IMPLIED, INCLUDING ANY IMPLIED "
    "WARRANTIES OF MERCHANTABILITY OR FITNESS FOR A PARTICULAR PURPOSE. THE COUNTY MAKES NO "
    "REPRESENTATION OR WARRANTY AS TO THE WEBISTE OR APPLICATION USING DATA DRAWN FROM "
    "DATA.MONTGOMERYCOUNTYMD.GOV OR FOR THE USEFULNESS OR INTEGRITY OF THE WEB SITE OR "
    "APPLICATION. The data is subject to change and possible deletion, temporarily or "
    "permanently. It is understood that the information contained in the web feed is being used "
    "at one's own risk."
)


def test_startup_fails_with_a_clear_error_when_the_secret_key_is_missing():
    env = {**os.environ, "DJANGO_SECRET_KEY": "", "DJANGO_SETTINGS_MODULE": "config.settings"}
    result = subprocess.run(
        [sys.executable, "-c", "import django; django.setup()"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY is not set" in result.stderr


def test_production_settings_come_from_the_environment():
    """On Render: Neon's pooled Postgres with SSL, Render's host name, and HTTPS-only cookies."""
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings",
        "DJANGO_SECRET_KEY": "x" * 50,
        "DJANGO_DEBUG": "",
        "DJANGO_HTTPS": "true",
        "RENDER_EXTERNAL_HOSTNAME": "cat-finder.onrender.com",
        "DATABASE_URL": "postgresql://u:p@ep-cat-pooler.us-east-2.aws.neon.tech/neondb",
    }
    script = (
        "import django; django.setup(); from django.conf import settings as s; "
        "db = s.DATABASES['default']; "
        "print(db['ENGINE'], db['OPTIONS'].get('sslmode'), db['DISABLE_SERVER_SIDE_CURSORS'], "
        "s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS, s.SESSION_COOKIE_SECURE, "
        "s.CSRF_COOKIE_SECURE, s.SECURE_SSL_REDIRECT, s.DEBUG)"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == [
        "django.db.backends.postgresql",
        "require",
        "True",
        "['cat-finder.onrender.com']",
        "['https://cat-finder.onrender.com']",
        "True",
        "True",
        "True",
        "False",
    ]


def test_env_example_lists_every_setting_with_blank_values():
    lines = [
        line
        for line in (ROOT / ".env.example").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    names = {line.split("=", 1)[0] for line in lines}

    assert {"DJANGO_SECRET_KEY", "DJANGO_DEBUG", "DATABASE_URL", "SOCRATA_APP_TOKEN"} <= names
    assert all(line.split("=", 1)[1] == "" for line in lines)


def test_debug_is_off_unless_turned_on(settings):
    assert settings.DEBUG is False


@responses.activate
def test_the_search_page_footer_has_the_full_county_disclaimer(client):
    responses.get(API_URL, json=[])
    assert DISCLAIMER in client.get("/").content.decode()


@responses.activate
def test_the_disclaimer_is_shown_even_when_the_feed_fails(client):
    responses.get(API_URL, status=500)
    assert DISCLAIMER in client.get("/").content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "path",
    ["/cats/A542376/", "/cats/GONE1/", "/accounts/login/", "/accounts/signup/"],
    ids=["cat-page", "gone-cat-page", "sign-in", "sign-up"],
)
@responses.activate
def test_every_other_page_has_the_full_county_disclaimer(client, path):
    responses.get(API_URL, json=[feed_row("A542376")])
    assert DISCLAIMER in client.get(path).content.decode()


@pytest.mark.django_db
@responses.activate
def test_signed_in_pages_have_the_full_county_disclaimer(client, django_user_model):
    responses.get(API_URL, json=[feed_row("A542376")])
    client.force_login(django_user_model.objects.create_user("ally"))

    assert DISCLAIMER in client.get("/").content.decode()
    assert DISCLAIMER in client.get("/cats/A542376/").content.decode()


def test_an_unknown_page_gets_the_friendly_404_with_the_disclaimer(client):
    response = client.get("/no-such-page/")

    assert response.status_code == 404
    page = response.content.decode()
    assert "We couldn" in page and "find that page" in page
    assert DISCLAIMER in page


@pytest.mark.django_db
def test_the_500_page_is_friendly_and_has_the_disclaimer():
    response = server_error(RequestFactory().get("/"))

    assert response.status_code == 500
    page = response.content.decode()
    assert "Something went wrong on our end" in page
    assert DISCLAIMER in page
    assert "Traceback" not in page


# close() fires request_finished, which checks the DB connection an earlier test opened.
@pytest.mark.django_db
def test_styles_and_the_placeholder_are_served_with_debug_off(client, settings):
    assert settings.DEBUG is False
    for path in ("/static/css/site.css", "/static/img/cat-placeholder.svg"):
        response = client.get(path)
        assert response.status_code == 200, path
        response.close()
