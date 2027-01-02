"""Broxbourne's address lookup can come back empty; the scraper should say so."""

from unittest.mock import MagicMock, patch

import pytest
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils import BroxbourneCouncil

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.BroxbourneCouncil"

POSTCODE_PAGE = """
<form class="form form--form-builder">
  <input type="hidden" name="__token" value="token-1">
  <input type="text" name="q_postcode" autocomplete="postal-code" value="">
  <button name="callback" value="lookup">Find address</button>
</form>
"""

NOT_FOUND = [("Please choose...", ""), ("My address was not found", "0")]
FOUND = [
    ("Please choose...", ""),
    ("1 Example Road, Hoddesdon", "148048608"),
    ("11 Example Road, Hoddesdon", "148048609"),
]


def _address_page(options):
    choices = "".join(f'<option value="{v}">{text}</option>' for text, v in options)
    return f"""
    <form class="form form--form-builder">
      <input type="hidden" name="__token" value="token-2">
      <input type="text" name="q_postcode" autocomplete="postal-code" value="EN8 7FL">
      <select name="q_address">{choices}</select>
      <button name="next" value="Next">Next</button>
    </form>
    """


def _result_page(rows):
    cells = "".join(f"<tr><td>{day}</td><td>{bin}</td></tr>" for day, bin in rows)
    return f"""
    <form class="form form--form-builder">
      <h1>When is my bin collection date?</h1>
      <table><tr><th>Date</th><th>Service</th></tr>{cells}</table>
    </form>
    """


def _run_with(options, rows=(("Mon 11 Jan", "Refuse"),), uprn="148048608"):
    """The scraper's result, and the fields of each form it posted."""
    session = MagicMock()
    session.get.return_value.text = POSTCODE_PAGE
    session.post.side_effect = [
        MagicMock(text=_address_page(options)),
        MagicMock(text=_result_page(rows)),
    ]
    # check_postcode calls api.postcodes.io; stub it so these stay offline.
    with patch(f"{MODULE_PATH}.check_postcode", return_value=True), patch(
        f"{MODULE_PATH}.requests.Session", return_value=session
    ):
        result = BroxbourneCouncil.CouncilClass().parse_data(
            "", uprn=uprn, postcode="EN8 7FL"
        )
    posted = [
        {name: value for name, (_, value) in call.kwargs["files"].items()}
        for call in session.post.call_args_list
    ]
    return result, posted


def test_an_empty_address_lookup_is_reported_as_the_councils_fault():
    # What the site returned for every postcode while its lookup was broken: the
    # placeholder plus a single "My address was not found" entry, and no real
    # addresses.
    with pytest.raises(ValueError, match="returned no addresses for postcode EN8 7FL"):
        _run_with(NOT_FOUND)


def test_the_error_names_the_council_side_cause_not_the_uprn():
    with pytest.raises(ValueError) as excinfo:
        _run_with(NOT_FOUND)

    message = str(excinfo.value)
    assert "its own search is currently" in message
    assert "148048608" not in message


@freeze_time("2027-01-04")
def test_a_populated_lookup_is_not_treated_as_broken():
    result, posted = _run_with(FOUND)
    assert result == {"bins": [{"type": "Refuse", "collectionDate": "11/01/2027"}]}
    assert posted == [
        {"__token": "token-1", "q_postcode": "EN8 7FL", "callback": "lookup"},
        {
            "__token": "token-2",
            "q_postcode": "EN8 7FL",
            "q_address": "148048608",
            "next": "Next",
        },
    ]


def test_a_uprn_missing_from_a_populated_lookup_is_an_error():
    with pytest.raises(ValueError, match="No address with UPRN 14804860 "):
        _run_with(FOUND, uprn="14804860")


@freeze_time("2026-12-30")
def test_dates_around_new_year_get_the_nearest_year_and_are_sorted():
    result, _ = _run_with(
        FOUND, rows=[("Mon 4 Jan", "Recycling"), ("Tue 29 Dec", "Refuse")]
    )
    assert result["bins"] == [
        {"type": "Refuse", "collectionDate": "29/12/2026"},
        {"type": "Recycling", "collectionDate": "04/01/2027"},
    ]


def test_a_result_page_without_dates_is_an_error():
    with pytest.raises(ValueError, match="no bin collections"):
        _run_with(FOUND, rows=[])
