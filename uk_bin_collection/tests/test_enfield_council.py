"""Offline tests for the dates read from Enfield's collection day results."""

from datetime import datetime as real_datetime
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import EnfieldCouncil as module


def frozen_datetime(*now):
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(*now)

    return FrozenDatetime


def run(now: tuple, *dates: str) -> list:
    blocks = "".join(
        f"<div><p>Your next Bin {i} collection is on {date}.</p></div>"
        for i, date in enumerate(dates)
    )
    driver = MagicMock(page_source=f'<div id="FinalResults">{blocks}</div>')
    option = MagicMock(accessible_name="1, Example Road, Enfield")
    with patch.object(module, "create_webdriver", return_value=driver), patch.object(
        module, "check_postcode"
    ), patch.object(
        module, "WebDriverWait"
    ), patch.object(
        module, "Select", return_value=MagicMock(options=[option])
    ), patch.object(
        module.time, "sleep"
    ), patch.object(
        module, "datetime", frozen_datetime(*now)
    ):
        result = module.CouncilClass().parse_data("", paon="1", postcode="EN1 3XA")
    return [b["collectionDate"] for b in result["bins"]]


@pytest.mark.parametrize(
    "now", [(2026, 12, 28, 9), (2027, 1, 2, 9)], ids=["december", "january"]
)
def test_keeps_the_year_the_council_gives(now):
    dates = ["31/12/2026", "05/01/2027"]
    assert run(now, *dates) == dates
