"""Wokingham: an unknown house must never get another home's dates."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import WokinghamBoroughCouncil

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.WokinghamBoroughCouncil"

FORM = """<form class="waste-collection-api-form" id="waste-collection-api-form">
<input type="hidden" name="form_build_id" value="form-1">
<input type="hidden" name="form_id" value="waste_collection_api_form">{}</form>"""
ADDRESSES = """<select name="address_options" id="edit-address-options">
<option value="">Select an address</option>
<option value="101">11 EXAMPLE ROAD, WOKINGHAM</option>
<option value="102">1 EXAMPLE ROAD, WOKINGHAM</option></select>"""
CARDS = """<div class="card card--waste"><h3>Recycling</h3>
<span class="card__date">Today 06/01/2027</span></div>
<div class="card card--waste"><h3>Household waste</h3>
<span class="card__date">Tuesday 12/01/2027</span></div>
<div class="card card--waste"><h3>Garden waste</h3>
<span class="card__date">Not subscribed</span></div>"""


def _run(house, cards=CARDS):
    """The scraper's result, and the address it chose."""
    session = MagicMock()
    session.get.return_value.text = FORM.format("")
    session.post.side_effect = [
        MagicMock(text=FORM.format(ADDRESSES)),
        MagicMock(text=FORM.format("") + cards),
    ]
    with patch(f"{MODULE_PATH}.check_postcode", return_value=True), patch(
        f"{MODULE_PATH}.requests.Session", return_value=session
    ):
        result = WokinghamBoroughCouncil.CouncilClass().parse_data(
            "", postcode="RG40 2HR", paon=house
        )
    return result, session.post.call_args.kwargs["data"]["address_options"]


def test_the_dates_are_those_of_the_chosen_house():
    result, chosen = _run("1")
    assert chosen == "102"
    assert result == {
        "bins": [
            {"type": "Recycling", "collectionDate": "06/01/2027"},
            {"type": "Household waste", "collectionDate": "12/01/2027"},
        ]
    }


def test_an_unknown_house_is_an_error_not_a_guess():
    with pytest.raises(ValueError, match="No address starting with '9873'"):
        _run("9873")


def test_a_page_without_collections_is_an_error():
    with pytest.raises(ValueError, match="no bin collections"):
        _run("1", cards="")
