"""Offline tests for KnowsleyMBCouncil, which makes the calls of a Mendix app.

The app describes the enquiry with empty dates until an address has been chosen
and its data has arrived. Empty dates must never pass for an answer.
"""

import html
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import KnowsleyMBCouncil

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.KnowsleyMBCouncil"

ADDRESSES = {
    "address-11": "11 Example Road, Huyton, L36 0AA",
    "address-1": "1 Example Road, Huyton, L36 0AA",
}

FORM_PAGE = html.escape(
    '{"caption":{"value":"Search for address"},"action":{"operationId":"op-search"}}'
    '{"caption":{"value":"Choose this address"},"action":{"operationId":"op-choose"}}'
)


def _open_form(path, parameter, guid):
    return {
        "type": "open_form",
        "args": {"FormPath": path, "FormParameters": {parameter: guid}},
    }


def _dates(maroon, grey, blue):
    return {
        "NextMaroon": {"value": maroon},
        "NextGrey": {"value": grey},
        "NextBlue": {"value": blue},
    }


def _run_with(dates, paon="1", answers=True):
    """The scraper's result, and the guid of each address it chose."""
    chosen = []

    def reply(body):
        if body["action"] == "get_session_data":
            return {
                "csrftoken": "token-1",
                "cachebust": "123",
                "objects": [{"guid": "redirect-1"}],
                "instructions": [_open_form("Redirect.page.xml", "R", "redirect-1")],
            }
        if body["action"] == "executeaction":
            return {
                "objects": [{"guid": "enquiry-1"}],
                "changes": {"enquiry-1": _dates("", "", "")},
                "instructions": [_open_form("Enquiry.page.xml", "E", "enquiry-1")],
            }
        if body["operationId"] == "op-search":
            return {
                "objects": [{"guid": guid} for guid in ADDRESSES],
                "changes": {
                    guid: {"FullAddress": {"value": address}}
                    for guid, address in ADDRESSES.items()
                },
            }
        assert body["operationId"] == "op-choose"
        guid = body["params"]["Generic_Address"]["guid"]
        chosen.append(guid)
        if not answers:
            return {}
        return {
            "changes": {
                "enquiry-1": {"EnquiryAddress": {"value": ADDRESSES[guid]}, **dates}
            }
        }

    session = MagicMock()
    session.get.return_value.text = FORM_PAGE
    session.post.side_effect = lambda url, json, timeout: MagicMock(
        json=lambda: reply(json)
    )
    # check_postcode calls api.postcodes.io; stub it so these stay offline.
    with patch(f"{MODULE_PATH}.check_postcode", return_value=True), patch(
        f"{MODULE_PATH}.requests.Session", return_value=session
    ):
        result = KnowsleyMBCouncil.CouncilClass().parse_data(
            "", paon=paon, postcode="L36 0AA"
        )
    return result, chosen


def test_empty_dates_are_an_error():
    with pytest.raises(ValueError, match="No collection dates found for 1 Example"):
        _run_with(_dates("", "", None))


def test_no_answer_for_the_chosen_address_is_an_error():
    with pytest.raises(ValueError, match="gave no answer for 1 Example Road"):
        _run_with({}, answers=False)


def test_dates_are_parsed_and_sorted():
    result, _ = _run_with(_dates("Monday 26/10/2026", "Monday 19/10/2026", ""))
    assert result == {
        "bins": [
            {"type": "Grey", "collectionDate": "19/10/2026"},
            {"type": "Maroon", "collectionDate": "26/10/2026"},
        ]
    }


@pytest.mark.parametrize("paon, guid", [("1", "address-1"), ("11", "address-11")])
def test_the_house_number_is_matched_as_a_whole(paon, guid):
    _, chosen = _run_with(_dates("Monday 26/10/2026", "", ""), paon=paon)
    assert chosen == [guid]


def test_an_unlisted_house_is_an_error():
    with pytest.raises(ValueError, match="No address starting with '2'"):
        _run_with(_dates("Monday 26/10/2026", "", ""), paon="2")
