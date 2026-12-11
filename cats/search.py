"""Filter and sort the cached cat list for Search (and, later, the public cat API).

Pure functions: no requests, no database. The address carries short slugs
(?age=kitten&color=gray-blue&sort=oldest); a value that isn't one of these
slugs is ignored, never an error.
"""

from dataclasses import dataclass
from datetime import date

from .mapping import AGE_GROUPS

# Slug in the address -> label on the page.
AGE_CHOICES = dict(AGE_GROUPS)
SEX_CHOICES = {"female": "Female", "male": "Male"}
COAT_CHOICES = {"short": "Shorthair", "medium": "Medium hair", "long": "Longhair"}
COLOR_CHOICES = {
    "orange": "Orange",
    "black": "Black",
    "gray-blue": "Gray/Blue",
    "tabby": "Tabby",
    "white": "White",
    "calico-tortie": "Calico/Tortie",
    "point": "Point",
    "other": "Other",
}
SORT_CHOICES = {
    "newest": "Newest arrivals",
    "longest": "Longest at shelter",
    "youngest": "Youngest",
    "oldest": "Oldest",
}
DEFAULT_SORT = "newest"

# Spayed females count as Female and neutered males as Male.
SEX_CODES = {"female": {"F", "S"}, "male": {"M", "N"}}

# Youngest counts months up; Oldest counts them down.
AGE_SORT_DIRECTION = {"youngest": 1, "oldest": -1}
# Newest arrivals counts days down; Longest at shelter counts them up.
ARRIVAL_SORT_DIRECTION = {"newest": -1, "longest": 1}


@dataclass(frozen=True)
class SearchQuery:
    """What the visitor asked for. Every field is a valid slug or blank."""

    age: str = ""
    sex: str = ""
    coat: str = ""
    color: str = ""
    name: str = ""
    sort: str = DEFAULT_SORT

    @property
    def is_filtered(self):
        return any([self.age, self.sex, self.coat, self.color, self.name])


def parse_query(params):
    """A SearchQuery from the address's query parameters. Unknown values are dropped."""

    def choice(key, choices, default=""):
        value = params.get(key, "")
        return value if value in choices else default

    return SearchQuery(
        age=choice("age", AGE_CHOICES),
        sex=choice("sex", SEX_CHOICES),
        coat=choice("coat", COAT_CHOICES),
        color=choice("color", COLOR_CHOICES),
        name=params.get("name", "").strip()[:100],
        sort=choice("sort", SORT_CHOICES, DEFAULT_SORT),
    )


def find_cat(cats, animal_id):
    """The listed cat with this animal ID, ignoring case, or None."""
    wanted = animal_id.casefold()
    return next((cat for cat in cats if cat.animal_id.casefold() == wanted), None)


def clean_search_name(text):
    """What to look for in names: case and the shelter's '*' marker ignored."""
    return text.strip().lstrip("*").strip().casefold()


def search_cats(cats, query):
    """The cats matching every filter in query, in the query's sort order."""
    result = list(cats)
    if query.age:
        result = [cat for cat in result if cat.age_group == query.age]
    if query.sex:
        codes = SEX_CODES.get(query.sex, set())
        result = [cat for cat in result if cat.sex_code in codes]
    if query.coat:
        coat = COAT_CHOICES.get(query.coat)
        result = [cat for cat in result if cat.coat == coat]
    if query.color:
        family = COLOR_CHOICES.get(query.color)
        result = [cat for cat in result if family in cat.color_families]
    name = clean_search_name(query.name)
    if name:
        result = [cat for cat in result if name in cat.name.casefold()]
    result.sort(key=sort_key(query.sort))
    return result


def sort_key(sort):
    """The sort key for a sort slug. Every key ends with the animal ID so pages are stable."""
    if sort in AGE_SORT_DIRECTION:
        direction = AGE_SORT_DIRECTION[sort]
        # Unknown ages last whichever way; the animal ID always ascends, so ties stay put.
        return lambda cat: (
            cat.age_months is None,
            direction * (cat.age_months or 0),
            cat.animal_id,
        )
    direction = ARRIVAL_SORT_DIRECTION.get(sort, ARRIVAL_SORT_DIRECTION[DEFAULT_SORT])
    # Unknown arrival dates last whichever way.
    return lambda cat: (
        cat.arrived is None,
        direction * (cat.arrived or date.min).toordinal(),
        cat.animal_id,
    )
