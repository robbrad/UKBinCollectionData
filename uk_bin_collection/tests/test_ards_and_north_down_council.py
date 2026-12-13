"""Offline tests for Ards and North Down's postcode + house number lookup (invented addresses)."""

from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import ArdsAndNorthDownCouncil as ards

MODULE = "uk_bin_collection.uk_bin_collection.councils.ArdsAndNorthDownCouncil"

ADDRESSES = [
    {"uprn": "101", "addressText": "1 TEST STREET, TOWN, BT00 0AA"},
    {"uprn": "110", "addressText": "10 TEST STREET, TOWN, BT00 0AA"},
    {"uprn": "111", "addressText": "11 TEST STREET, TOWN, BT00 0AA"},
    {"uprn": "102", "addressText": "1A TEST STREET, TOWN, BT00 0AA"},
    {"uprn": "205", "addressText": "FLAT 2, 5 MILL COURT, TOWN, BT00 0AA"},
    {"uprn": "301", "addressText": "3 SAMPLE ROAD, TOWN, BT00 0AA"},
    {"uprn": "302", "addressText": "3 SAMPLE ROAD, TOWN, BT00 0AA"},
]
SOAP_REPLY = (
    "<getRoundCalendarForUPRNResult>&lt;b&gt;Blue bin&lt;/b&gt; Today"
    "</getRoundCalendarForUPRNResult>"
)


def json_response(addresses=ADDRESSES) -> MagicMock:
    mock = MagicMock()
    mock.json.return_value = {"addresses": addresses}
    return mock


def find(paon: str) -> str:
    with patch(f"{MODULE}.requests.get", return_value=json_response()):
        return ards.CouncilClass().find_uprn("BT00 0AA", paon)


def test_house_number_picks_exactly_that_address():
    assert find("1") == "101"
    assert find("10") == "110"
    assert find("1A") == "102"


def test_number_found_only_later_in_the_label_is_not_a_match():
    with pytest.raises(ValueError, match="No address starting with '5'"):
        find("5")


def test_two_identical_addresses_are_ambiguous_and_listed():
    with pytest.raises(ValueError, match="matches 2 addresses.*3 SAMPLE ROAD"):
        find("3")


def test_no_match_lists_the_candidates():
    with pytest.raises(ValueError, match="1 TEST STREET"):
        find("99")


def test_no_addresses_for_the_postcode_is_a_clear_error():
    with patch(f"{MODULE}.requests.get", return_value=json_response([])):
        with pytest.raises(ValueError, match="No addresses found for postcode"):
            ards.CouncilClass().find_uprn("BT00 0AA", "1")


def test_lookup_has_a_timeout():
    with patch(f"{MODULE}.requests.get", return_value=json_response()) as get:
        ards.CouncilClass().find_uprn("BT00 0AA", "1")
    assert get.call_args.kwargs["timeout"] > 0


def test_a_uprn_skips_the_address_lookup():
    reply = MagicMock(text=SOAP_REPLY)
    with patch(f"{MODULE}.requests.get") as get, patch(
        f"{MODULE}.requests.post", return_value=reply
    ) as post:
        data = ards.CouncilClass().parse_data(
            "", uprn="999", postcode="BT00 0AA", paon="1"
        )
    get.assert_not_called()
    assert "<UPRN>999</UPRN>" in post.call_args.kwargs["data"]
    assert post.call_args.kwargs["timeout"] > 0
    assert data["bins"][0]["type"] == "Blue bin"
    assert data["bins"][0]["collectionDate"] == datetime.now().strftime("%d/%m/%Y")


def test_postcode_and_house_number_resolve_the_uprn_used_for_the_calendar():
    reply = MagicMock(text=SOAP_REPLY)
    with patch(f"{MODULE}.requests.get", return_value=json_response()), patch(
        f"{MODULE}.requests.post", return_value=reply
    ) as post:
        ards.CouncilClass().parse_data("", postcode="BT00 0AA", house_number="10")
    assert "<UPRN>110</UPRN>" in post.call_args.kwargs["data"]


def test_no_bins_is_an_error_not_an_empty_list():
    reply = MagicMock(
        text="<getRoundCalendarForUPRNResult></getRoundCalendarForUPRNResult>"
    )
    with patch(f"{MODULE}.requests.post", return_value=reply):
        with pytest.raises(ValueError, match="No bin collections"):
            ards.CouncilClass().parse_data("", uprn="999")
