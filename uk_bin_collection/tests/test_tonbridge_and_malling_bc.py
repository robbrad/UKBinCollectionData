"""Unit tests for Tonbridge and Malling year-rollover date parsing."""

from datetime import datetime as real_datetime
from types import SimpleNamespace

import pytest

from uk_bin_collection.uk_bin_collection import common
from uk_bin_collection.uk_bin_collection.councils import (
    TonbridgeAndMallingBC as tmbc_module,
)

YEAR_END_HTML = """
<table class="data-table waste-collections-table">
  <tbody>
    <tr>
      <td>Thu 31 December</td>
      <td><div class="collections"><p>Food waste</p><p>Black domestic waste</p></div></td>
    </tr>
    <tr>
      <td>Wed 06 January</td>
      <td><div class="collections"><p>Brown garden waste</p></div></td>
    </tr>
    <tr>
      <td>Thu 07 January</td>
      <td><div class="collections"><p>Green recycling</p></div></td>
    </tr>
    <tr>
      <td>Wed 13 January</td>
      <td><div class="collections"><p>Black domestic waste</p></div></td>
    </tr>
    <tr>
      <td>Mon 18 January</td>
      <td><div class="collections"><p>Brown garden waste</p></div></td>
    </tr>
    <tr>
      <td>Tue 19 January</td>
      <td><div class="collections"><p>Green recycling</p></div></td>
    </tr>
  </tbody>
</table>
"""

LEAP_DAY_HTML = """
<table class="data-table waste-collections-table">
  <tbody>
    <tr>
      <td>Tue 29 February</td>
      <td><div class="collections"><p>Food waste</p></div></td>
    </tr>
  </tbody>
</table>
"""

MID_YEAR_HTML = """
<table class="data-table waste-collections-table">
  <tbody>
    <tr>
      <td>Thu 18 June</td>
      <td><div class="collections"><p>Green recycling</p></div></td>
    </tr>
  </tbody>
</table>
"""


def _freeze_common_now(monkeypatch, frozen: real_datetime) -> None:
    class FrozenDateTime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return frozen

    monkeypatch.setattr(common, "datetime", FrozenDateTime)


def _parse_html(monkeypatch, html: str) -> dict:
    # It looks the postcode up online
    monkeypatch.setattr(tmbc_module, "check_postcode", lambda _postcode: True)
    monkeypatch.setattr(
        tmbc_module.requests,
        "post",
        lambda *_args, **_kwargs: SimpleNamespace(text=html),
    )
    return tmbc_module.CouncilClass().parse_data(
        "", uprn="100061234567", postcode="TN9 1AA"
    )


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (
            real_datetime(2026, 12, 29),  # ISO week 53
            [
                {"type": "Food waste", "collectionDate": "31/12/2026"},
                {"type": "Black domestic waste", "collectionDate": "31/12/2026"},
                {"type": "Brown garden waste", "collectionDate": "06/01/2027"},
                {"type": "Green recycling", "collectionDate": "07/01/2027"},
                {"type": "Black domestic waste", "collectionDate": "13/01/2027"},
                {"type": "Brown garden waste", "collectionDate": "18/01/2027"},
                {"type": "Green recycling", "collectionDate": "19/01/2027"},
            ],
        ),
        (
            real_datetime(2025, 12, 27),  # ISO week 52
            [
                {"type": "Food waste", "collectionDate": "31/12/2025"},
                {"type": "Black domestic waste", "collectionDate": "31/12/2025"},
                {"type": "Brown garden waste", "collectionDate": "06/01/2026"},
                {"type": "Green recycling", "collectionDate": "07/01/2026"},
                {"type": "Black domestic waste", "collectionDate": "13/01/2026"},
                {"type": "Brown garden waste", "collectionDate": "18/01/2026"},
                {"type": "Green recycling", "collectionDate": "19/01/2026"},
            ],
        ),
    ],
)
def test_year_end_dates_resolve_per_row_in_iso_week_52_and_53(
    monkeypatch, today, expected
):
    _freeze_common_now(monkeypatch, today)
    assert _parse_html(monkeypatch, YEAR_END_HTML) == {"bins": expected}


def test_mid_year_date_keeps_current_year(monkeypatch):
    _freeze_common_now(monkeypatch, real_datetime(2026, 6, 15))
    assert _parse_html(monkeypatch, MID_YEAR_HTML) == {
        "bins": [{"type": "Green recycling", "collectionDate": "18/06/2026"}]
    }


def test_leap_day_parses_and_resolves_to_leap_year(monkeypatch):
    _freeze_common_now(monkeypatch, real_datetime(2028, 2, 20))
    assert _parse_html(monkeypatch, LEAP_DAY_HTML) == {
        "bins": [{"type": "Food waste", "collectionDate": "29/02/2028"}]
    }
