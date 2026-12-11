import pytest
import responses as responses_lib
from django.core.cache import cache


@pytest.fixture(autouse=True)
def clear_cache():
    """Each test starts with no cached cat list."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def feed():
    """Fakes the county feed. Any request that wasn't registered fails the test."""
    with responses_lib.RequestsMock(assert_all_requests_are_fired=False) as mock:
        yield mock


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
