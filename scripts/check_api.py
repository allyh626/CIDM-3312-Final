"""Check that the Montgomery County, MD "Adoptable Pets" API can be reached.

Asks for an age group, sex and coat, searches the county's adoptable cats,
and prints the matches. Exits 0 when the API answered (even with no matches)
and 1 when it could not be reached or returned an error.

Run it with:  uv run scripts/check_api.py

An app token is optional. Set SOCRATA_APP_TOKEN in the environment or in a
.env file at the repo root to send one.

The functions above main() never ask questions or print, so they can move
into the Django app unchanged.
"""

import os
import re
import sys

import requests
from dotenv import load_dotenv

API_URL = "https://data.montgomerycountymd.gov/resource/e54u-qx42.json"
TIMEOUT_SECONDS = 10
MAX_SHOWN = 10

SHELTER = (
    "Montgomery County Animal Services and Adoption Center\n"
    "7315 Muncaster Mill Road, Derwood, MD 20855 | 240-773-5900\n"
    "https://www.montgomerycountymd.gov/animal-services-adoption-center/adopt-pet/how-adopt"
)

# User answer -> the API's codes. "N" = neutered male, "S" = spayed female.
SEX_CODES = {"female": ["F", "S"], "male": ["M", "N"]}
COAT_CODES = {"shorthair": "DOMESTIC SH", "medium": "DOMESTIC MH", "longhair": "DOMESTIC LH"}
AGE_GROUPS = ["kitten", "young", "adult", "senior"]
BREED_LABELS = {
    "DOMESTIC SH": "Domestic Shorthair",
    "DOMESTIC MH": "Domestic Medium Hair",
    "DOMESTIC LH": "Domestic Longhair",
}
SEX_LABELS = {
    "M": "Male",
    "N": "Male (neutered)",
    "F": "Female",
    "S": "Female (spayed)",
    "U": "Unknown",
}


class ApiError(Exception):
    """The API could not be reached or answered with an error.

    The message is plain language, ready to show to a user.
    """


def age_in_months(age_text):
    """Turn the API's age text, e.g. '1 YEAR 6 MONTHS', into months, or None."""
    years = re.search(r"(\d+)\s*YEAR", age_text or "")
    months = re.search(r"(\d+)\s*MONTH", age_text or "")
    if not years and not months:
        return None
    return (int(years.group(1)) * 12 if years else 0) + (int(months.group(1)) if months else 0)


def age_group(age_text):
    """Kitten (< 1 yr), young (1-2), adult (3-9), senior (10+), or None if unknown."""
    months = age_in_months(age_text)
    if months is None:
        return None
    if months < 12:
        return "kitten"
    if months < 36:
        return "young"
    if months < 120:
        return "adult"
    return "senior"


def fix_photo_url(row):
    """Return a working photo link. The stored http://www.petharbor.com links return 404."""
    url = (row.get("url") or {}).get("url")
    if not url:
        return None
    return url.replace("http://www.petharbor.com", "https://petharbor.com")


def listing_url(animal_id):
    """The cat's page on the shelter's listing site (built by hand; not in the data)."""
    return f"https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/{animal_id}"


def clean_name(name):
    """'*JULIUS' -> 'Julius'. A leading * means the shelter gave the name."""
    return (name or "Unnamed").lstrip("*").strip().title()


def describe_error(response):
    """A plain-language message for an unsuccessful HTTP response."""
    status = response.status_code
    try:
        api_message = response.json().get("message", "")
    except ValueError:
        api_message = ""
    if status == 403:
        return (
            "Your app token was rejected. Check SOCRATA_APP_TOKEN, or remove it to run without one."
        )
    if status == 429:
        return "The listing service is busy right now. Wait a minute and try again."
    if status == 400:
        detail = f" The API said: {api_message}" if api_message else ""
        return (
            "The script sent a request the API didn't understand (this is a bug in the script)."
            + detail
        )
    if status == 404:
        return "The adoptable pets list wasn't found. The county may have moved or renamed it."
    return f"The listing service isn't available right now (HTTP {status}). Try again later."


