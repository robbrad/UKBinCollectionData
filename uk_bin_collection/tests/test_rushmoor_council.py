"""Offline tests for Rushmoor, which files delayed collections under the wrong heading."""

from datetime import datetime as real_datetime
from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import RushmoorCouncil as module

CHRISTMAS = "Christmas and New Year"


def collection(refuse, recycling, garden, food) -> dict:
    """One half of the council's reply, from (date, note) pairs."""
    fields = {
        ("RefuseCollectionBinDate", "RefuseBinExceptionMessage"): refuse,
        ("RecyclingCollectionDate", "RecyclingExceptionMessage"): recycling,
        ("GardenWasteCollectionDate", "GardenWasteExceptionMessage"): garden,
        ("FoodWasteCollectionDate", "FoodWasteExceptionMessage"): food,
    }
    return {
        key: value
        for (date_key, note_key), (date, note) in fields.items()
        for key, value in (
            (date_key, date and f"{date}T00:00:00"),
            (note_key, note),
        )
    }


# The reply in issue #2422, seen on Tuesday 29 December 2026, the usual collection day
NEXT = collection(
    refuse=("2027-01-12", ""),
    recycling=("2027-01-06", CHRISTMAS),
    garden=("2027-01-12", ""),
    food=("2027-01-06", CHRISTMAS),
)
PREVIOUS = collection(
    refuse=("2026-12-30", CHRISTMAS),
    recycling=("2027-01-06", CHRISTMAS),
    garden=("2026-12-30", CHRISTMAS),
    food=("2026-12-30", CHRISTMAS),
)


def parse(reply: dict, today: real_datetime) -> list[tuple[str, str]]:
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return today

    response = Mock()
    response.json.return_value = reply
    with patch.object(module.requests, "get", return_value=response), patch.object(
        module, "datetime", FrozenDatetime
    ):
        bins = module.CouncilClass().parse_data("", uprn="100060000000")["bins"]
    return [(b["type"], b["collectionDate"]) for b in bins]


@pytest.mark.parametrize("day, hour", [(29, 9), (30, 18)])
def test_a_delayed_collection_filed_as_previous_is_kept_until_its_day_ends(day, hour):
    reply = {"NextCollection": NEXT, "PreviousCollection": PREVIOUS}

    assert parse(reply, real_datetime(2026, 12, day, hour)) == [
        ("Green general waste bin (Christmas and New Year)", "30/12/2026"),
        ("Brown garden waste bin (Christmas and New Year)", "30/12/2026"),
        ("Black food waste bin (Christmas and New Year)", "30/12/2026"),
        ("Blue recycling bin (Christmas and New Year)", "06/01/2027"),
        ("Black food waste bin (Christmas and New Year)", "06/01/2027"),
        ("Green general waste bin", "12/01/2027"),
        ("Brown garden waste bin", "12/01/2027"),
    ]


def test_a_previous_collection_that_has_passed_is_left_out():
    reply = {"NextCollection": NEXT, "PreviousCollection": PREVIOUS}

    dates = {date for _, date in parse(reply, real_datetime(2026, 12, 31, 9))}

    assert dates == {"06/01/2027", "12/01/2027"}


@pytest.mark.parametrize("previous", [{}, {"PreviousCollection": None}])
def test_a_service_without_a_date_or_a_reply_without_previous_is_fine(previous):
    nothing = (None, None)
    upcoming = collection(("2027-01-12", ""), nothing, nothing, nothing)

    assert parse(
        {"NextCollection": upcoming, **previous}, real_datetime(2027, 1, 7)
    ) == [("Green general waste bin", "12/01/2027")]


def test_no_collections_is_an_error():
    nothing = (None, None)
    empty = collection(nothing, nothing, nothing, nothing)

    with pytest.raises(ValueError, match="No collections found"):
        parse({"NextCollection": empty}, real_datetime(2027, 1, 7))
