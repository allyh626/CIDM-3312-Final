"""A user can't see, edit or remove another user's saved cat: it behaves as "not found"."""

import pytest
from django.urls import reverse

from cats.models import Cat, SavedCat

pytestmark = pytest.mark.django_db


def test_another_users_saved_cat_returns_404_for_view_edit_and_delete(client, django_user_model):
    owner = django_user_model.objects.create_user("ally")
    cat = Cat.objects.create(animal_id="A544735", name="Roman")
    saved = SavedCat.objects.create(user=owner, cat=cat, note="Ally's private note")
    client.force_login(django_user_model.objects.create_user("sam"))
    page = reverse("cats:saved-cat", args=[saved.pk])
    delete = reverse("cats:saved-cat-delete", args=[saved.pk])

    responses = {
        "view": client.get(page),
        "edit": client.post(page, {"note": "Sam was here"}),
        "delete confirmation": client.get(delete),
        "delete": client.post(delete),
    }

    assert {action: r.status_code for action, r in responses.items()} == {
        "view": 404,
        "edit": 404,
        "delete confirmation": 404,
        "delete": 404,
    }
    assert "Ally&#x27;s private note" not in responses["view"].content.decode()
    saved.refresh_from_db()
    assert saved.note == "Ally's private note"
