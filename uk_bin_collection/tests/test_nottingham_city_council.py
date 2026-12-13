"""Unit tests for Nottingham's ReCollect address matching and event parsing.

The old geoserver bincollections2 UPRN API now returns 404; the council uses a
ReCollect widget (area NottinghamCityCoun).
"""

from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection.councils.NottinghamCityCouncil import (
    CouncilClass,
    parse_events,
    select_place_id,
)


def _parcel(name: str, place_id: str) -> dict:
    return {"type": "parcel", "name": name, "place_id": place_id}


PARCELS = [
    _parcel("1 Example Street, Nottingham, NG1 1AA", "a"),
    _parcel("10 Example Street, Nottingham, NG1 1AA", "b"),
    _parcel("10 Example Gardens, Nottingham, NG1 1AB", "c"),
]


def test_whole_word_start_anchored_match():
    assert select_place_id(PARCELS, "1 Example Street", "NG1 1AA") == "a"
    assert select_place_id(PARCELS, "10 Example Street", "ng11aa") == "b"


def test_number_alone_prefix_does_not_match_longer_number():
    parcels = [_parcel("10 Example Street, Nottingham, NG1 1AA", "b")]
    with pytest.raises(ValueError, match="Candidates"):
        select_place_id(parcels, "1", "NG1 1AA")


def test_wrong_postcode_raises_with_candidates():
    with pytest.raises(ValueError, match="Candidates"):
        select_place_id(PARCELS, "10 Example Street", "NG1 1AB")


def test_ambiguous_raises():
    with pytest.raises(ValueError, match="ambiguous"):
        select_place_id(
            PARCELS + [_parcel("10 Example Street, Nottingham, NG1 1AA", "z")],
            "10 Example Street",
            "NG1 1AA",
        )


def test_parse_events_pickups_only_deduped_sorted():
    payload = {
        "events": [
            {
                "day": "2026-12-21",
                "flags": [{"event_type": "pickup", "subject": "Recycling"}],
            },
            {
                "day": "2026-12-14",
                "flags": [
                    {"event_type": "pickup", "subject": "General Waste"},
                    {"event_type": "reminder", "subject": "Ignore"},
                ],
            },
            {
                "day": "2026-12-14",
                "flags": [{"event_type": "pickup", "subject": "General Waste"}],
            },
        ]
    }
    assert parse_events(payload) == {
        "bins": [
            {"type": "General Waste", "collectionDate": "14/12/2026"},
            {"type": "Recycling", "collectionDate": "21/12/2026"},
        ]
    }


def test_parse_events_empty_raises():
    with pytest.raises(ValueError):
        parse_events({"events": []})


def test_a_bare_number_is_rejected_before_any_lookup_with_a_hint_to_add_the_street():
    # Nottingham's address search is free text and ignores the postcode, so a number on its
    # own would list parcels from all over the city (#2362). Ask for the street instead.
    with patch(
        "uk_bin_collection.uk_bin_collection.councils.NottinghamCityCouncil._get_json"
    ) as lookup, patch(
        "uk_bin_collection.uk_bin_collection.councils.NottinghamCityCouncil.check_postcode"
    ):
        for bare in ("123", " 12 ", "12A"):
            with pytest.raises(ValueError, match="street name"):
                CouncilClass().parse_data("", house_number=bare, postcode="NG1 1AA")

    lookup.assert_not_called()
