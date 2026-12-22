"""Offline tests for Stirling's ReCollect lookup (invented addresses)."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import StirlingCouncil as stirling

MODULE = "uk_bin_collection.uk_bin_collection.councils.StirlingCouncil"


def parcel(name, place_id):
    return {
        "type": "parcel",
        "name": name,
        "place_id": place_id,
        "service_id": 50013,
    }


SUGGESTIONS = [
    {"type": "place_qualifier", "name": "ZZ1 1AA", "service_id": 50013},
    parcel("1 Test Street, Stirling, ZZ1 1AA", "PLACE-A"),
    parcel("1 Test Street, Stirling, ZZ2 2BB", "PLACE-B"),
    parcel("10 Test Street, Stirling, ZZ1 1AA", "PLACE-C"),
    parcel("1a Test Street, Stirling, ZZ1 1AA", "PLACE-D"),
    parcel("7 Test Street, Stirling, ZZ1 1AA", "PLACE-E"),
    parcel("7 Sample Road, Stirling, ZZ1 1AA", "PLACE-F"),
    parcel("Flat 1 12 Test Street, Stirling, ZZ1 1AA", "PLACE-G"),
    parcel("Rose Cottage Test Street, Stirling, ZZ1 1AA", "PLACE-H"),
    parcel("Rose Cottage Sample Road, Stirling, ZZ1 1AA", "PLACE-I"),
]

EVENTS = {
    "events": [
        {
            "day": "2027-01-06",
            "flags": [{"event_type": "pickup", "subject": "Glass"}],
        },
        {
            "day": "2027-01-01",
            "flags": [{"event_type": "holiday", "subject": "New Year's Day"}],
        },
        {
            "day": "2026-12-30",
            "flags": [{"event_type": "pickup", "subject": "Non-recyclable Waste"}],
        },
    ]
}


def run(**kwargs):
    """Run parse_data against canned responses, returning the data and URLs called."""
    urls = []

    def fake_get(url, **_):
        urls.append(url)
        response = MagicMock(status_code=200)
        if url.endswith("/address-suggest"):
            response.json.return_value = SUGGESTIONS
        elif url.endswith("/events"):
            response.json.return_value = EVENTS
        else:
            # postcodes.io / Nominatim, only used to add fallback queries
            response.status_code = 404
        return response

    with patch(f"{MODULE}.requests.get", side_effect=fake_get):
        return stirling.CouncilClass().parse_data("", **kwargs), urls


def test_events_are_requested_for_the_property_not_the_whole_area():
    _, urls = run(paon="1 Test Street", postcode="ZZ1 1AA")
    assert urls[-1].endswith("/api/places/PLACE-A/services/50013/events")


@pytest.mark.parametrize("postcode", ["ZZ2 2BB", "zz22bb"])
def test_same_street_in_another_postcode_is_skipped(postcode):
    _, urls = run(paon="1 Test Street", postcode=postcode)
    assert "/places/PLACE-B/" in urls[-1]


def test_no_address_in_the_postcode_is_an_error():
    with pytest.raises(ValueError, match="No specific address found"):
        run(paon="1 Test Street", postcode="ZZ3 3CC")


@pytest.mark.parametrize(
    "paon, place_id",
    [
        ("1", "PLACE-A"),
        ("1, TEST STREET, SOMEWHERE, STIRLING, ZZ1 1AA", "PLACE-A"),
        ("10 Test Street", "PLACE-C"),
        ("1A Test Street", "PLACE-D"),
        ("7, Sample Road", "PLACE-F"),
        ("7 Sample Road, Somewhere, ZZ1 1AA", "PLACE-F"),
        ("Flat 1, 12 Test Street", "PLACE-G"),
        ("Rose Cottage, Sample Road", "PLACE-I"),
        ("Rose Cottage Test Street, Somewhere", "PLACE-H"),
    ],
)
def test_address_picks_exactly_that_property(paon, place_id):
    _, urls = run(paon=paon, postcode="ZZ1 1AA")
    assert f"/places/{place_id}/" in urls[-1]


@pytest.mark.parametrize(
    "paon",
    [
        "2 Test Street",
        "1 Other Street",
        "1, Other Street",
        "Flat 1, 99 Test Street",
        "Rose Cottage, Other Street",
    ],
)
def test_an_unknown_address_never_falls_back_to_a_neighbour(paon):
    with pytest.raises(ValueError, match="No address starting with"):
        run(paon=paon, postcode="ZZ1 1AA")


def test_an_ambiguous_house_number_is_an_error():
    with pytest.raises(ValueError, match="matches 2 addresses.*7 Sample Road"):
        run(paon="7", postcode="ZZ1 1AA")


@pytest.mark.parametrize("paon", [None, ""])
def test_a_missing_house_number_is_an_error(paon):
    with pytest.raises(ValueError, match="Invalid house number"):
        run(paon=paon, postcode="ZZ1 1AA")


def test_only_pickups_are_returned_in_date_order():
    data, _ = run(paon="1 Test Street", postcode="ZZ1 1AA")
    assert data["bins"] == [
        {"type": "Non-recyclable Waste", "collectionDate": "30/12/2026"},
        {"type": "Glass", "collectionDate": "06/01/2027"},
    ]
