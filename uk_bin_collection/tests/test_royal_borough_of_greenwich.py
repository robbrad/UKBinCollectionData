from datetime import datetime
from unittest.mock import MagicMock, patch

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


def _holiday_page():
    rows = "".join(
        f"<tr><td>{usual}</td><td>{revised}</td></tr>"
        for usual, revised in HOLIDAY_ROWS
    )
    return (
        '<table class="tablesaw tablesaw-stack"><thead><tr><th>Usual</th>'
        f"<th>Revised</th></tr></thead><tbody>{rows}</tbody></table>"
    )


def _fake_get(url, **kwargs):
    response = MagicMock()
    if "bank-holiday-collection-dates" in url:
        response.text = _holiday_page()
    else:
        response.json.return_value = ["1 Test Road, London"]
    return response


def test_no_change_rows_do_not_discard_revised_dates():
    """A "No change" row must not stop the other revised dates being applied."""
    address_response = MagicMock()
    address_response.json.return_value = {"Day": "Monday", "Frequency": "Week A"}

    with patch.object(RoyalBoroughofGreenwich, "check_postcode"), patch.object(
        RoyalBoroughofGreenwich, "datetime", FixedDatetime
    ), patch.object(
        RoyalBoroughofGreenwich.requests, "get", side_effect=_fake_get
    ), patch.object(
        RoyalBoroughofGreenwich.requests, "post", return_value=address_response
    ):
        result = RoyalBoroughofGreenwich.CouncilClass().parse_data(
            "", postcode="SE10 8EW", paon="1"
        )

    green_dates = [
        b["collectionDate"] for b in result["bins"] if b["type"] == "Green Bin"
    ]
    assert "28/12/2026" not in green_dates
    assert "30/12/2026" in green_dates
    assert "04/01/2027" not in green_dates
    assert "05/01/2027" in green_dates
    assert "11/01/2027" in green_dates
