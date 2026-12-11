"""Settings for pytest: a fixed secret key and no .env values that change behaviour."""

import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret-key-not-for-production")
os.environ["SOCRATA_APP_TOKEN"] = ""
os.environ["DATABASE_URL"] = ""
os.environ["DJANGO_DEBUG"] = "false"
os.environ["DJANGO_HTTPS"] = ""
os.environ["RENDER_EXTERNAL_HOSTNAME"] = ""

from .settings import *  # noqa: E402, F403
