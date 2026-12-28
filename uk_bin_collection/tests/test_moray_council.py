"""Unit tests for Moray's per-year calendar pages.

Each page covers January to December of one year. Fixtures are cut down from
the live pages.
"""

from unittest.mock import MagicMock, patch

import pytest
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils.MorayCouncil import CouncilClass


def calendar_page(month, days):
    cells = "".join(f"<div class='{css}'>{day}</div>" for day, css in days)
    return (
        "<div class='month-container'>"
        f"<div class='month-header'><h2>{month}</h2></div>"
        "<div class='days-container'><div class='blank'>&nbsp;</div>"
        f"{cells}</div></div>"
    )


PAGE_2026 = calendar_page("December", [(21, "O"), (22, "GPC"), (23, "")])
PAGE_2027 = calendar_page("January", [(5, "B"), (12, "GPC"), (15, "O")])


def collect(pages):
    def fake_get(url, **kwargs):
        year = int(url.split("/cal_")[1].split("_")[0])
        if year in pages:
            return MagicMock(status_code=200, text=pages[year])
        return MagicMock(status_code=404, text="Not Found")

    with patch("requests.get", side_effect=fake_get):
        bins = CouncilClass().parse_data("", uprn="28634")["bins"]
    return [(b["collectionDate"], b["type"]) for b in bins]


JANUARY_2027 = [
    ("05/01/2027", "Brown Bin"),
    ("12/01/2027", "Green Bin"),
    ("12/01/2027", "Purple Bin"),
    ("12/01/2027", "Blue Bin"),
    ("15/01/2027", "Glass Container"),
]


@freeze_time("2026-12-24")
def test_reads_next_year_after_the_last_collection_of_this_year():
    assert collect({2026: PAGE_2026, 2027: PAGE_2027}) == JANUARY_2027


@freeze_time("2026-12-22")
def test_joins_the_two_calendars_in_date_order():
    assert (
        collect({2026: PAGE_2026, 2027: PAGE_2027})
        == [
            ("22/12/2026", "Green Bin"),
            ("22/12/2026", "Purple Bin"),
            ("22/12/2026", "Blue Bin"),
        ]
        + JANUARY_2027
    )


@freeze_time("2026-12-21")
def test_keeps_this_year_when_next_year_is_not_published():
    assert [date for date, _ in collect({2026: PAGE_2026})] == [
        "21/12/2026",
        "22/12/2026",
        "22/12/2026",
        "22/12/2026",
    ]


@freeze_time("2026-10-01")
def test_does_not_answer_from_next_year_alone():
    assert collect({2027: PAGE_2027}) == []
