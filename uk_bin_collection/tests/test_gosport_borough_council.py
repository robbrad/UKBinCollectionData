"""Unit tests for Gosport's address matching and results parser."""

import pytest

from uk_bin_collection.uk_bin_collection.councils.GosportBoroughCouncil import (
    parse_collections,
    select_address,
)

OPTIONS = [
    ("", "Select an address from the dropdown"),
    ("1", " 1 EXAMPLE ROAD, GOSPORT, HAMPSHIRE, PO12 0AA, 1"),
    ("10", " 10 EXAMPLE ROAD, GOSPORT, HAMPSHIRE, PO12 0AA, 10"),
    ("11", " 11 EXAMPLE ROAD, GOSPORT, HAMPSHIRE, PO12 0AA, 11"),
]

RESULTS = """Upcoming collections for the searched postcode: PO12 0AA
Domestic Recycling
The Recycling Waste Collection Service is scheduled to be collected on 16/12/2026
The Domestic Waste Collection Service is scheduled to be collected on 23/12/2026
"""


def test_whole_word_start_match_does_not_confuse_1_and_10():
    assert select_address(OPTIONS, "1") == "1"
    assert select_address(OPTIONS, "10") == "10"


@pytest.mark.parametrize("number", ["2", "0", "EXAMPLE"])
def test_no_match_raises_and_lists_candidates(number):
    with pytest.raises(ValueError, match="10 EXAMPLE ROAD"):
        select_address(OPTIONS, number)


def test_ambiguous_match_raises():
    options = OPTIONS + [("1a", " 1 EXAMPLE ROAD FLAT A, GOSPORT, 1a")]
    with pytest.raises(ValueError):
        select_address(options, "1")


def test_parses_collection_lines():
    assert parse_collections(RESULTS)["bins"] == [
        {"type": "RECYCLING", "collectionDate": "16/12/2026"},
        {"type": "DOMESTIC", "collectionDate": "23/12/2026"},
    ]


def test_page_without_dates_raises():
    with pytest.raises(ValueError):
        parse_collections("New search")
