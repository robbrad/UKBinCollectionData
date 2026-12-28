"""Unit tests for Lewisham's holiday table (revised collection days).

TABLE is reduced from a live capture of the collection page on 2026-12-22.
"""

import json
from datetime import date
from unittest.mock import MagicMock, patch

import pytest
import requests

from uk_bin_collection.uk_bin_collection.councils import LondonBoroughLewisham as lew

TABLE = """
<h2>Christmas and New Year 2026 bin collection dates</h2>
<table class="markup-table"><tbody>
<tr><td><p><strong>Normal collection day</strong></p></td>
<td><p><strong>&nbsp;Revised collection day&nbsp;</strong></p></td></tr>
<tr><td class="markup-td">Friday 25 December</td><td class="markup-td">Thursday 24 December</td></tr>
<tr><td>&nbsp;</td><td>&nbsp;</td></tr>
<tr><td>Monday 28 December</td><td>Monday 28 December</td></tr>
<tr><td>Friday 1 January</td><td>Saturday 2 January</td></tr>
<tr><td>Monday 4 January</td><td>Normal collections resume</td></tr>
</tbody></table>
"""
REVISED = {
    date(2026, 12, 25): date(2026, 12, 24),
    date(2027, 1, 1): date(2027, 1, 2),
}
ROUNDS = json.dumps(
    "<strong>Recycling</strong> is collected <span>WEEKLY</span> on\r\n\tFriday.<br>"
    "<strong>Refuse</strong> is collected <span>FORTNIGHTLY</span> on\r\n\tFriday.\r\n"
    "Your next collection date is\r\n\t25/12/2026.\r\n<br>"
)


@pytest.mark.parametrize("today", [date(2026, 12, 22), date(2027, 1, 3)])
def test_parse_revised_days(today):
    assert lew._parse_revised_days(TABLE, today) == REVISED


@pytest.mark.parametrize("today", [date(2025, 12, 20), date(2026, 12, 22)])
def test_previous_years_table_keeps_its_own_dates(today):
    # Reduced from the council's Christmas 2025 news article, which uses the same
    # headings but wraps every cell's text in <p>, and moves some days by two.
    page = """
    <table><tbody>
    <tr><td><p><strong>Normal collection day</strong></p></td>
    <td><p><strong>Revised collection day</strong></p></td></tr>
    <tr><td><p>Wednesday 24 December</p></td><td><p>Wednesday 24 December</p></td></tr>
    <tr><td><p>Thursday 25 December</p></td><td><p>Saturday 27 December</p></td></tr>
    <tr><td><p>Friday 26 December</p></td><td><p>Sunday 28 December</p></td></tr>
    </tbody></table>
    """
    assert lew._parse_revised_days(page, today) == {
        date(2025, 12, 25): date(2025, 12, 27),
        date(2025, 12, 26): date(2025, 12, 28),
    }


@pytest.mark.parametrize(
    "text",
    [
        "Friday 25 December",
        "Friday, 25th December 2026",
        "Friday\xa025 December (Christmas Day)",
    ],
)
def test_parse_table_date_variants(text):
    assert lew._parse_table_date(text, date(2026, 12, 22)) == date(2026, 12, 25)


@pytest.mark.parametrize("text", ["Normal collections resume", "", "Friday 31 June"])
def test_parse_table_date_rejects_other_text(text):
    assert lew._parse_table_date(text, date(2026, 12, 22)) is None


def test_no_table_means_no_changes():
    page = "<table><tr><td>Friday 25 December</td><td>Closed</td></tr></table>"
    assert lew._parse_revised_days(page, date(2026, 12, 22)) == {}


@pytest.mark.parametrize(
    "scheduled, interval, today, expected",
    [
        # Moved a day earlier
        (date(2026, 12, 25), 7, date(2026, 12, 22), date(2026, 12, 24)),
        (date(2026, 12, 25), 14, date(2026, 12, 24), date(2026, 12, 24)),
        # Already collected early: next one, itself revised for weekly bins
        (date(2026, 12, 25), 7, date(2026, 12, 25), date(2027, 1, 2)),
        (date(2026, 12, 25), 14, date(2026, 12, 25), date(2027, 1, 8)),
        # Moved a day later, and the schedule has already rolled over
        (date(2027, 1, 8), 7, date(2027, 1, 1), date(2027, 1, 2)),
        (date(2027, 1, 8), 7, date(2027, 1, 2), date(2027, 1, 2)),
        (date(2027, 1, 8), 7, date(2027, 1, 3), date(2027, 1, 8)),
        # A fortnightly bin wasn't due on 1 January
        (date(2027, 1, 8), 14, date(2027, 1, 1), date(2027, 1, 8)),
        # Unknown frequency: only a direct match is corrected
        (date(2026, 12, 25), None, date(2026, 12, 22), date(2026, 12, 24)),
        (date(2027, 1, 8), None, date(2027, 1, 1), date(2027, 1, 8)),
        # ... and never to a date that has already passed
        (date(2026, 12, 25), None, date(2026, 12, 25), date(2026, 12, 25)),
    ],
)
def test_apply_revised_days(scheduled, interval, today, expected):
    assert lew._apply_revised_days(scheduled, interval, REVISED, today) == expected


def _run(**page):
    session = MagicMock()
    session.post.return_value.text = ROUNDS
    with patch.object(lew, "build_retry_session", return_value=session), patch.object(
        lew.requests, "get", **page
    ):
        return lew.CouncilClass().parse_data("", uprn="1")


def _bins(collection_date):
    return {
        "bins": [
            {"type": "Recycling", "collectionDate": collection_date},
            {"type": "Refuse", "collectionDate": collection_date},
        ]
    }


def test_parse_data_uses_revised_days(freezer):
    freezer.move_to("2026-12-22 10:00:00")
    assert _run(return_value=MagicMock(text=TABLE)) == _bins("24/12/2026")


def test_parse_data_survives_unreadable_page(freezer, caplog):
    freezer.move_to("2026-12-22 10:00:00")
    assert _run(side_effect=requests.ConnectionError("blocked")) == _bins("25/12/2026")
    assert "revised collection days: blocked" in caplog.text


def test_parse_data_skips_holiday_lookup_when_api_is_slow(freezer, caplog):
    freezer.move_to("2026-12-22 10:00:00")
    session = MagicMock()

    def slow_post(*args, **kwargs):
        freezer.tick(lew.HOLIDAY_LOOKUP_CUTOFF_SECONDS + 1)
        return MagicMock(text=ROUNDS)

    session.post.side_effect = slow_post
    with patch.object(lew, "build_retry_session", return_value=session), patch.object(
        lew.requests, "get"
    ) as get:
        assert lew.CouncilClass().parse_data("", uprn="1") == _bins("25/12/2026")
    get.assert_not_called()
    assert "too slow" in caplog.text
