"""Helpers for cats tests. The cache and feed fixtures are in the root conftest.py."""


def feed_row(animal_id="A542376", **overrides):
    """A cat row shaped like the real feed's."""
    row = {
        "animalid": animal_id,
        "petname": "*JULIUS",
        "petage": "5 YEARS",
        "sex": "N",
        "breed": "DOMESTIC SH",
        "color": "ORANGE TAB",
        "indate": "2026-12-10T00:00:00.000",
        "url": {
            "url": f"http://www.petharbor.com/get_image.asp?res=DETAIL&id={animal_id}&location=MONT"
        },
    }
    row.update(overrides)
    return row
