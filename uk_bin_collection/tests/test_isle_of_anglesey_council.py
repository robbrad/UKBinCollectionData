"""Isle of Anglesey: choosing the house, and rows of the schedule without a date."""

from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection.councils.IsleOfAngleseyCouncil import (
    CouncilClass,
)


def _address(uprn, house):
    return {
        "uprn": uprn,
        "display": f"{house} Example Road, Exampletown",
        "house": house,
        "street": "Example Road",
    }


ADDRESSES = {"100013": _address("100013", "13"), "100003": _address("100003", "3")}
DATED = {"subService": "Recycling", "subDate": "07 January 2027"}
UNDATED = {"subService": "Green Bin", "subDate": ""}


def test_a_house_number_is_matched_as_a_whole():
    council = CouncilClass()
    with patch.object(council, "_run_lookup", return_value=ADDRESSES):
        assert council._get_uprn_from_postcode_and_paon("LL60 6DE", "3") == "100003"
        with pytest.raises(ValueError, match="No address starting with '1'"):
            council._get_uprn_from_postcode_and_paon("LL60 6DE", "1")


def test_a_row_without_a_date_does_not_lose_the_others():
    assert CouncilClass._extract_bin_data({"0": UNDATED, "1": DATED}) == {
        "bins": [{"type": "Recycling", "collectionDate": "07/01/2027"}]
    }


@pytest.mark.parametrize("schedule", [{}, {"0": UNDATED}])
def test_a_schedule_without_dates_is_an_error(schedule):
    with pytest.raises(ValueError, match="No collection data found"):
        CouncilClass._extract_bin_data(schedule)
