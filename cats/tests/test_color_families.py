import pytest

from cats.mapping import color_families

# Every color value the county feed listed for cats on 2026-12-10, plus a few
# seen in the research notes (FLAME PT, CRM TABBY).
REAL_COLORS = [
    ("BLACK", ("Black",)),
    ("BLACK / ORANGE", ("Orange", "Black")),
    ("BLACK / WHITE", ("Black", "White")),
    ("BRN TABBY", ("Tabby",)),
    ("BRN TABBY / WHITE", ("Tabby", "White")),
    ("DIL TORTIE", ("Calico/Tortie",)),
    ("DIL TORTIE / WHITE", ("White", "Calico/Tortie")),
    ("GRAY", ("Gray/Blue",)),
    ("GRAY / BLACK", ("Black", "Gray/Blue")),
    ("GRAY TAB", ("Gray/Blue", "Tabby")),
    ("GRAY TAB / WHITE", ("Gray/Blue", "Tabby", "White")),
    ("GRAY / WHITE", ("Gray/Blue", "White")),
    ("ORANGE TAB", ("Orange", "Tabby")),
    ("ORANGE TAB / WHITE", ("Orange", "Tabby", "White")),
    ("SLVR TABBY", ("Gray/Blue", "Tabby")),
    ("TORTIE", ("Calico/Tortie",)),
    ("WHITE / BLACK", ("Black", "White")),
    ("WHITE / CALICO PT", ("White", "Calico/Tortie", "Point")),
    ("WHITE / GRAY TAB", ("Gray/Blue", "Tabby", "White")),
    ("FLAME PT", ("Point",)),
    ("CRM TABBY", ("Orange", "Tabby")),
]

# A solid brown cat isn't a tabby. None are listed today; it would be "Other".
NOT_TABBIES = ["BROWN", "BRN", "CHOCOLATE"]


@pytest.mark.parametrize(("color_text", "expected"), REAL_COLORS)
def test_real_feed_colors_map_to_their_families(color_text, expected):
    assert color_families(color_text) == expected


@pytest.mark.parametrize("color_text", ["", None, "BUFF"])
def test_colors_matching_no_family_are_other(color_text):
    assert color_families(color_text) == ("Other",)


@pytest.mark.parametrize("color_text", NOT_TABBIES)
def test_a_solid_brown_cat_is_not_a_tabby(color_text):
    assert "Tabby" not in color_families(color_text)
