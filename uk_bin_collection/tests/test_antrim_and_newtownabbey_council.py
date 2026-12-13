"""Offline tests for Antrim and Newtownabbey's postcode + house number lookup (invented addresses)."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    AntrimAndNewtonabbeyCouncil as antrim,
)

MODULE = "uk_bin_collection.uk_bin_collection.councils.AntrimAndNewtonabbeyCouncil"

ADDRESSES = [
    ("101", "1 TEST STREET, ANTRIM, BT00 0AA"),
    ("110", "10 TEST STREET, ANTRIM, BT00 0AA"),
    ("111", "11 TEST STREET, ANTRIM, BT00 0AA"),
    ("102", "1A TEST STREET, ANTRIM, BT00 0AA"),
    ("205", "FLAT 2, 5 MILL COURT, ANTRIM, BT00 0AA"),
    ("301", "3 SAMPLE ROAD, ANTRIM, BT00 0AA"),
    ("302", "3 SAMPLE ROAD, ANTRIM, BT00 0AA"),
]
DROPDOWN = antrim.LOOKUP_PREFIX + "ddlAddress"
SEARCH_FORM = (
    '<form id="form"><input type="hidden" name="__VIEWSTATE" value="x"></form>'
)
BIN_PAGE = """<div class="feature-box bins"><p class="date">Mon 14 Dec, 2026</p>
<ul><li>Grey bin</li></ul></div>"""


def address_page(addresses=ADDRESSES) -> str:
    options = "".join(f'<option value="{v}">{t}</option>' for v, t in addresses)
    return (
        f'<select name="{DROPDOWN}"><option value="">Select your address</option>'
        f"{options}</select>"
    )


def response(text: str) -> MagicMock:
    mock = MagicMock()
    mock.text = text
    mock.content = text.encode()
    return mock


def find(paon: str):
    session = MagicMock()
    session.get.return_value = response(SEARCH_FORM)
    session.post.return_value = response(address_page())
    return antrim.CouncilClass().find_property_id(session, "BT00 0AA", paon), session


def test_house_number_picks_exactly_that_address():
    assert find("1")[0] == "101"
    assert find("10")[0] == "110"
    assert find("1A")[0] == "102"


def test_number_found_only_later_in_the_label_is_not_a_match():
    with pytest.raises(ValueError, match="No address starting with '5'"):
        find("5")


def test_two_identical_addresses_are_ambiguous_and_listed():
    with pytest.raises(ValueError, match="matches 2 addresses.*3 SAMPLE ROAD"):
        find("3")


def test_no_match_lists_the_candidates():
    with pytest.raises(ValueError, match="1 TEST STREET"):
        find("99")


def test_missing_dropdown_is_a_clear_error():
    session = MagicMock()
    session.get.return_value = response(SEARCH_FORM)
    session.post.return_value = response("<html></html>")
    with pytest.raises(ValueError, match="No addresses found for postcode"):
        antrim.CouncilClass().find_property_id(session, "BT00 0AA", "1")


def test_every_lookup_request_has_a_timeout():
    _, session = find("1")
    for call in (*session.get.call_args_list, *session.post.call_args_list):
        assert call.kwargs["timeout"] > 0


def test_postcode_and_house_number_fetch_that_propertys_schedule():
    session = MagicMock()
    session.get.side_effect = [response(SEARCH_FORM), response(BIN_PAGE)]
    session.post.return_value = response(address_page())
    with patch(f"{MODULE}.requests.Session", return_value=session):
        data = antrim.CouncilClass().parse_data(
            None, postcode="BT00 0AA", house_number="10"
        )
    assert session.get.call_args.args[0] == antrim.SCHEDULE_URL.format("110")
    assert session.get.call_args.kwargs["timeout"] > 0
    assert data["bins"] == [{"type": "Grey bin", "collectionDate": "14/12/2026"}]


def test_without_postcode_and_house_number_the_given_page_is_parsed_with_no_lookup():
    with patch(f"{MODULE}.requests.Session") as session_class:
        data = antrim.CouncilClass().parse_data(response(BIN_PAGE))
    session_class.assert_not_called()
    assert len(data["bins"]) == 1


def test_a_schedule_with_no_collections_is_an_error():
    with pytest.raises(ValueError, match="No collections found"):
        antrim.CouncilClass().parse_data(response("<html></html>"))
