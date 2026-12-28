"""Unit tests for Edinburgh's live-calendar lookup.

The addresses are invented; the page shape and field formats follow the live
calendar as seen on 2026-12-26.
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import EdinburghCityCouncil as edin

ADDRESSES = [
    {"id": 1, "UPRN": 101.0, "Premises": "1 EXAMPLE TERRACE, EDINBURGH, EH1 1AA"},
    {"id": 2, "UPRN": 110.0, "Premises": "10 EXAMPLE TERRACE, EDINBURGH, EH1 1AA"},
    {"id": 3, "UPRN": 121.0, "Premises": "1F1 12, EXAMPLE TERRACE, EDINBURGH, EH1 1AA"},
    {"id": 4, "UPRN": 122.0, "Premises": "1F2 12, EXAMPLE TERRACE, EDINBURGH, EH1 1AA"},
]
EVENTS = [
    {"Subject": "Glass", "StartTime": "2020-01-06T00:00:00", "Tags": ["done"]},
    {"Subject": "Glass", "StartTime": "2999-01-04T00:00:00", "Tags": []},
    {"Subject": "Mixed recycling", "StartTime": "2998-12-28T00:00:00", "Tags": []},
    {"Subject": "Mixed recycling", "StartTime": "2998-12-28T00:00:00", "Tags": []},
]


def page(*datasets):
    scripts = "".join(
        f"<script>x({{dataSource: ejs.data.DataUtil.parse.isJson({json.dumps(d)})}})</script>"
        for d in datasets
    )
    return MagicMock(
        text=f'<input name="__RequestVerificationToken" value="tok">{scripts}'
    )


@pytest.fixture
def session():
    with patch.object(edin.requests, "Session") as factory, patch.object(
        edin, "check_postcode"
    ):
        fake = factory.return_value
        fake.get.return_value = page([])
        fake.post.side_effect = [page(ADDRESSES, []), page(ADDRESSES, EVENTS)]
        yield fake


EXPECTED = {
    "bins": [
        {"type": "Mixed recycling", "collectionDate": "28/12/2998"},
        {"type": "Glass", "collectionDate": "04/01/2999"},
    ]
}


def test_uprn_uses_live_calendar(session):
    result = edin.CouncilClass().parse_data("", postcode="EH1 1AA", uprn="000110")
    assert result == EXPECTED
    assert session.post.call_args.kwargs["data"]["SelectedPremises"] == "110"


def test_street_without_calendar_code_falls_back_to_live_calendar(session):
    with patch.object(
        edin, "_resolve_street", return_value="Example Terrace"
    ), patch.object(
        edin, "_get_best_url", return_value="https://example.test"
    ), patch.object(
        edin, "_get_calendar_code", return_value=None
    ):
        result = edin.CouncilClass().parse_data("", postcode="EH1 1AA", paon="1")
    assert result == EXPECTED
    assert session.post.call_args.kwargs["data"]["SelectedPremises"] == "101"


@pytest.mark.parametrize(
    "uprn, paon",
    [("999", None), ("nonsense", None), (None, "12"), (None, "7"), (None, None)],
)
def test_unclear_address_is_an_error(uprn, paon):
    with pytest.raises(ValueError):
        edin._select_premises(ADDRESSES, uprn, paon)


def test_a_christmas_tree_alone_does_not_hide_the_street_rounds():
    """Communal-bin homes only have their tree on the live calendar."""
    tree_only = {"bins": [{"type": "Xmas Tree", "collectionDate": "06/01/2999"}]}
    with patch.object(edin, "check_postcode"), patch.object(
        edin, "_get_live_bins", return_value=tree_only
    ), patch.object(edin, "_resolve_street", return_value="Example Road"), patch.object(
        edin, "_get_three_bins", side_effect=RuntimeError("directory used")
    ):
        with pytest.raises(RuntimeError, match="directory used"):
            edin.CouncilClass().parse_data("", postcode="EH1 1AA", uprn="1", paon="1")
