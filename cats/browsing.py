"""Filter and sort a user's saved cats for the My collections pages (and, later, the API).

The address carries short slugs (?status=gone&sort=name); a value that isn't one
of these slugs is ignored, never an error.
"""

from dataclasses import dataclass
from urllib.parse import urlencode

from django.db.models import F
from django.db.models.functions import Lower

STATUS_CHOICES = {"available": "Available", "gone": "No longer listed"}
SORT_CHOICES = {
    "saved-newest": "Date saved (newest)",
    "saved-oldest": "Date saved (oldest)",
    "name": "Name A–Z",
    "arrived": "Arrived at shelter (newest)",
}
DEFAULT_SORT = "saved-newest"

# Every ordering ends with the pk, so pages are stable when the other values tie.
ORDERINGS = {
    "saved-newest": [F("saved_at").desc(), F("pk").desc()],
    "saved-oldest": [F("saved_at").asc(), F("pk").asc()],
    "name": [Lower("cat__name"), F("pk").asc()],
    # An unknown arrival date goes last.
    "arrived": [F("cat__arrived").desc(nulls_last=True), F("pk").desc()],
}


@dataclass(frozen=True)
class SavedQuery:
    """What the user asked for. Every field is a valid slug or blank."""

    status: str = ""
    sort: str = DEFAULT_SORT

    @property
    def is_filtered(self):
        return bool(self.status)


def parse_saved_query(params):
    """A SavedQuery from the address's query parameters. Unknown values are dropped."""

    def choice(key, choices, default=""):
        value = params.get(key, "")
        return value if value in choices else default

    return SavedQuery(
        status=choice("status", STATUS_CHOICES),
        sort=choice("sort", SORT_CHOICES, DEFAULT_SORT),
    )


def filter_saved_cats(saved_cats, query):
    """The saved cats matching query's status, in query's sort order."""
    saved_cats = saved_cats.select_related("cat")
    if query.status:
        saved_cats = saved_cats.filter(cat__status=query.status)
    return saved_cats.order_by(*ORDERINGS[query.sort])


def saved_query_string(query, page=1):
    """The query string for a saved-cat list, in a fixed order with default values left out."""
    params = {}
    if query.status:
        params["status"] = query.status
    if query.sort != DEFAULT_SORT:
        params["sort"] = query.sort
    if page != 1:
        params["page"] = page
    return urlencode(params)
