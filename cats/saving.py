"""Saving a cat: the one function the pages and (later) the API both use."""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .feed import get_cats
from .models import Cat, Collection, SavedCat
from .search import find_cat

NOT_LISTED = (
    "This cat is no longer listed at the shelter, so it couldn't be saved. "
    "It may have been adopted."
)
ALREADY_SAVED = "You've already saved {name}, so nothing new was added."
COLLECTION_GONE = (
    "One of the chosen collections no longer exists, so the cat wasn't saved. "
    "Choose again and save."
)


class SaveError(Exception):
    """The cat couldn't be saved. The message is plain language."""


class CatNotListed(SaveError):
    def __init__(self):
        super().__init__(NOT_LISTED)


class CollectionGone(SaveError):
    """A chosen collection was deleted (for example in another tab) before the save."""

    def __init__(self):
        super().__init__(COLLECTION_GONE)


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


def save_cat(user, animal_id, collections=()):
    """Save a listed cat for user and return the new SavedCat.

    Raises CatNotListed when the cat isn't in the cached list, AlreadySaved
    when the user saved it before, and FeedError when the list can't be read.
    The Cat row is shared: created the first time anyone saves the cat, and its
    snapshot refreshed from the cached list on every save.

    collections are the user's own Collection objects to add the new saved cat
    to; none is fine. Callers check them first (the page form and the API
    serializer offer only the user's own); anyone else's is a programming error.
    """
    collections = list(collections)
    if any(collection.user_id != user.pk for collection in collections):
        raise ValueError("Collections must belong to the user saving the cat.")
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
            if collections:
                # Lock the chosen collections so none can be deleted mid-save.
                ids = {collection.pk for collection in collections}
                found = Collection.objects.select_for_update().filter(pk__in=ids, user=user)
                if found.count() != len(ids):
                    raise CollectionGone()
            saved = SavedCat.objects.create(user=user, cat=cat)
            saved.collections.add(*collections)
            return saved
    except IntegrityError:
        # Another tab saved the same cat a moment ago.
        existing = find_saved_cat(user, listed.animal_id)
        if existing is None:
            raise
        raise AlreadySaved(existing) from None
