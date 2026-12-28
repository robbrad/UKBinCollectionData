"""Working out dates from what a council sends."""

from datetime import date

import pytest

from custom_components.uk_bin_collection.coordinator import upcoming_dates


@pytest.fixture(autouse=True)
def today(clock):
    """28 December 2026, when councils' dates run into the next year."""


def dates(*collections):
    return upcoming_dates(
        {"bins": [{"type": "Blue", "collectionDate": day} for day in collections]}
    )


def test_dates_are_in_order_without_repeats_or_past_ones():
    found = dates("11/01/2027", "28/12/2026", "28/12/2026", "27/12/2026")
    assert found == {"Blue": [date(2026, 12, 28), date(2027, 1, 11)]}


def test_a_january_date_with_the_old_year_is_next_january():
    assert dates("04/01/2026") == {"Blue": [date(2027, 1, 4)]}


@pytest.mark.parametrize("bad", ["2026-12-30", "soon", 20261230])
def test_a_date_that_cannot_be_read_is_left_out(bad):
    assert dates(bad, "30/12/2026") == {"Blue": [date(2026, 12, 30)]}


def test_an_incomplete_collection_is_left_out():
    assert upcoming_dates({"bins": [{"type": "Blue"}, {}]}) == {}
    assert upcoming_dates({}) == {}
