"""Unit tests for the dates South Norfolk's bin calendar gives in words.

When a holiday moves a collection, the council adds a note after its date, such
as "Sat 2 Jan(Adjusted for Christmas)  then every alternate  Thu".
"""

from datetime import datetime as real_datetime
from html import escape
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection import common
from uk_bin_collection.uk_bin_collection.councils import SouthNorfolkCouncil

RESPONSE = """<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>
<getRoundCalendarForUPRNResponse xmlns="http://webaspx-collections.azurewebsites.net/">
<getRoundCalendarForUPRNResult>{html}</getRoundCalendarForUPRNResult>
</getRoundCalendarForUPRNResponse></soap:Body></soap:Envelope>"""


def parse_fixture(html: str, now: real_datetime) -> list[dict]:
    """The bins found in the council's calendar HTML, on `now`."""

    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    response = SimpleNamespace(status_code=200, text=RESPONSE.format(html=escape(html)))
    with patch.object(
        SouthNorfolkCouncil.requests, "post", return_value=response
    ), patch.object(SouthNorfolkCouncil, "datetime", FrozenDatetime), patch.object(
        common, "datetime", FrozenDatetime
    ):
        return SouthNorfolkCouncil.CouncilClass().parse_data("", uprn="100000000000")[
            "bins"
        ]


def test_every_bin_is_read_when_christmas_moves_some_of_them():
    """The reply for this council's address in input.json on 29 December 2026."""
    html = (
        "<b>RefuseBin</b>: Thu 7 Jan then every alternate  Thu<br>"
        "<b>RecycleBin</b>: Sat 2 Jan(Adjusted for Christmas)  then every alternate  Thu<br>"
        "<b>Food</b>: Sat 2 Jan(Adjusted for Christmas) (Adjusted for Christmas)  then every Thu<br>"
    )

    assert parse_fixture(html, real_datetime(2026, 12, 29)) == [
        {"type": "RefuseBin", "collectionDate": "07/01/2027"},
        {"type": "RecycleBin", "collectionDate": "02/01/2027"},
        {"type": "Food", "collectionDate": "02/01/2027"},
    ]


@pytest.mark.parametrize("note", ["", "(Adjusted for Christmas) "])
@pytest.mark.parametrize(
    "day, expected", [("Today", "29/12/2026"), ("Tomorrow", "30/12/2026")]
)
def test_today_and_tomorrow_are_read_with_or_without_a_note(day, expected, note):
    html = f"<b>RecycleBin</b>: {day}{note} then every alternate  Tue<br>"

    assert parse_fixture(html, real_datetime(2026, 12, 29)) == [
        {"type": "RecycleBin", "collectionDate": expected}
    ]
