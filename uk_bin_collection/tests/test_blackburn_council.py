"""Unit tests for Blackburn's per-UPRN collection calendar parser.

MyBins (mybins.blackburn.gov.uk) was retired and now serves an HTML "moved"
page; the schedule lives on blackburn.gov.uk/waste-collection-schedule/view/<uprn>.
"""

from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import BlackburnCouncil
from uk_bin_collection.uk_bin_collection.councils.BlackburnCouncil import (
    parse_collection_schedule,
)

TODAY = date(2026, 12, 13)


def _day(iso: str, bin_type: str) -> str:
    return f"""<li class="waste-collection__day">
      <span class="waste-collection__day--day"><time datetime="{iso}">{iso[-2:]}</time></span>
      <span class="waste-collection__day--type">
        {bin_type}
      </span></li>"""


def _page(*days: str) -> str:
    return f'<div class="waste-collection"><ul>{"".join(days)}</ul></div>'


def test_parses_sorted_and_skips_past_dates():
    html = _page(
        _day("2026-12-23", "General waste"),
        _day("2026-12-01", "Paper and cardboard"),
        _day("2026-12-16", "Glass, metals and plastics"),
    )
    assert parse_collection_schedule(html, "1", TODAY) == {
        "bins": [
            {"type": "Glass, metals and plastics", "collectionDate": "16/12/2026"},
            {"type": "General waste", "collectionDate": "23/12/2026"},
        ]
    }


def test_no_calendar_raises():
    html = "<div class='waste-collection'><h3>No collection schedule found</h3></div>"
    with pytest.raises(ValueError, match="No collection schedule"):
        parse_collection_schedule(html, "1", TODAY)


def test_only_past_dates_raises():
    with pytest.raises(ValueError, match="No upcoming"):
        parse_collection_schedule(_page(_day("2026-12-01", "X")), "1", TODAY)


ADDRESS_LIST = """<select name="uprn"><option value="">Choose</option>
<option value="111">18 Example Street, Blackburn</option>
<option value="222">180 Example Street, Blackburn</option></select>"""


def test_find_uprn_matches_the_whole_house_number():
    with patch.object(BlackburnCouncil.requests, "get") as get:
        get.return_value = MagicMock(text=ADDRESS_LIST)
        assert BlackburnCouncil.find_uprn("BB1 2LG", "18") == "111"


def test_find_uprn_raises_for_an_unknown_house_number():
    with patch.object(BlackburnCouncil.requests, "get") as get:
        get.return_value = MagicMock(text=ADDRESS_LIST)
        with pytest.raises(ValueError):
            BlackburnCouncil.find_uprn("BB1 2LG", "7")
