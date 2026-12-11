from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Cat(models.Model):
    """One cat that someone has saved, shared by every user who saves it.

    The snapshot fields hold the cat's details as last seen in the feed, so a
    saved cat still makes sense after it leaves the shelter.
    """

    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        GONE = "gone", "No longer listed"

    animal_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    age_text = models.CharField(max_length=100, blank=True)
    sex = models.CharField(max_length=30, blank=True)
    breed = models.CharField(max_length=100, blank=True)
    color = models.CharField(max_length=100, blank=True)
    photo_url = models.URLField(max_length=500, blank=True)
    arrived = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    last_checked = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.animal_id})"

    @property
    def is_available(self):
        return self.status == self.Status.AVAILABLE


class SavedCat(models.Model):
    """One user's saved copy of one cat, with their note."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_cats"
    )
    # A Cat that saved cats still point to can't be deleted.
    cat = models.ForeignKey(Cat, on_delete=models.PROTECT, related_name="saves")
    note = models.TextField(blank=True, default="")
    # Set only when the note's text changes.
    note_edited = models.DateTimeField(null=True, blank=True)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "cat"], name="unique_saved_cat_per_user"),
        ]

    def __str__(self):
        return f"{self.cat.name} saved by {self.user}"


class Collection(models.Model):
    """One of a user's named groups of saved cats. "Saved Cats" is not a Collection."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="collections"
    )
    name = models.CharField(max_length=60)
    saved_cats = models.ManyToManyField(SavedCat, blank=True, related_name="collections")

    class Meta:
        ordering = [Lower("name"), "pk"]
        constraints = [
            models.UniqueConstraint(
                "user", Lower("name"), name="unique_collection_name_per_user_ci"
            ),
        ]

    def __str__(self):
        return self.name
