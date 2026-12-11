"""The one note on a saved cat, and when it was last edited."""

from datetime import UTC, datetime

import pytest
from django.urls import reverse

from cats.models import Cat, SavedCat

pytestmark = pytest.mark.django_db

LONG_AGO = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def saved_cat(user, animal_id="A544735", name="Roman"):
    cat, _ = Cat.objects.get_or_create(animal_id=animal_id, defaults={"name": name})
    return SavedCat.objects.create(user=user, cat=cat)


def test_the_note_edited_time_changes_only_when_the_note_changes(client, django_user_model):
    user = django_user_model.objects.create_user("ally")
    saved = saved_cat(user)
    client.force_login(user)
    url = reverse("cats:saved-cat", args=[saved.pk])

    client.post(url, {"note": "Shy but sweet."})
    saved.refresh_from_db()
    assert saved.note == "Shy but sweet."
    assert saved.note_edited is not None

    # Pretend that edit was long ago, so any later change to the time is visible.
    SavedCat.objects.filter(pk=saved.pk).update(note_edited=LONG_AGO)
    client.post(url, {"note": "Shy but sweet."})
    saved.refresh_from_db()
    assert saved.note_edited == LONG_AGO

    client.post(url, {"note": "Met her Saturday. Loves feather toys."})
    saved.refresh_from_db()
    assert saved.note == "Met her Saturday. Loves feather toys."
    assert saved.note_edited > LONG_AGO


def test_a_note_over_5000_characters_is_refused_with_a_form_error(
    empty_feed, client, django_user_model
):
    user = django_user_model.objects.create_user("ally")
    saved = saved_cat(user)
    client.force_login(user)

    response = client.post(reverse("cats:saved-cat", args=[saved.pk]), {"note": "x" * 5001})

    saved.refresh_from_db()
    assert response.status_code == 200
    assert "Ensure this value has at most 5000 characters" in response.content.decode()
    assert saved.note == ""
