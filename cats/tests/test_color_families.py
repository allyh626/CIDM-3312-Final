import pytest

from cats.mapping import color_families

# Every color value the county feed listed for cats on 2026-12-10, plus a few
# seen in the research notes (FLAME PT, CRM TABBY).
REAL_COLORS = [
    ("BLACK", ("Black",)),
    ("BLACK / ORANGE", ("Orange", "Black")),
    ("BLACK / WHITE", ("Black", "White")),
    ("BRN TABBY", ("Brown/Tabby",)),
    ("BRN TABBY / WHITE", ("Brown/Tabby", "White")),
    ("DIL TORTIE", ("Calico/Tortie",)),
    ("DIL TORTIE / WHITE", ("White", "Calico/Tortie")),
    ("GRAY", ("Gray/Blue",)),
    ("GRAY / BLACK", ("Black", "Gray/Blue")),
    ("GRAY TAB", ("Gray/Blue", "Brown/Tabby")),
    ("GRAY TAB / WHITE", ("Gray/Blue", "Brown/Tabby", "White")),
    ("GRAY / WHITE", ("Gray/Blue", "White")),
    ("ORANGE TAB", ("Orange", "Brown/Tabby")),
    ("ORANGE TAB / WHITE", ("Orange", "Brown/Tabby", "White")),
    ("SLVR TABBY", ("Gray/Blue", "Brown/Tabby")),
    ("TORTIE", ("Calico/Tortie",)),
    ("WHITE / BLACK", ("Black", "White")),
    ("WHITE / CALICO PT", ("White", "Calico/Tortie", "Point")),
    ("WHITE / GRAY TAB", ("Gray/Blue", "Brown/Tabby", "White")),
    ("FLAME PT", ("Point",)),
    ("CRM TABBY", ("Orange", "Brown/Tabby")),
]


@pytest.mark.parametrize(("color_text", "expected"), REAL_COLORS)
def test_real_feed_colors_map_to_their_families(color_text, expected):
    assert color_families(color_text) == expected


@pytest.mark.parametrize("color_text", ["", None, "BUFF"])
def test_colors_matching_no_family_are_other(color_text):
    assert color_families(color_text) == ("Other",)
