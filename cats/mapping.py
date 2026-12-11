"""Turn a row from the county feed into the values the pages show.

Pure functions: no requests, no database. Feed values are uppercase codes,
e.g. petname '*JULIUS', petage '1 YEAR 6 MONTHS', sex 'N', breed 'DOMESTIC SH'.
"""

import re
from dataclasses import dataclass
from datetime import date

# Real IDs look like A542376; the cap keeps them within the Cat.animal_id column.
SAFE_ANIMAL_ID = re.compile(r"[A-Za-z0-9_-]{1,20}")

LISTING_URL = "https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/{animal_id}"

AGE_GROUPS = {
    "kitten": "Kitten (under 1)",
    "young": "Young (1–2)",
    "adult": "Adult (3–9)",
    "senior": "Senior (10+)",
}

# N = neutered male, S = spayed female.
SEX_LABELS = {
    "M": "Male",
    "N": "Male (neutered)",
    "F": "Female",
    "S": "Female (spayed)",
    "U": "Unknown",
}

COATS = {"DOMESTIC SH": "Shorthair", "DOMESTIC MH": "Medium hair", "DOMESTIC LH": "Longhair"}
BREED_LABELS = {
    "DOMESTIC SH": "Domestic Shorthair",
    "DOMESTIC MH": "Domestic Medium Hair",
    "DOMESTIC LH": "Domestic Longhair",
}

# The shelter's abbreviations, spelled out for display.
COLOR_WORDS = {
    "BRN": "Brown",
    "TAB": "Tabby",
    "SLVR": "Silver",
    "DIL": "Dilute",
    "PT": "Point",
    "CRM": "Cream",
    "BLK": "Black",
    "WHT": "White",
    "GRY": "Gray",
    "ORG": "Orange",
    "BLU": "Blue",
}


@dataclass(frozen=True)
class ListedCat:
    """One cat as the feed lists it right now, ready to display."""

    animal_id: str
    name: str
    age_text: str
    age_months: int | None
    age_group: str | None
    sex_code: str
    sex_label: str
    breed: str
    coat: str | None
    color: str
    color_families: tuple[str, ...]
    photo_url: str | None
    listing_url: str
    arrived: date | None

    @property
    def age_group_label(self):
        return AGE_GROUPS.get(self.age_group, "Unknown")


def clean_name(name):
    """'*JULIUS' -> 'Julius'. A leading * means the shelter named the cat."""
    cleaned = (name or "").strip().lstrip("*").strip()
    return cleaned.title() if cleaned else "Unnamed"


def age_in_months(age_text):
    """'1 YEAR 6 MONTHS' -> 18. None when the text has no years or months."""
    text = (age_text or "").upper()
    years = re.search(r"(\d+)\s*YEAR", text)
    months = re.search(r"(\d+)\s*MONTH", text)
    if not years and not months:
        return None
    return (int(years.group(1)) * 12 if years else 0) + (int(months.group(1)) if months else 0)


def age_group(months):
    """Kitten (< 1 yr), young (1-2), adult (3-9), senior (10+), or None if unknown."""
    if months is None:
        return None
    if months < 12:
        return "kitten"
    if months < 36:
        return "young"
    if months < 120:
        return "adult"
    return "senior"


def readable_age(age_text, months):
    """'1 YEAR 6 MONTHS' -> '1 year 6 months'. Unparseable ages read 'Age unknown'."""
    if months is None:
        return "Age unknown"
    return " ".join((age_text or "").split()).lower()


def readable_color(color_text):
    """'BRN TABBY / WHITE' -> 'Brown Tabby / White'."""
    words = (color_text or "").split()
    if not words:
        return "Unknown"
    return " ".join(COLOR_WORDS.get(word.upper(), word.title()) for word in words)


def photo_url(row):
    """A working photo link. The stored http://www.petharbor.com links return 404."""
    value = row.get("url")
    url = value.get("url") if isinstance(value, dict) else value
    if not url or not isinstance(url, str):
        return None
    return re.sub(r"^https?://(www\.)?petharbor\.com", "https://petharbor.com", url.strip())


def arrival_date(indate):
    """'2026-12-10T00:00:00.000' -> date(2026, 12, 10), or None."""
    try:
        return date.fromisoformat((indate or "")[:10])
    except ValueError:
        return None


def map_row(row):
    """A ListedCat for one feed row, or None when the row has no usable animal ID.

    The feed's 'crossing' column (where a stray was found) is never read.
    """
    if not isinstance(row, dict):
        return None

    def text(key):
        # The feed should send strings; a stray number or object must not break Search.
        value = row.get(key)
        if isinstance(value, str):
            return value.strip()
        if isinstance(value, int | float) and not isinstance(value, bool):
            return str(value)
        return ""

    animal_id = text("animalid")
    # The ID goes in the cat page's address, so it must be safe there (real ones are like A542376).
    if not SAFE_ANIMAL_ID.fullmatch(animal_id):
        return None
    breed_code = text("breed").upper()
    sex_code = text("sex").upper()
    months = age_in_months(text("petage"))
    return ListedCat(
        animal_id=animal_id,
        name=clean_name(text("petname")),
        age_text=readable_age(text("petage"), months),
        age_months=months,
        age_group=age_group(months),
        sex_code=sex_code,
        sex_label=SEX_LABELS.get(sex_code, "Unknown"),
        breed=BREED_LABELS.get(breed_code, breed_code.title() or "Unknown"),
        coat=COATS.get(breed_code),
        color=readable_color(text("color")),
        color_families=color_families(text("color")),
        photo_url=photo_url(row),
        listing_url=LISTING_URL.format(animal_id=animal_id),
        arrived=arrival_date(text("indate")),
    )


COLOR_FAMILIES = [
    "Orange",
    "Black",
    "Gray/Blue",
    "Tabby",
    "White",
    "Calico/Tortie",
    "Point",
    "Other",
]


# The shelter's color words (and its abbreviations) for each family.
# A tabby of any color (brown, gray, orange...) also counts as Tabby; cream is a pale orange.
# A solid brown cat is not a tabby, so "brown" alone matches no family.
COLOR_KEYWORDS = {
    "Orange": {"ORANGE", "ORG", "CREAM", "CRM"},
    "Black": {"BLACK", "BLK"},
    "Gray/Blue": {"GRAY", "GREY", "GRY", "BLUE", "BLU", "SILVER", "SLVR"},
    "Tabby": {"TABBY", "TAB"},
    "White": {"WHITE", "WHT"},
    "Calico/Tortie": {"CALICO", "TORTIE", "TORBI", "TORTOISESHELL"},
    "Point": {"POINT", "PT"},
}


def color_families(color_text):
    """The color families a cat belongs to, e.g. 'BRN TABBY / WHITE' -> ('Tabby', 'White').

    Families come back in the order of COLOR_FAMILIES. A color with no known
    word is ("Other",).
    """
    words = set(re.findall(r"[A-Z]+", (color_text or "").upper()))
    families = tuple(family for family, keys in COLOR_KEYWORDS.items() if words & keys)
    return families or ("Other",)
