"""The pure filter-and-sort function behind Search."""

import pytest

from cats.mapping import map_row
from cats.search import SearchQuery, parse_query, search_cats
from cats.tests.conftest import feed_row


def cats(*rows):
    return [map_row(row) for row in rows]


def ids(result):
    return [cat.animal_id for cat in result]


def test_a_mixed_color_cat_appears_under_each_of_its_color_families():
    listed = cats(
        feed_row("A1", color="BRN TABBY / WHITE"),
        feed_row("A2", color="BLACK"),
    )

    assert ids(search_cats(listed, SearchQuery(color="brown-tabby"))) == ["A1"]
    assert ids(search_cats(listed, SearchQuery(color="white"))) == ["A1"]


def test_age_sorts_put_unknown_ages_last_and_break_ties_by_animal_id():
    listed = cats(
        feed_row("A4", petage="2 YEARS"),
        feed_row("A1", petage="UNKNOWN"),
        feed_row("A5", petage="10 YEARS"),
        feed_row("A3", petage="2 YEARS"),
        feed_row("A2", petage="5 MONTHS"),
    )

    assert ids(search_cats(listed, SearchQuery(sort="youngest"))) == ["A2", "A3", "A4", "A5", "A1"]
    assert ids(search_cats(listed, SearchQuery(sort="oldest"))) == ["A5", "A3", "A4", "A2", "A1"]


@pytest.fixture
def shelter():
    """A small, varied list in the feed's order."""
    return cats(
        feed_row("A1", petage="4 MONTHS", sex="F", breed="DOMESTIC SH", color="BLACK"),
        feed_row("A2", petage="1 YEAR 6 MONTHS", sex="S", breed="DOMESTIC LH", color="CALICO"),
        feed_row("A3", petage="5 YEARS", sex="N", breed="DOMESTIC MH", color="ORANGE TAB"),
        feed_row("A4", petage="12 YEARS", sex="M", breed="DOMESTIC SH", color="SEAL PT"),
        feed_row("A5", petage="UNKNOWN", sex="U", breed="SIAMESE", color="FAWN"),
    )


@pytest.mark.parametrize(
    "age, expected",
    [("kitten", ["A1"]), ("young", ["A2"]), ("adult", ["A3"]), ("senior", ["A4"])],
)
def test_age_group_filter(shelter, age, expected):
    assert ids(search_cats(shelter, SearchQuery(age=age))) == expected


def test_female_matches_female_and_spayed(shelter):
    assert ids(search_cats(shelter, SearchQuery(sex="female"))) == ["A1", "A2"]


def test_male_matches_male_and_neutered(shelter):
    assert ids(search_cats(shelter, SearchQuery(sex="male"))) == ["A3", "A4"]


@pytest.mark.parametrize(
    "coat, expected", [("short", ["A1", "A4"]), ("medium", ["A3"]), ("long", ["A2"])]
)
def test_coat_filter(shelter, coat, expected):
    assert ids(search_cats(shelter, SearchQuery(coat=coat))) == expected


@pytest.mark.parametrize(
    "color, expected",
    [
        ("black", ["A1"]),
        ("calico-tortie", ["A2"]),
        ("orange", ["A3"]),
        ("brown-tabby", ["A3"]),
        ("point", ["A4"]),
        ("other", ["A5"]),
        ("gray-blue", []),
    ],
)
def test_color_family_filter(shelter, color, expected):
    assert ids(search_cats(shelter, SearchQuery(color=color))) == expected


@pytest.mark.parametrize("name", ["julius", "JULIUS", "*Jul", "  uliu  ", "*julius"])
def test_name_search_ignores_case_and_the_star(name):
    listed = cats(feed_row("A1", petname="*JULIUS"), feed_row("A2", petname="STAR"))

    assert ids(search_cats(listed, SearchQuery(name=name))) == ["A1"]


def test_a_star_alone_matches_every_name():
    listed = cats(feed_row("A1", petname="*JULIUS"), feed_row("A2", petname="STAR"))

    assert ids(search_cats(listed, SearchQuery(name="*"))) == ["A1", "A2"]


def test_filters_combine(shelter):
    assert ids(search_cats(shelter, SearchQuery(sex="male", coat="short"))) == ["A4"]
    assert ids(search_cats(shelter, SearchQuery(sex="male", coat="short", age="adult"))) == []


def test_arrival_sorts_break_ties_by_animal_id_and_put_unknown_dates_last():
    listed = cats(
        feed_row("A3", indate="2026-12-01T00:00:00.000"),
        feed_row("A9", indate=None),
        feed_row("A1", indate="2026-11-01T00:00:00.000"),
        feed_row("A2", indate="2026-12-01T00:00:00.000"),
    )

    assert ids(search_cats(listed, SearchQuery(sort="newest"))) == ["A2", "A3", "A1", "A9"]
    assert ids(search_cats(listed, SearchQuery(sort="longest"))) == ["A1", "A2", "A3", "A9"]


def test_the_default_sort_is_newest_arrivals():
    listed = cats(
        feed_row("A1", indate="2026-11-01T00:00:00.000"),
        feed_row("A2", indate="2026-12-01T00:00:00.000"),
    )

    assert ids(search_cats(listed, SearchQuery())) == ["A2", "A1"]


def test_parse_query_keeps_valid_values():
    params = {
        "age": "senior",
        "sex": "male",
        "coat": "long",
        "color": "gray-blue",
        "name": " Star ",
        "sort": "oldest",
    }

    assert parse_query(params) == SearchQuery(
        age="senior", sex="male", coat="long", color="gray-blue", name="Star", sort="oldest"
    )


def test_parse_query_drops_invalid_values():
    params = {"age": "Kitten", "sex": "N", "coat": "x", "color": "Orange", "sort": "name"}

    assert parse_query(params) == SearchQuery()
