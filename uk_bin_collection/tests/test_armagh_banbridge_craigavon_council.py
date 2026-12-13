"""Offline tests for Armagh, Banbridge and Craigavon's postcode + house number lookup (invented addresses)."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    ArmaghBanbridgeCraigavonCouncil as abc_council,
)

MODULE = "uk_bin_collection.uk_bin_collection.councils.ArmaghBanbridgeCraigavonCouncil"

ADDRESSES = [
    ("101", " 1, TEST STREET, BT00 0AA"),
    ("110", " 10, TEST STREET, BT00 0AA"),
    ("111", " 11, TEST STREET, BT00 0AA"),
    ("102", " 1A, TEST STREET, BT00 0AA"),
    ("205", " FLAT 2, 5, MILL COURT, BT00 0AA"),
    ("301", " 3, SAMPLE ROAD, BT00 0AA"),
    ("302", " 3, SAMPLE ROAD, BT00 0AA"),
    ("400", " TEST CHURCH HALL, SAMPLE ROAD, BT00 0AA"),
]
RESULT_PAGE = """<div class="heading bg-black"></div>
<div class="col-sm-12 col-md-9"><h4>Monday 14/12/2026</h4></div>"""


def address_page(addresses=ADDRESSES) -> str:
    options = "".join(f'<option value="{v}">{t}</option>' for v, t in addresses)
    return f'<select><option value="">Select your Address</option>{options}</select>'


def response(text: str) -> MagicMock:
    mock = MagicMock()
    mock.text = text
    return mock


def run(sessions_pages, **kwargs):
    """Run parse_data with a fake session that serves the given pages in order."""
    session = MagicMock()
    session.get.side_effect = [response(page) for page in sessions_pages]
    with patch(f"{MODULE}.requests.Session", return_value=session):
        return abc_council.CouncilClass().parse_data("", **kwargs), session


def test_house_number_picks_exactly_that_address():
    for paon, uprn in (("1", "101"), ("10", "110"), ("1A", "102")):
        _, session = run(
            [address_page(), RESULT_PAGE], postcode="BT00 0AA", house_number=paon
        )
        assert session.get.call_args.args[0].endswith(f"address={uprn}")


def test_a_name_matches_a_non_numbered_address():
    _, session = run(
        [address_page(), RESULT_PAGE],
        postcode="BT00 0AA",
        house_number="Test Church Hall",
    )
    assert session.get.call_args.args[0].endswith("address=400")


def test_number_found_only_later_in_the_label_is_not_a_match():
    with pytest.raises(ValueError, match="No address starting with '5'"):
        run([address_page()], postcode="BT00 0AA", house_number="5")


def test_two_identical_addresses_are_ambiguous_and_listed():
    with pytest.raises(ValueError, match="matches 2 addresses.*3, SAMPLE ROAD"):
        run([address_page()], postcode="BT00 0AA", house_number="3")


def test_no_addresses_for_the_postcode_is_a_clear_error():
    with pytest.raises(ValueError, match="No addresses found for postcode"):
        run([address_page([])], postcode="BT00 0AA", house_number="1")


def test_every_request_has_a_timeout():
    _, session = run(
        [address_page(), RESULT_PAGE], postcode="BT00 0AA", house_number="1"
    )
    assert all(call.kwargs["timeout"] > 0 for call in session.get.call_args_list)


def test_a_uprn_skips_the_address_lookup():
    data, session = run([RESULT_PAGE], uprn="999", postcode="BT00 0AA", paon="1")
    assert session.get.call_count == 1
    assert session.get.call_args.args[0].endswith("address=999")
    assert data["bins"] == [{"collectionDate": "14/12/2026", "type": "Domestic"}]


def test_no_bins_is_an_error_not_an_empty_list():
    with pytest.raises(ValueError, match="No bin collections"):
        run(["<html></html>"], uprn="999")


EXISTING_DATES_PAGE = """
<div class="heading bg-black">Domestic</div>
<div class="col-sm-12 col-md-9"><h4>Friday 30/10/2026</h4><h4>Friday 13/11/2026</h4></div>
<div class="heading bg-green">Recycling</div>
<div class="col-sm-12 col-md-9"><h4>Friday 23/10/2026</h4><h4>No date yet</h4></div>
<div class="heading bg-brown">Garden</div>
<div class="col-sm-12 col-md-9"><h4>06/11/2026</h4></div>
"""


def test_dates_with_a_weekday_prefix_are_parsed_and_sorted():
    response = MagicMock(text=EXISTING_DATES_PAGE)
    with patch("requests.Session.get", return_value=response):
        data = abc_council.CouncilClass().parse_data("", uprn="185625284")
    assert data["bins"] == [
        {"collectionDate": "23/10/2026", "type": "Recycling"},
        {"collectionDate": "30/10/2026", "type": "Domestic"},
        {"collectionDate": "06/11/2026", "type": "Garden"},
        {"collectionDate": "13/11/2026", "type": "Domestic"},
    ]
