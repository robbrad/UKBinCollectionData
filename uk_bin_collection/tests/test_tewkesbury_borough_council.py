"""Unit tests for Tewkesbury's bin colours.

Tewkesbury's API has been seen in two shapes: a legacy
{"status": "OK", "body": [...]} list, and the current per-type object
keyed by "refuse"/"recycling"/"garden"/"food". Both must be translated to
the council's actual bin/caddy colours:
refuse -> Green Bin, recycling -> Blue Bin, garden -> Brown Bin,
food -> Green Caddy.
"""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils.TewkesburyBoroughCouncil import (
    CouncilClass,
)

UPRN = "10067626314"

CURRENT_FORMAT = {
    "food": {"nextCollectionDate": "2027-01-07T02:00:00.000Z"},
    "garden": {"nextCollectionDate": "2027-01-14T02:00:00.000Z"},
    "recycling": {"nextCollectionDate": "2027-01-07T02:00:00.000Z"},
    "refuse": {"nextCollectionDate": "2027-01-14T02:00:00.000Z"},
}

LEGACY_FORMAT = {
    "status": "OK",
    "body": [
        {"collectionType": "Refuse", "NextCollection": "2027-01-14"},
        {"collectionType": "Recycling", "NextCollection": "2027-01-07"},
        {"collectionType": "Garden", "NextCollection": "2027-01-14"},
        {"collectionType": "Food", "NextCollection": "2027-01-07"},
    ],
}


def _collect(json_data):
    with patch("requests.get", return_value=MagicMock(json=lambda: json_data)):
        bins = CouncilClass().parse_data("", uprn=UPRN)["bins"]
    return sorted((b["type"], b["collectionDate"]) for b in bins)


EXPECTED = sorted(
    [
        ("Blue Bin", "07/01/2027"),
        ("Green Caddy", "07/01/2027"),
        ("Green Bin", "14/01/2027"),
        ("Brown Bin", "14/01/2027"),
    ]
)


def test_current_format_is_translated_to_bin_colours():
    assert _collect(CURRENT_FORMAT) == EXPECTED


def test_legacy_format_is_also_translated_to_bin_colours():
    assert _collect(LEGACY_FORMAT) == EXPECTED


def test_an_unrecognised_legacy_type_raises_instead_of_guessing():
    json_data = {
        "status": "OK",
        "body": [{"collectionType": "Bulky Waste", "NextCollection": "2027-01-14"}],
    }
    with pytest.raises(ValueError, match="unrecognised bin type"):
        _collect(json_data)
