"""Offline tests for the Hyndburn iTouchVision scraper (#2312)."""

from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection import itouchvision
from uk_bin_collection.uk_bin_collection.councils import HyndburnBoroughCouncil
from uk_bin_collection.uk_bin_collection.itouchvision import (
    APP_API_URL,
    ITouchVisionClient,
)

CLIENT = {"P_IS_VALID": 1, "P_CLIENT_ID": 7, "P_COUNCIL_ID": 9}
ADDRESSES = {
    "ADDRESS": [
        {"FULL_ADDRESS": "1 Example Road, Town, AB1 2CD", "UPRN": "1001"},
        {"FULL_ADDRESS": "10 Example Road, Town, AB1 2CD", "UPRN": "1010"},
        {"FULL_ADDRESS": "21 Example Road, Town, AB1 2CD", "UPRN": "1021"},
    ]
}
COLLECTIONS = {
    "collectionDay": [
        {
            "binType": "REFUSE",
            "collectionDay": "14-12-2026",
            "followingDay": "28-12-2026",
        }
    ]
}


def run(**kwargs):
    calls = []

    def fake_call(self, path, payload):
        calls.append((path, payload))
        return {
            "gdsv5/util/igetclientdetails": CLIENT,
            "kmbd/address": ADDRESSES,
            "kmbd/collectionDay": COLLECTIONS,
        }[path]

    with patch.object(ITouchVisionClient, "_call", fake_call), patch.object(
        itouchvision, "check_postcode"
    ):
        result = HyndburnBoroughCouncil.CouncilClass().parse_data("", **kwargs)
    return result, calls


def uprn_requested(calls):
    return next(p["P_UPRN"] for path, p in calls if path == "kmbd/collectionDay")


def test_a_house_number_picks_only_that_property():
    result, calls = run(postcode="AB1 2CD", paon="1")

    assert uprn_requested(calls) == "1001"
    assert result["bins"][0] == {"type": "REFUSE", "collectionDate": "14/12/2026"}


def test_a_number_that_only_appears_later_in_an_address_matches_nothing():
    with pytest.raises(ValueError, match="No address starting with '2'"):
        run(postcode="AB1 2CD", paon="2")


def test_several_addresses_and_no_house_number_lists_them():
    with pytest.raises(ValueError, match="house number is needed") as error:
        run(postcode="AB1 2CD")

    assert "10 Example Road" in str(error.value)


def test_a_given_uprn_skips_the_address_lookup():
    _, calls = run(uprn="5555")

    assert [path for path, _ in calls] == [
        "gdsv5/util/igetclientdetails",
        "kmbd/collectionDay",
    ]


def test_hyndburn_uses_the_itouchvision_app_api():
    assert HyndburnBoroughCouncil.APP_API_URL == APP_API_URL
    assert HyndburnBoroughCouncil.HYNDBURN_UUID
