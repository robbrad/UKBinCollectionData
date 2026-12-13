"""Offline tests for Redditch's postcode + house number lookup (fixture addresses are invented)."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    RedditchBoroughCouncil as redditch,
)

MODULE = "uk_bin_collection.uk_bin_collection.councils.RedditchBoroughCouncil"

ADDRESSES = [
    ("1001", "1 TEST STREET"),
    ("1010", "10 TEST STREET"),
    ("1011", "11 TEST STREET"),
    ("1001A", "1A TEST STREET"),
    ("2005", "FLAT 2 5 MILL COURT"),
    ("3001", "3 SAMPLE ROAD"),
    ("3002", "3 SAMPLE ROAD"),
    ("4000", "THE OLD RECTORY CHURCH LANE"),
]


def address_page(addresses=ADDRESSES) -> bytes:
    options = "".join(f'<option value="{v}">{t}</option>' for v, t in addresses)
    return f'<select name="UPRN"><option value="">Choose</option>{options}</select>'.encode()


BIN_PAGE = b"""<div class="collection-container"><img alt="Refuse">
<p class="caption">Next collection Monday, 14 December 2026</p>
<ul><li>Monday, 28 December 2026</li></ul></div>"""


def response(content: bytes) -> MagicMock:
    mock = MagicMock()
    mock.content = content
    return mock


def find(paon: str) -> str:
    with patch(f"{MODULE}.requests.post", return_value=response(address_page())):
        return redditch.CouncilClass().find_uprn("AB1 2CD", paon)


def test_house_number_picks_exactly_that_address():
    assert find("1") == "1001"
    assert find("10") == "1010"
    assert find("1A") == "1001A"


def test_number_found_only_later_in_the_label_is_not_a_match():
    with pytest.raises(ValueError, match="No address starting with '5'"):
        find("5")


def test_two_identical_addresses_are_ambiguous_and_listed():
    with pytest.raises(ValueError, match="matches 2 addresses.*3 SAMPLE ROAD"):
        find("3")


def test_no_match_lists_the_candidates():
    with pytest.raises(ValueError, match="1 TEST STREET"):
        find("99")


def test_lookup_has_a_timeout():
    with patch(
        f"{MODULE}.requests.post", return_value=response(address_page())
    ) as post:
        redditch.CouncilClass().find_uprn("AB1 2CD", "1")
    assert post.call_args.kwargs["timeout"] > 0


def test_a_uprn_skips_the_address_lookup():
    with patch(f"{MODULE}.requests.post", return_value=response(BIN_PAGE)) as post:
        data = redditch.CouncilClass().parse_data(
            "", uprn="12345", postcode="X", paon="1"
        )
    assert post.call_count == 1
    assert post.call_args.kwargs["data"] == {"UPRN": "12345"}
    assert [b["collectionDate"] for b in data["bins"]] == ["14/12/2026", "28/12/2026"]


def test_postcode_and_house_number_resolve_the_uprn_then_fetch_bins():
    pages = [response(address_page()), response(BIN_PAGE)]
    with patch(f"{MODULE}.requests.post", side_effect=pages) as post:
        redditch.CouncilClass().parse_data("", postcode="AB1 2CD", house_number="10")
    assert post.call_args.kwargs["data"] == {"UPRN": "1010"}


def test_no_bins_is_an_error_not_an_empty_list():
    with patch(f"{MODULE}.requests.post", return_value=response(b"<html></html>")):
        with pytest.raises(ValueError, match="No bin collections"):
            redditch.CouncilClass().parse_data("", uprn="12345")
