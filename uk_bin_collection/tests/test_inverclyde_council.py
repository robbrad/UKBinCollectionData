from datetime import datetime as real_datetime
from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import InverclydeCouncil

BLUE = '<img src="img/refuse/blue.jpg" alt="Image of a black bin" />'
BLACK_AND_FOOD = '<img src="img/refuse/black.jpg" /><img src="img/refuse/food.jpg" />'
RECYCLING_FIRST = ("Wednesday 6th January 2027", BLUE, BLACK_AND_FOOD)
RUBBISH_FIRST = ("Wednesday 6th January 2027", BLACK_AND_FOOD, BLUE)


class Council:
    """The council's map: addresses, each with its bin days, at x = its position."""

    def __init__(self, addresses: dict, distance: int = 1):
        self.addresses = addresses
        self.distance = distance

    def call(self, service, payload):
        if service.endswith("GetResults"):
            rows = [
                {
                    "Columns": [
                        {"Name": "RESULTS", "Value": address},
                        {"Name": "E", "Value": x},
                        {"Name": "N", "Value": 0},
                    ]
                }
                for x, address in enumerate(self.addresses)
                if payload["filter"].lower() in address.lower()
            ]
            return [{"Data": rows or None}]
        first, top, bottom = list(self.addresses.values())[int(payload["x"])]
        details = {
            "top_bin_date2": first,
            "top_bin_graphic": top,
            "bottom_bin_date2": first and "Wednesday 13th January 2027",
            "bottom_bin_graphic": bottom,
        }
        attributes = [{"Name": k, "Value": v} for k, v in details.items()]
        item = {"Distance": self.distance, "Attributes": attributes}
        return {"FMNResults": [{"Items": [item]}]}


def parse(council, postcode, paon):
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return real_datetime(2026, 12, 31)

    with patch.object(InverclydeCouncil, "call", council.call), patch.object(
        InverclydeCouncil, "check_postcode"
    ), patch.object(InverclydeCouncil, "datetime", FrozenDatetime):
        bins = InverclydeCouncil.CouncilClass().parse_data(
            "", postcode=postcode, paon=paon
        )["bins"]
    return [(b["type"], b["collectionDate"]) for b in bins]


STREET = Council(
    {
        "1 Mill Road\r\nGREENOCK\r\nPA16 0QF": RECYCLING_FIRST,
        "11 Mill Road\r\nGREENOCK\r\nPA16 0QF": RUBBISH_FIRST,
        "FLAT 2\r\n29 Mill Road\r\nGREENOCK\r\nPA16 0QF": RUBBISH_FIRST,
    }
)


@pytest.mark.parametrize("paon", ["1", "1 Mill Road", "1 mill road, Greenock"])
@pytest.mark.parametrize("postcode", ["PA16 0QF", "pa160qf"])
def test_dates_and_bins_come_from_the_map(paon, postcode):
    assert parse(STREET, postcode, paon) == [
        ("Blue Recycling Bin", "06/01/2027"),
        ("Black General Waste Bin", "13/01/2027"),
        ("Green Food Waste Caddy", "13/01/2027"),
    ]


def test_a_house_number_finds_the_flats_in_the_building():
    assert parse(STREET, "PA16 0QF", "29")[0][0] == "Black General Waste Bin"


def test_setups_with_only_a_street_name_still_work():
    same = Council({k: RECYCLING_FIRST for k in STREET.addresses})
    assert parse(same, "PA16 0QF", "Mill Road")[0][0] == "Blue Recycling Bin"
    assert parse(same, "PA16 9ZZ", "Mill Road")[0][0] == "Blue Recycling Bin"


def test_a_street_with_two_schedules_asks_for_the_house_number():
    with pytest.raises(ValueError, match="different bin days"):
        parse(STREET, "PA16 0QF", "Mill Road")


def test_one_address_in_a_long_street_with_another_schedule_is_noticed():
    street = {f"{n} Mill Road\r\nPA16 0QF": RECYCLING_FIRST for n in range(1, 20)}
    street["2 Mill Road\r\nPA16 0QF"] = RUBBISH_FIRST
    with pytest.raises(ValueError, match="different bin days"):
        parse(Council(street), "PA16 0QF", "Mill Road")


def test_a_very_long_street_asks_for_the_house_number():
    street = {f"{n} Mill Road\r\nPA16 0QF": RECYCLING_FIRST for n in range(1, 62)}
    with pytest.raises(ValueError, match="matches 61 addresses.*house number"):
        parse(Council(street), "PA16 0QF", "Mill Road")


@pytest.mark.parametrize(
    "postcode, paon", [("PA16 0QF", "7"), ("PA14 5DZ", "Mill Road")]
)
def test_an_address_that_is_not_there_says_so(postcode, paon):
    with pytest.raises(ValueError, match="was not found"):
        parse(STREET, postcode, paon)


@pytest.mark.parametrize(
    "council",
    [
        Council({"1 Mill Road\r\nPA16 0QF": ("", BLUE, BLUE)}),
        Council({"1 Mill Road\r\nPA16 0QF": RECYCLING_FIRST}, distance=76),
    ],
    ids=["no dates", "nearest property is another"],
)
def test_no_bin_days_for_the_address_says_so(council):
    with pytest.raises(ValueError, match="no bin days"):
        parse(council, "PA16 0QF", "1")
