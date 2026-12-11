"""Turning a feed row into display values."""

from datetime import date

import pytest

from cats.mapping import map_row
from cats.tests.conftest import feed_row


def test_a_full_row_maps_to_display_values():
    cat = map_row(feed_row("A544735", petname="*ROMAN", petage="1 YEAR 6 MONTHS", color="GRAY TAB"))

    assert cat.animal_id == "A544735"
    assert cat.name == "Roman"
    assert cat.age_text == "1 year 6 months"
    assert cat.age_months == 18
    assert cat.age_group == "young"
    assert cat.sex_label == "Male (neutered)"
    assert cat.breed == "Domestic Shorthair"
    assert cat.coat == "Shorthair"
    assert cat.color == "Gray Tabby"
    assert cat.color_families == ("Gray/Blue", "Tabby")
    assert cat.arrived == date(2026, 12, 10)


@pytest.mark.parametrize(
    ("petname", "expected"),
    [
        ("*JULIUS", "Julius"),
        ("STARLIGHT", "Starlight"),
        ("*MR. WHISKERS", "Mr. Whiskers"),
        ("", "Unnamed"),
        (None, "Unnamed"),
        ("*", "Unnamed"),
    ],
)
def test_names_drop_the_star_and_are_title_cased(petname, expected):
    assert map_row(feed_row(petname=petname)).name == expected


@pytest.mark.parametrize(
    ("petage", "months", "group"),
    [
        ("5 MONTHS", 5, "kitten"),
        ("11 MONTHS", 11, "kitten"),
        ("1 YEAR", 12, "young"),
        ("2 YEARS", 24, "young"),
        ("3 YEARS", 36, "adult"),
        ("9 YEARS", 108, "adult"),
        ("10 YEARS", 120, "senior"),
        ("13 YEARS", 156, "senior"),
        ("NO AGE", None, None),
        ("", None, None),
        (None, None, None),
    ],
)
def test_ages_are_parsed_into_months_and_groups(petage, months, group):
    cat = map_row(feed_row(petage=petage))
    assert cat.age_months == months
    assert cat.age_group == group


def test_unknown_ages_read_plainly():
    cat = map_row(feed_row(petage="NO AGE"))
    assert cat.age_text == "Age unknown"
    assert cat.age_group_label == "Unknown"


@pytest.mark.parametrize(
    ("code", "label"),
    [
        ("N", "Male (neutered)"),
        ("S", "Female (spayed)"),
        ("M", "Male"),
        ("F", "Female"),
        ("U", "Unknown"),
        ("", "Unknown"),
    ],
)
def test_sex_codes_become_labels(code, label):
    assert map_row(feed_row(sex=code)).sex_label == label


@pytest.mark.parametrize(
    ("breed", "coat"),
    [
        ("DOMESTIC SH", "Shorthair"),
        ("DOMESTIC MH", "Medium hair"),
        ("DOMESTIC LH", "Longhair"),
        ("SIAMESE", None),
    ],
)
def test_breed_codes_become_coats(breed, coat):
    assert map_row(feed_row(breed=breed)).coat == coat


def test_an_unknown_breed_is_still_shown():
    assert map_row(feed_row(breed="SIAMESE")).breed == "Siamese"


def test_the_stored_photo_link_is_rewritten_to_https_petharbor():
    cat = map_row(feed_row("A542376"))
    assert cat.photo_url == (
        "https://petharbor.com/get_image.asp?res=DETAIL&id=A542376&location=MONT"
    )


def test_a_photo_link_given_as_a_plain_string_is_also_rewritten():
    row = feed_row(url="http://www.petharbor.com/get_image.asp?id=A1")
    assert map_row(row).photo_url == "https://petharbor.com/get_image.asp?id=A1"


@pytest.mark.parametrize("url", [None, {}, {"url": ""}])
def test_a_missing_photo_is_none(url):
    assert map_row(feed_row(url=url)).photo_url is None


def test_the_listing_link_is_built_from_the_animal_id():
    assert map_row(feed_row("A542376")).listing_url == (
        "https://24petconnect.com/MontgomeryCountyAdoptablePets/Details/MONT/A542376"
    )


def test_the_stray_crossing_location_is_never_kept():
    cat = map_row(feed_row(crossing="10500 CONNECTICUT AVE, KENSINGTON MD 20895"))
    assert "CONNECTICUT" not in repr(cat).upper()


@pytest.mark.parametrize("row", [{}, {"animalid": ""}, "not a dict", None])
def test_rows_without_an_animal_id_are_skipped(row):
    assert map_row(row) is None


@pytest.mark.parametrize("animal_id", ["A123/4", "A1 2", "A1?x", "../A1", "A1#", "A" * 21])
def test_rows_whose_animal_id_cannot_go_in_a_link_are_skipped(animal_id):
    # The ID is part of the cat page's address; one bad row must not break Search.
    assert map_row(feed_row(animal_id)) is None


def test_a_bad_arrival_date_is_none():
    assert map_row(feed_row(indate="soon")).arrived is None


def test_values_of_the_wrong_type_never_break_mapping():
    row = {
        "animalid": 12345,
        "petname": ["X"],
        "petage": {},
        "sex": 1,
        "breed": None,
        "color": 7,
        "indate": {"date": "soon"},
        "url": 5,
    }

    cat = map_row(row)

    assert cat.animal_id == "12345"
    assert cat.name == "Unnamed"
    assert cat.age_group is None
    assert cat.sex_label == "Unknown"
    assert cat.photo_url is None
    assert cat.arrived is None
