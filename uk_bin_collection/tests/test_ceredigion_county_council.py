"""Ceredigion's postcode search is an Ebase form: postcode, address, confirmation, dates."""

from unittest.mock import MagicMock, patch
from urllib.parse import urljoin

import pytest
import requests
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils import CeredigionCountyCouncil

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.CeredigionCountyCouncil"

ACTION = "REFUSE_ROUTES.eb?ebz=1_1700000000000"

POSTCODE_BOX = '<input name="CTRL:LqOyNSK3:_:A" data-ebv-desc="Postcode" type="text"/>'
FIND_BUTTON = '<input name="CTRL:65qHt59l:_" type="submit" value="Find Address"/>'
NEXT_BUTTON = '<input name="CTRL:2SZqK9ha:_" type="submit" value="Next"/>'

ADDRESSES = [
    "BWTHYN GLAS, LLANFFUG, CEREDIGION, AA1 1AA",
    "10 HEOL FFUG, LLANFFUG, CEREDIGION, AA1 1AA",
    "1 HEOL FFUG, LLANFFUG, CEREDIGION, AA1 1AA",
    "1A HEOL FFUG, LLANFFUG, CEREDIGION, AA1 1AA",
    "TY FFUG UCHAF, LLANFFUG, CEREDIGION, AA1 1AA",
    "TY FFUG ISAF, LLANFFUG, CEREDIGION, AA1 1AA",
]


def _page(step, content):
    return (
        f'<html><body><form action="{ACTION}" method="post" name="RW">'
        '<input name="formid" type="hidden" value="/Forms/REFUSE_ROUTES"/>'
        f'<input name="pageSeq" type="hidden" value="{step}"/>'
        f"{content}</form></body></html>"
    )


SEARCH_PAGE = _page(1, POSTCODE_BOX + FIND_BUTTON)
ADDRESS_PAGE = _page(
    2,
    '<select name="CTRL:FAoCdSOy:_:A" data-ebv-changeaction="CTRL:FAoCdSOy:_:B.h">'
    '<option selected="selected" value="">Please select</option>'
    + "".join(f'<option value="{i}">{a}</option>' for i, a in enumerate(ADDRESSES))
    + '</select><input name="CTRL:FAoCdSOy:_:B.h" type="hidden"/>',
)
CONFIRM_PAGE = _page(3, NEXT_BUTTON)


def _panel(schedule, when, bins):
    # Each schedule sits in a wrapper of its own, which is what scopes
    # find_next_siblings to that panel's own bin types. Keep that nesting: flatten it
    # and the first panel claims every waste_image on the page, producing duplicate
    # bins with the wrong dates.
    blocks = "".join(
        f'<div class="waste_image"><img alt=""/><div><span>{b}</span></div></div>'
        for b in bins
    )
    return (
        f'<div><div class="mb-3"><span>{schedule}</span>'
        f"<span><strong>Next collection:</strong> {when}</span></div>{blocks}</div>"
    )


RESULTS_PAGE = _page(
    4,
    _panel(
        "Weekly, every Monday",
        "Monday 19th October",
        ["Clear Recycling Bag", "Food Waste"],
    )
    + _panel(
        "Every 3 weeks",
        "Monday 2nd November",
        ["Non-Recyclable Waste", "Glass Bottles and Jars"],
    ),
)


class FakeForm:
    """The council's form: it only moves on when a step sends what a browser would."""

    def __init__(self, **pages):
        self.pages = {
            "search": SEARCH_PAGE,
            "address": ADDRESS_PAGE,
            "confirm": CONFIRM_PAGE,
            "results": RESULTS_PAGE,
            **pages,
        }
        self.headers = {}
        self.step = "search"
        self.postcode = None
        self.chosen = None

    def _response(self):
        response = MagicMock()
        response.text = self.pages[self.step]
        return response

    def get(self, url, **kwargs):
        assert url == CeredigionCountyCouncil.FORM_URL
        return self._response()

    def post(self, url, data, **kwargs):
        assert url == urljoin(CeredigionCountyCouncil.FORM_URL, ACTION)
        assert data["formid"] == "/Forms/REFUSE_ROUTES"
        if self.step == "search" and data.get("CTRL:65qHt59l:_") == "Find Address":
            self.postcode = data["CTRL:LqOyNSK3:_:A"]
            self.step = "address"
        elif self.step == "address" and data.get("CTRL:FAoCdSOy:_:B.h") == "X":
            self.chosen = ADDRESSES[int(data["CTRL:FAoCdSOy:_:A"])]
            self.step = "confirm"
        elif self.step == "confirm" and data.get("CTRL:2SZqK9ha:_") == "Next":
            self.step = "results"
        return self._response()