def build_query(sex=None, coat=None):
    """SoQL parameters for cats, filtered by sex and coat, newest arrivals first."""
    conditions = ["animaltype = 'CAT'"]
    if sex:
        codes = ", ".join(f"'{code}'" for code in SEX_CODES[sex])
        conditions.append(f"sex in({codes})")
    if coat:
        conditions.append(f"breed = '{COAT_CODES[coat]}'")
    return {
        "$select": "animalid, petname, petage, sex, breed, color, indate, url",
        "$where": " AND ".join(conditions),
        "$order": "indate DESC, animalid",
        "$limit": 1000,
    }


def fetch_cats(sex=None, coat=None, token=None):
    """Return the list of cat rows from the API, or raise ApiError with a plain message."""
    headers = {"User-Agent": "cidm-3312-cat-finder-check"}
    if token:
        headers["X-App-Token"] = token
    try:
        response = requests.get(
            API_URL, params=build_query(sex, coat), headers=headers, timeout=TIMEOUT_SECONDS
        )
    except requests.Timeout:
        raise ApiError(
            "The shelter's listing service took too long to answer. Try again in a minute."
        ) from None
    except requests.ConnectionError:
        raise ApiError(
            "Couldn't reach the shelter's listing service. Check your internet connection and try again."
        ) from None
    if not response.ok:
        raise ApiError(describe_error(response))
    try:
        rows = response.json()
    except ValueError:
        raise ApiError(
            "The listing service sent back something unexpected. Try again later."
        ) from None
    if not isinstance(rows, list):
        raise ApiError("The listing service sent back something unexpected. Try again later.")
    return rows


def filter_by_age(rows, group=None):
    """Keep only cats in the age group. The API stores age as text, so this runs in Python."""
    if not group:
        return rows
    return [row for row in rows if age_group(row.get("petage")) == group]


# ---------------------------------------------------------------- console ---


def ask(question, choices):
    """Ask until the answer is one of the choices; Enter means 'any' (None)."""
    while True:
        answer = (
            input(f"{question} ({', '.join(choices)}, or press Enter for any): ").strip().lower()
        )
        if not answer:
            return None
        if answer in choices:
            return answer
        print(f"  Please enter {', '.join(choices[:-1])} or {choices[-1]}, or press Enter for any.")


def format_cat(row):
    """One block of text describing a cat."""
    animal_id = row.get("animalid", "?")
    age_text = (row.get("petage") or "unknown").title()
    group = age_group(row.get("petage"))
    lines = [
        f"{clean_name(row.get('petname'))}  ({animal_id})",
        f"    Age:      {age_text}" + (f" ({group})" if group else ""),
        f"    Sex:      {SEX_LABELS.get(row.get('sex'), 'Unknown')}",
        f"    Breed:    {BREED_LABELS.get(row.get('breed'), (row.get('breed') or 'unknown').title())}",
        f"    Color:    {(row.get('color') or 'unknown').title()}",
        f"    Arrived:  {(row.get('indate') or '')[:10] or 'unknown'}",
        f"    Photo:    {fix_photo_url(row) or 'no photo'}",
        f"    Listing:  {listing_url(animal_id)}",
    ]
    return "\n".join(lines)


def main():
    load_dotenv()
    token = os.environ.get("SOCRATA_APP_TOKEN", "").strip() or None

    print("Montgomery County, MD adoptable cats: API check\n")
    try:
        group = ask("Age group", AGE_GROUPS)
        sex = ask("Sex", list(SEX_CODES))
        coat = ask("Coat", list(COAT_CODES))
    except KeyboardInterrupt, EOFError:
        print("\nCancelled.")
        return 1

    print("\nUsing your app token." if token else "\nRunning without an app token (that's fine).")
    print("Searching...\n")

    try:
        rows = fetch_cats(sex, coat, token)
    except ApiError as error:
        print(f"Sorry, the search didn't work. {error}")
        return 1

    cats = filter_by_age(rows, group)
    if not cats:
        if not rows and not sex and not coat:
            print(
                "The API is working, but the shelter has no cats listed right now. Check back later."
            )
        else:
            print("The API is working, but no cats match those choices. Try 'any' for one of them.")
        return 0

    print(
        ("1 cat matches." if len(cats) == 1 else f"{len(cats)} cats match.")
        + " Newest arrivals first.\n"
    )
    for row in cats[:MAX_SHOWN]:
        print(format_cat(row) + "\n")
    if len(cats) > MAX_SHOWN:
        print(f"...and {len(cats) - MAX_SHOWN} more.\n")
    print("All cats are at:\n" + SHELTER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
