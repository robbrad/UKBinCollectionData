"""Offline tests for the year given to Hart's collection dates, which have none."""

from datetime import datetime as real_datetime
from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import HartDistrictCouncil as module


class FrozenDatetime(real_datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 29, 9, 30)


@pytest.mark.parametrize(
    "listed, expected",
    [
        ("29 December", "29/12/2026"),  # today
        ("30 December", "30/12/2026"),
        ("5 January", "05/01/2027"),
    ],
)
def test_collection_dates_get_the_right_year(listed, expected):
    row = (
        '<tr><td class="bin-service">Refuse & Food</td>'
        f'<td class="bin-service-date">{listed}</td></tr>'
    )
    response = Mock()
    response.json.return_value = [{"data": f"<table>{row}</table>"}]
    with patch.object(module.requests, "get", return_value=response), patch.object(
        module, "datetime", FrozenDatetime
    ):
        result = module.CouncilClass().parse_data("", uprn="100062349291")
    assert result["bins"] == [
        {"type": "Refuse", "collectionDate": expected},
        {"type": "Food", "collectionDate": expected},
    ]