def parse(form, paon="BWTHYN GLAS"):
    with patch(f"{MODULE_PATH}.requests.Session", return_value=form), patch(
        f"{MODULE_PATH}.check_postcode"
    ):
        return CeredigionCountyCouncil.CouncilClass().parse_data(
            "", paon=paon, postcode="AA1 1AA"
        )


# --- postcode search -------------------------------------------------------


def test_the_postcode_is_sent_to_the_form():
    form = FakeForm()
    parse(form)
    assert form.postcode == "AA1 1AA"


@pytest.mark.parametrize("missing", [POSTCODE_BOX, FIND_BUTTON])
def test_a_changed_search_page_is_an_error(missing):
    form = FakeForm(search=SEARCH_PAGE.replace(missing, ""))
    with pytest.raises(ValueError, match="changed or is unavailable"):
        parse(form)


def test_a_postcode_without_addresses_is_an_error():
    form = FakeForm(address=_page(2, "<span>No addresses found</span>"))
    with pytest.raises(ValueError, match="lists no addresses for AA1 1AA"):
        parse(form)


def test_an_http_error_is_not_swallowed():
    form = FakeForm()
    response = MagicMock()
    response.raise_for_status.side_effect = requests.HTTPError("503")
    form.get = MagicMock(return_value=response)
    with pytest.raises(requests.HTTPError):
        parse(form)


# --- choosing the address --------------------------------------------------


@pytest.mark.parametrize(
    "paon, expected",
    [
        ("BWTHYN GLAS", ADDRESSES[0]),
        ("Bwthyn Glas", ADDRESSES[0]),
        (ADDRESSES[0], ADDRESSES[0]),
        ("Bwthyn Glas, Llanffug, AA1 1AA", ADDRESSES[0]),
        ("10", ADDRESSES[1]),
        ("1", ADDRESSES[2]),
        ("1a", ADDRESSES[3]),
        ("1 A Heol Ffug", ADDRESSES[3]),
        ("TY FFUG ISAF", ADDRESSES[5]),
    ],
)
def test_the_right_address_is_chosen(paon, expected):
    form = FakeForm()
    parse(form, paon)
    assert form.chosen == expected


@pytest.mark.parametrize("paon", ["2", "1B", "BWTHYN COCH", "GLAS"])
def test_an_address_that_is_not_listed_is_an_error(paon):
    form = FakeForm()
    with pytest.raises(ValueError, match="No address starting with"):
        parse(form, paon)
    assert form.chosen is None


def test_an_unclear_address_is_an_error():
    form = FakeForm()
    with pytest.raises(ValueError, match="matches 2 addresses"):
        parse(form, "TY FFUG")
    assert form.chosen is None


# --- results parsing -------------------------------------------------------


@freeze_time("2026-10-15")
def test_every_schedule_panel_contributes_its_own_bins():
    assert parse(FakeForm()) == {
        "bins": [
            {"type": "Clear Recycling Bag", "collectionDate": "19/10/2026"},
            {"type": "Food Waste", "collectionDate": "19/10/2026"},
            {"type": "Non-Recyclable Waste", "collectionDate": "02/11/2026"},
            {"type": "Glass Bottles and Jars", "collectionDate": "02/11/2026"},
        ]
    }


def test_a_second_schedule_panel_is_not_dropped():
    # Regression guard: the parser used to match one auto-generated panel class
    # and silently lose every other schedule.
    types = [b["type"] for b in parse(FakeForm())["bins"]]
    assert "Non-Recyclable Waste" in types, "the 'Every 3 weeks' panel was dropped"


@freeze_time("2026-10-15")
def test_ordinal_suffixes_are_tolerated():
    for suffix in ("1st", "2nd", "3rd", "4th"):
        form = FakeForm(results=RESULTS_PAGE.replace("19th", suffix))
        day = suffix[:-2].zfill(2)
        assert parse(form)["bins"][0]["collectionDate"].startswith(f"{day}/10/")


def test_a_panel_without_a_parsable_date_is_skipped():
    form = FakeForm(results=RESULTS_PAGE.replace("Monday 2nd November", "TBC"))
    types = [b["type"] for b in parse(form)["bins"]]
    assert types == ["Clear Recycling Bag", "Food Waste"]


def test_no_panels_at_all_is_an_error():
    form = FakeForm(results=_page(4, "<p>Nothing here</p>"))
    with pytest.raises(ValueError, match="no collection dates"):
        parse(form)
