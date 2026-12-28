"""Unit tests for Midlothian's address matching and festive date changes."""

from unittest.mock import MagicMock, patch

import pytest
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils import MidlothianCouncil

ADDRESSES = {
    "1": {"display": "5 Example Road, Dalkeith"},
    "2": {"display": "52 Example Road, Dalkeith"},
    "3": {"display": "52A Example Road, Dalkeith"},
    "4": {"display": "Flat 5, 9 Example Road, Dalkeith"},
}
COLLECTIONS = {
    "0": {"Service": "Residual Collection Service", "Date": "25/12/2026 00:00:00"},
    "1": {"Service": "Glass Collection Service", "Date": "25/12/2026 00:00:00"},
    "2": {"Service": "Recycling Collection Service", "Date": "30/12/2026 00:00:00"},
}


def run(**kwargs):
    session = MagicMock()
    session.get.return_value.json.return_value = {"auth-session": "sid"}
    council = MidlothianCouncil.CouncilClass()
    lookups = MagicMock(
        side_effect=lambda _s, _sid, lookup_id, _values: (
            ADDRESSES if lookup_id == MidlothianCouncil.ADDRESS_LOOKUP else COLLECTIONS
        )
    )
    with patch.object(
        MidlothianCouncil, "AchieveFormsSession", return_value=session
    ), patch.object(MidlothianCouncil, "check_postcode"), patch.object(
        council, "run_lookup", lookups
    ), freeze_time(
        "2026-12-20"
    ):
        result = council.parse_data("", postcode="EH1 1AA", **kwargs)
    return result, lookups.call_args.args[3]


@pytest.mark.parametrize("paon, uprn", [("5", "1"), ("52", "2"), ("52A", "3")])
def test_house_number_matches_only_itself(paon, uprn):
    _, values = run(paon=paon)

    assert values["uprn"] == uprn


def test_number_is_not_matched_mid_address():
    with pytest.raises(ValueError, match="No address"):
        run(paon="9")


def test_festive_changes_move_listed_bins_and_drop_unlisted_ones():
    result, _ = run(uprn="1")

    assert result["bins"] == [
        {"type": "General waste", "collectionDate": "27/12/2026"},
        {"type": "Recycling", "collectionDate": "30/12/2026"},
    ]
