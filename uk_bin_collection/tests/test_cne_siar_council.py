"""Offline tests for the year given to Cne Siar's collection dates, which have none."""

from datetime import datetime as real_datetime
from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection import common
from uk_bin_collection.uk_bin_collection.councils import CneSiarCouncil as module

ACCORDION_PAGE = """
<div class="paragraph--type--localgov-accordion-pane"><button>Back</button>
<div class="field--name-localgov-body-text"><h4>Locations</h4><p>Back, Coll</p>
<ol><li>December 15th</li><li>December 29th</li><li>January 12th</li></ol></div></div>
"""
TABLE_PAGE = """
<table><thead><tr><th>Area</th><th>December</th><th>January</th></tr></thead>
<tbody><tr><td>Castlebay</td><td>{december}</td><td>{january}</td></tr></tbody></table>
"""
SIMPLE_TABLE = TABLE_PAGE.format(december="15th, 29th", january="12th")
RECYCLING_TABLE = TABLE_PAGE.format(
    december="<p><strong>Paper/Card</strong><br>15th, 29th</p>",
    january="<p><strong>Paper/Card</strong><br>12th</p>",
)


def frozen_datetime(*now):
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(*now)

    return FrozenDatetime


def read_dates(page: str, now: tuple) -> list:
    council = module.CouncilClass()
    session = Mock()
    session.get.return_value = Mock(text=page)
    found = {"bins": []}
    frozen = frozen_datetime(*now)
    with patch.object(module, "datetime", frozen), patch.object(
        common, "datetime", frozen
    ):
        if page is ACCORDION_PAGE:
            council._parse_lh_accordion_page(session, "", "Refuse", "back", found)
        else:
            council._parse_ub_table_page(
                session, "", "Refuse", "castlebay", found, page is RECYCLING_TABLE
            )
    return [b["collectionDate"] for b in found["bins"]]


@pytest.mark.parametrize(
    "page",
    [ACCORDION_PAGE, SIMPLE_TABLE, RECYCLING_TABLE],
    ids=["accordion", "table", "recycling table"],
)
@pytest.mark.parametrize(
    "now, expected",
    [
        # 29 December is today, so it still counts as upcoming
        ((2026, 12, 29, 9), ["29/12/2026", "12/01/2027"]),
        ((2027, 1, 2, 9), ["12/01/2027"]),
    ],
    ids=["december", "january"],
)
def test_dates_get_the_right_year_around_new_year(page, now, expected):
    assert read_dates(page, now) == expected


@pytest.mark.parametrize("text", ["", "Please note", "April 31st"])
def test_text_that_is_not_a_date_is_ignored(text):
    assert module.CouncilClass()._parse_date_text(text) is None
