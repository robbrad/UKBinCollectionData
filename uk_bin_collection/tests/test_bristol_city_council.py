"""Offline tests for Bristol's collection day finder, which replaced its old service."""

from datetime import datetime as real_datetime
from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection import common
from uk_bin_collection.uk_bin_collection.councils import BristolCityCouncil as module

START_PAGE = '<form><input name="_csrf" type="hidden" value="the-token"/></form>'


class FrozenDatetime(real_datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 29, 12)


def collections_page(*containers: tuple[str, str]) -> str:
    blocks = "".join(f"""<div id="bin{i}">
        <h2><span id="bin{i}ContainerName">{name}</span></h2>
        <p>Last collection:<span id="bin{i}LastCollectionDate">Monday 14 December</span></p>
        <p>Next collection:<span id="bin{i}NextCollectionDate">{date}</span></p>
        </div>""" for i, (name, date) in enumerate(containers))
    return (
        '<div id="yourSelectedAddressCopy"><h4>1 Example Road</h4></div>'
        f'<div id="christmasTree"></div><div id="containers">{blocks}</div>'
    )


def run(page: str, uprn: str = "116638"):
    session = Mock(headers={})
    session.get.return_value = Mock(text=START_PAGE)
    session.post.return_value = Mock(text=page)
    with patch.object(module.requests, "Session", return_value=session), patch.object(
        common, "datetime", FrozenDatetime
    ):
        result = module.CouncilClass().parse_data("", uprn=uprn)
    return result["bins"], session


def test_the_uprn_alone_is_sent_padded_with_the_session_token():
    _, session = run(collections_page(("Black recycling box", "Monday 4 January")))

    assert session.post.call_args.kwargs["data"] == {
        "_csrf": "the-token",
        "gazId": "UPRN000000116638",
        "postcode": "",
    }


def test_only_the_lookup_is_retried_and_all_tries_fit_in_home_assistants_minute():
    _, session = run(collections_page(("Black recycling box", "Monday 4 January")))

    url, adapter = session.mount.call_args.args
    retries = adapter.max_retries
    assert module.FINDER_URL.startswith(url)
    assert retries.is_retry("POST", 500)
    assert not retries.is_retry("GET", 500)
    timeout = session.post.call_args.kwargs["timeout"]
    assert timeout == session.get.call_args.kwargs["timeout"]
    start_page, lookups = 1, 1 + retries.total
    assert timeout * (start_page + lookups) < 60


def test_dates_get_the_right_year_and_are_sorted():
    bins, _ = run(
        collections_page(
            ("Black wheelie bin (180 litres)", "Monday 4 January"),
            ("Black recycling box", "Wednesday 30 December"),
        )
    )

    assert bins == [
        {"type": "45L Black Recycling Box", "collectionDate": "30/12/2026"},
        {"type": "180L General Waste", "collectionDate": "04/01/2027"},
    ]


def test_garden_waste_without_a_date_does_not_stop_the_other_bins():
    bins, _ = run(
        collections_page(
            ("Green garden waste bin", "Not available"),
            ("Blue recycling bag", "Monday 4 January"),
        )
    )

    assert [b["type"] for b in bins] == ["90L Blue Bag"]


@pytest.mark.parametrize(
    "finder_name, old_name",
    [
        ("Black wheelie bin (180 litres)", "180L General Waste"),
        ("Black wheelie bin (240 litres)", "240L General Waste"),
        ("Black recycling box", "45L Black Recycling Box"),
        ("Green recycling box", "55L Green Recycling Box"),
        ("Blue recycling bag", "90L Blue Bag"),
        ("Red recycling bag", "90L Red Bag"),
        ("Brown food waste bin", "23L Food Waste Bin"),
        ("Green garden waste bin", "240L Garden Waste Bin"),
        ("Food waste bin (140 litres)", "140L Food Waste Bin"),
        ("General waste bin (1100 litres)", "1100L General Waste"),
        ("Cardboard recycling bin (1100 litres)", "1100L Recycling Card"),
        ("Mixed glass recycling bin (240 litres)", "240L Recycling Mixed Glass"),
        ("Paper recycling bin (240 litres)", "240L Recycling Paper"),
        (
            "Cans, foil and plastic recycling bin (360 litres)",
            "360L Recycling Plastic/Cans",
        ),
        ("A new kind of bin (90 litres)", "A new kind of bin (90 litres)"),
    ],
)
def test_bins_keep_the_names_existing_sensors_have(finder_name, old_name):
    assert module.bin_name(finder_name) == old_name


def test_an_address_without_collections_is_an_error():
    with pytest.raises(ValueError, match="no collections for UPRN 999"):
        run("<h1>Sorry, we can't find that page</h1>", uprn="999")
