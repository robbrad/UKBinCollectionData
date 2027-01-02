"""Unit tests for the bin day service South Oxfordshire and Vale of White Horse share.

The service publishes the current fortnight rather than the next occurrence of each
bin, so a past date is rolled forward by 14 days - except into a week when the council
collects on a different day, which only the service knows.
"""

from datetime import datetime as real_datetime
from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    SouthOxfordshireCouncil,
    ValeofWhiteHorseCouncil,
)

MODULE_PATH = "uk_bin_collection.uk_bin_collection.south_and_vale"
REFUSE = ["Non-recyclable refuse waste", "Food waste", "Small electricals"]
RECYCLING = ["Recycling", "Food waste", "Textiles/Clothes", "Batteries"]


def day(collection_date: str, collected: list, suspended: tuple = ()) -> dict:
    bins = [{"allow_collection": "Y", "bin_type": name} for name in collected]
    bins += [{"allow_collection": "N", "bin_type": name} for name in suspended]
    return {"day": [{"collection_date": collection_date, "bins": bins}]}


def parse(council, weeks: list, now: real_datetime) -> list:
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    with patch(f"{MODULE_PATH}.requests.get") as get, patch(
        f"{MODULE_PATH}.datetime", FrozenDatetime
    ):
        get.return_value.json.return_value = {
            "setMessage": "",
            "setData": {"week": weeks},
        }
        bins = council.CouncilClass().parse_data("", uprn="100120000000")["bins"]
    return [(b["type"], b["collectionDate"]) for b in bins]


def vale(rubbish: str, recycling: str, now: real_datetime) -> list:
    """The two fortnightly bins only, to follow each one's dates on its own."""
    weeks = [
        day(recycling, ["Recycling"]),
        day(rubbish, ["Non-recyclable refuse waste"]),
    ]
    return parse(ValeofWhiteHorseCouncil, weeks, now)


def test_south_oxfordshire_keeps_its_sensor_names():
    weeks = [
        day("02/02/2027", RECYCLING + ["Garden Waste subscribers"]),
        day("09/02/2027", REFUSE + ["Bulky Waste"]),
    ]
    assert parse(SouthOxfordshireCouncil, weeks, real_datetime(2027, 2, 1)) == [
        ("Food bin", "02/02/2027"),
        ("Garden waste bin", "02/02/2027"),
        ("Green bin", "02/02/2027"),
        ("Textiles", "02/02/2027"),
        ("Food bin", "09/02/2027"),
        ("Grey bin", "09/02/2027"),
        ("Small electrical items", "09/02/2027"),
    ]


def test_vale_lists_every_type_but_bulky_waste_which_has_to_be_booked():
    weeks = [
        day("02/02/2027", RECYCLING + ["Garden Waste subscribers"]),
        day("09/02/2027", REFUSE + ["Bulky Waste"]),
    ]
    assert parse(ValeofWhiteHorseCouncil, weeks, real_datetime(2027, 2, 1)) == [
        ("Batteries", "02/02/2027"),
        ("Food waste", "02/02/2027"),
        ("Garden waste", "02/02/2027"),
        ("Recycling", "02/02/2027"),
        ("Textiles", "02/02/2027"),
        ("Food waste", "09/02/2027"),
        ("Rubbish", "09/02/2027"),
        ("Small electricals", "09/02/2027"),
    ]


def test_suspended_garden_waste_is_left_out():
    weeks = [day("02/02/2027", ["Recycling"], ("Garden Waste subscribers",))]
    assert parse(SouthOxfordshireCouncil, weeks, real_datetime(2027, 2, 1)) == [
        ("Green bin", "02/02/2027")
    ]


def test_weekly_food_waste_is_not_rolled_past_its_next_date():
    weeks = [day("02/02/2027", RECYCLING), day("09/02/2027", REFUSE)]
    bins = parse(SouthOxfordshireCouncil, weeks, real_datetime(2027, 2, 4))
    assert [when for name, when in bins if name == "Food bin"] == ["09/02/2027"]
    assert ("Green bin", "16/02/2027") in bins


def test_unknown_uprn_says_so():
    with pytest.raises(ValueError, match="no bin days for UPRN 100120000000"):
        parse(ValeofWhiteHorseCouncil, [], real_datetime(2027, 2, 1))


def test_a_bin_collected_earlier_this_fortnight_rolls_forward_14_days():
    assert vale("03/08/2026", "10/08/2026", real_datetime(2026, 8, 8)) == [
        ("Recycling", "10/08/2026"),
        ("Rubbish", "17/08/2026"),
    ]


def test_no_roll_forward_into_a_bank_holiday_week():
    """31 August 2026 is the late summer bank holiday, so 17 + 14 would be a
    day the council does not collect."""
    assert vale("17/08/2026", "24/08/2026", real_datetime(2026, 8, 22)) == [
        ("Recycling", "24/08/2026")
    ]


def test_a_rescheduled_date_from_the_service_is_returned_as_is():
    assert vale("01/09/2026", "07/09/2026", real_datetime(2026, 8, 30)) == [
        ("Rubbish", "01/09/2026"),
        ("Recycling", "07/09/2026"),
    ]


def test_no_roll_forward_into_the_january_slippage_weeks():
    """21 December + 14 = 4 January 2027, a week with no bank holiday in it, but the
    council's leaflet collects that Monday's bins on Wednesday 6 January."""
    assert vale("21/12/2026", "28/12/2026", real_datetime(2026, 12, 23)) == [
        ("Recycling", "28/12/2026")
    ]


def test_no_roll_forward_into_christmas_week():
    """14 + 14 = 28 December 2026, the observed Boxing Day holiday."""
    assert vale("14/12/2026", "21/12/2026", real_datetime(2026, 12, 19)) == [
        ("Recycling", "21/12/2026")
    ]


def test_roll_forward_through_the_slippage_weeks_to_a_normal_one():
    """4 January rolls to 18 January, the first normal week."""
    assert vale("28/12/2026", "04/01/2027", real_datetime(2027, 1, 9)) == [
        ("Recycling", "18/01/2027")
    ]


def test_roll_forward_through_a_bank_holiday_week_to_a_normal_one():
    """The holiday shifts the collections of its own week and the fortnight then
    resumes as usual."""
    assert vale("17/08/2026", "24/08/2026", real_datetime(2026, 9, 2)) == [
        ("Recycling", "07/09/2026"),
        ("Rubbish", "14/09/2026"),
    ]
