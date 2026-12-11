"""Saving a cat: the one function the pages and (later) the API both use."""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .feed import get_cats
from .models import Cat, SavedCat
from .search import find_cat

NOT_LISTED = (
    "This cat is no longer listed at the shelter, so it couldn't be saved. "
    "It may have been adopted."
)
ALREADY_SAVED = "You've already saved {name}, so nothing new was added."


class SaveError(Exception):
    """The cat couldn't be saved. The message is plain language."""


class CatNotListed(SaveError):
    def __init__(self):
        super().__init__(NOT_LISTED)


class AlreadySaved(SaveError):
    """The user has saved this cat before. saved_cat is their existing copy."""

    def __init__(self, saved_cat):
        super().__init__(ALREADY_SAVED.format(name=saved_cat.cat.name))
        self.saved_cat = saved_cat


def fit(field_name, value):
    """Text trimmed to its Cat column's length, so an odd feed value can't break a save."""
    return (value or "")[: Cat._meta.get_field(field_name).max_length]


def snapshot_fields(listed):
    """The Cat fields for a ListedCat as the feed shows it now: details, Available, checked now."""
    photo_url = listed.photo_url or ""
    if len(photo_url) > Cat._meta.get_field("photo_url").max_length:
        photo_url = ""  # A cut-off link would be broken; the placeholder shows instead.
    return {
        "name": fit("name", listed.name),
        "age_text": fit("age_text", listed.age_text),
        "sex": fit("sex", listed.sex_label),
        "breed": fit("breed", listed.breed),
        "color": fit("color", listed.color),
        "photo_url": photo_url,
        "arrived": listed.arrived,
        "status": Cat.Status.AVAILABLE,
        "last_checked": timezone.now(),
    }


def find_saved_cat(user, animal_id):
    """The user's saved copy of the cat with this animal ID (any case), or None."""
    if not user.is_authenticated:
        return None
    return (
        SavedCat.objects.select_related("cat")
        .filter(user=user, cat__animal_id__iexact=animal_id)
        .first()
    )


def save_cat(user, animal_id):
    """Save a listed cat for user and return the new SavedCat.

    Raises CatNotListed when the cat isn't in the cached list, AlreadySaved
    when the user saved it before, and FeedError when the list can't be read.
    The Cat row is shared: created the first time anyone saves the cat, and its
    snapshot refreshed from the cached list on every save.
    """
    listed = find_cat(get_cats(), animal_id)
    if listed is None:
        raise CatNotListed()
    existing = find_saved_cat(user, listed.animal_id)
    if existing is not None:
        raise AlreadySaved(existing)
    try:
        with transaction.atomic():
            cat, _ = Cat.objects.update_or_create(
                animal_id=listed.animal_id, defaults=snapshot_fields(listed)
            )
            return SavedCat.objects.create(user=user, cat=cat)
    except IntegrityError:
        # Another tab saved the same cat a moment ago.
        existing = find_saved_cat(user, listed.animal_id)
        if existing is None:
            raise
        raise AlreadySaved(existing) from None
