from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import RoyalBoroughofGreenwich

HOLIDAY_ROWS = [
    ("Thursday 24 December", "No change"),
    ("Friday 25 December", "Tuesday 29 December"),
    ("Monday 28 December", "Wednesday 30 December"),
    ("Friday 1 January", "Monday 4 January"),
    ("Monday 4 January", "Tuesday 5 January"),
    ("Monday 11 January", "No change"),
]


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 26, tzinfo=tz)


def _holiday_page(holiday_rows):
    rows = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in holiday_rows
    )
    return (
        '<table class="tablesaw tablesaw-stack"><thead><tr><th>Usual</th>'
        f"<th>Revised</th></tr></thead><tbody>{rows}</tbody></table>"
    )


def _green_dates(holiday_rows):
    def fake_get(url, **kwargs):
        response = MagicMock()
        if "bank-holiday-collection-dates" in url:
            response.text = _holiday_page(holiday_rows)
        else:
            response.json.return_value = ["1 Test Road, London"]
        return response

    address_response = MagicMock()
    address_response.json.return_value = {"Day": "Monday", "Frequency": "Week A"}

    with patch.object(RoyalBoroughofGreenwich, "check_postcode"), patch.object(
        RoyalBoroughofGreenwich, "datetime", FixedDatetime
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
