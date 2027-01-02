from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import RoyalBoroughofGreenwich

HOLIDAY_ROWS = [
    ("Thursday 24 December", "No change"),
    ("Friday 25 December", "Tuesday 29 December"),
    ("Monday 28 December", "Wednesday 30 December"),
    ("Wednesday 30 December", "Saturday 2 January"),
    ("Thursday 31 December", "Sunday 3 January"),
    ("Friday 1 January", "Monday 4 January"),
    ("Monday 4 January", "Tuesday 5 January"),
    ("Thursday 7 January", "Friday 8 January"),
    ("Monday 11 January", "No change"),
]


def _fixed_datetime(year, month, day):
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(year, month, day, tzinfo=tz)

    return FixedDatetime


def _holiday_page(holiday_rows):
    rows = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in holiday_rows
    )
    return (
        '<table class="tablesaw tablesaw-stack"><thead><tr><th>Usual</th>'
        f"<th>Revised</th></tr></thead><tbody>{rows}</tbody></table>"
    )


def _green_dates(holiday_rows, today=(2026, 12, 26), collection_day="Monday"):
    def fake_get(url, **kwargs):
        response = MagicMock()
        if "bank-holiday-collection-dates" in url:
            response.text = _holiday_page(holiday_rows)
        else:
            response.json.return_value = ["1 Test Road, London"]
        return response

    address_response = MagicMock()
    address_response.json.return_value = {
        "Day": collection_day,
        "Frequency": "Week A",
    }

    with patch.object(RoyalBoroughofGreenwich, "check_postcode"), patch.object(
        RoyalBoroughofGreenwich, "datetime", _fixed_datetime(*today)
    ), patch.object(
        RoyalBoroughofGreenwich.requests, "get", side_effect=fake_get
    ), patch.object(
        RoyalBoroughofGreenwich.requests, "post", return_value=address_response
    ):
        result = RoyalBoroughofGreenwich.CouncilClass().parse_data(
            "", postcode="SE10 8EW", paon="1"
        )

    return [b["collectionDate"] for b in result["bins"] if b["type"] == "Green Bin"]


def _assert_revised_dates_applied(green_dates):
    assert "28/12/2026" not in green_dates
    assert "30/12/2026" in green_dates
    assert "04/01/2027" not in green_dates
    assert "05/01/2027" in green_dates
    assert "11/01/2027" in green_dates


def test_no_change_rows_do_not_discard_revised_dates(caplog):
    """A "No change" row is expected, so it is skipped without a warning."""
    _assert_revised_dates_applied(_green_dates(HOLIDAY_ROWS))
    assert not caplog.records


@pytest.mark.parametrize(
    "bad_row",
    [
        ("Friday 25 December", "To be confirmed"),
        ("Christmas Day", "Tuesday 29 December"),
        ("Collections resume on 11 January",),
        (),
    ],
)
def test_unreadable_row_does_not_discard_revised_dates(bad_row, caplog):
    """An unreadable row is logged and skipped, wherever it is in the table."""
    rows = HOLIDAY_ROWS[:3] + [bad_row] + HOLIDAY_ROWS[3:]
    _assert_revised_dates_applied(_green_dates([bad_row] + rows))
    assert "Skipping unreadable bank holiday row" in caplog.text


@pytest.mark.parametrize(
    "today",
    [(2026, 12, 26), (2026, 12, 31), (2027, 1, 1), (2027, 1, 2), (2027, 8, 1)],
)
def test_revised_dates_get_the_right_year_around_new_year(today, caplog):
    """The table has no years, so December rows must stay in 2026 after New Year."""
    dates = _green_dates(HOLIDAY_ROWS, today=today, collection_day="Thursday")

    assert "31/12/2026" not in dates
    assert "03/01/2027" in dates
    assert "07/01/2027" not in dates
    assert "08/01/2027" in dates
    # 30 December 2027 is a Thursday, so the Wednesday 30 December row is not for it
    assert "02/01/2027" not in dates
    if today[0] == 2027:
        assert "30/12/2027" in dates
    assert not caplog.records


def test_weekday_that_fits_no_nearby_year_is_skipped(caplog):
    """A row whose weekday and date disagree is logged, not put in a wrong year."""
    dates = _green_dates(
        [("Monday 31 December", "Sunday 3 January")] + HOLIDAY_ROWS,
        today=(2027, 1, 2),
        collection_day="Thursday",
    )
    assert "03/01/2027" in dates
    assert "Skipping unreadable bank holiday row" in caplog.text
