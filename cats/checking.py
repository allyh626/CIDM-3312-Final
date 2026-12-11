"""Checking a user's saved cats against the shelter's current list.

Pages (and later the API) call this whenever saved cats are shown. There is no
refresh button, scheduled job or background worker.
"""

from django.utils import timezone

from .feed import get_cats
from .models import Cat
from .saving import snapshot_fields


def check_saved_cats(user):
    """Bring every cat the user saved up to date with the cached list.

    Listed cats get a fresh snapshot, status Available and a new last-checked
    time; that includes a cat that left and came back under the same ID. Cats
    missing from the list become No longer listed and keep their snapshot.
    Animal IDs match ignoring case, as they do everywhere else in the app.
    A user with no saved cats never waits on the feed.
    Raises FeedError when the list can't be read, before anything changes.
    """
    cats = list(Cat.objects.filter(saves__user=user).distinct())
    if not cats:
        return
    listed = {cat.animal_id.casefold(): cat for cat in get_cats()}
    for cat in cats:
        found = listed.get(cat.animal_id.casefold())
        if found is not None:
            for field, value in snapshot_fields(found).items():
                setattr(cat, field, value)
        else:
            cat.status = Cat.Status.GONE
            cat.last_checked = timezone.now()
        cat.save()
