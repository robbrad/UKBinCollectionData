"""Unit tests for Cardiff's collection parser and token extraction."""

import pytest

from uk_bin_collection.uk_bin_collection.councils.CardiffCouncil import (
    extract_verification_token,
    parse_collections,
)

REPLY = {
    "collectionWeeks": [
        {
            "week": 1,
            "date": "2026-12-17T00:00:00",
            "bins": [
                {"binId": "140 Residual Bin", "type": "General"},
                {"binId": "25 Food Caddy", "type": "Food"},
            ],
        },
        {"week": 2, "date": "2026-12-24T00:00:00", "bins": [{"type": "Garden"}]},
    ]
}


def test_parses_every_bin_in_every_week():
    assert parse_collections(REPLY)["bins"] == [
        {"type": "General", "collectionDate": "17/12/2026"},
        {"type": "Food", "collectionDate": "17/12/2026"},
        {"type": "Garden", "collectionDate": "24/12/2026"},
    ]


@pytest.mark.parametrize(
    "reply",
    [
        {},
        {"collectionWeeks": []},
        {"collectionWeeks": [{"date": "2026-12-17T00:00:00", "bins": []}]},
    ],
)
def test_empty_reply_raises_instead_of_returning_no_bins(reply):
    with pytest.raises(ValueError):
        parse_collections(reply)


def test_extracts_token_from_form_page():
    html = "<script>window.verificationToken = 'CfDJ8abc-_x';</script>"
    assert extract_verification_token(html) == "CfDJ8abc-_x"


def test_missing_token_raises():
    with pytest.raises(ValueError):
        extract_verification_token("<html></html>")
