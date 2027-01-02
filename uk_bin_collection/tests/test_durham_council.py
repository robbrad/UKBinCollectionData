"""Durham reads the council's calendar service and finds the home in its address list."""

from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import DurhamCouncil

TODAY = datetime.now()

ADDRESSES = """<results>
<searchResults><uprn>111</uprn><formatted_address>12, HIGH STREET, DH99 1AA</formatted_address></searchResults>
<searchResults><uprn>222</uprn><formatted_address>2, HIGH STREET, DH99 1AA</formatted_address></searchResults>
</results>"""


def _job(name, days):
    start = (TODAY + timedelta(days=days)).strftime("%Y-%m-%dT00:00:00")
    return f"<Job><Name>{name}</Name><ScheduledStart>{start}</ScheduledStart></Job>"


def _day(days):
    return (TODAY + timedelta(days=days)).strftime("%d/%m/%Y")


def _run(jobs="", **kwargs):
    """parse_data with the council's answers imitated, and the UPRN it asked for."""
    asked = {}

    def post(url, json, timeout):
        method = json["method"].rsplit(".", 1)[1]
        asked[method] = json["params"]
        response = MagicMock()
        response.json.return_value = {
            "result": ADDRESSES if method == "PostcodeLookup" else f"<Jobs>{jobs}</Jobs>"
        }
        return response

    with patch.object(DurhamCouncil.requests, "post", side_effect=post), patch.object(
        DurhamCouncil, "check_postcode"
    ):
        result = DurhamCouncil.CouncilClass().parse_data("", **kwargs)
    return result["bins"], asked["GetBartecCalendar"]["uprn"]


def test_every_upcoming_date_is_listed_once_with_the_same_names_as_before():
    jobs = (
        _job("Empty Bin Recycling 240L", 14)
        + _job("Empty Bin Refuse 240L", 7)
        + _job("Empty Bin Refuse 240L", 7)
        + _job("Empty Bin Refuse 240L", 21)
        + _job("Empty Bin Refuse 240L", -7)
    )
    bins, _ = _run(jobs, uprn="1")
    assert bins == [
        {"type": "Refuse", "collectionDate": _day(7)},
        {"type": "Recycling", "collectionDate": _day(14)},
        {"type": "Refuse", "collectionDate": _day(21)},
    ]


def test_the_house_number_is_matched_as_a_whole():
    _, uprn = _run(_job("Empty Bin Refuse 240L", 7), postcode="DH99 1AA", paon="2")
    assert uprn == "222"


def test_an_unknown_house_is_an_error():
    with pytest.raises(ValueError, match="No address starting with '1'"):
        _run(postcode="DH99 1AA", paon="1")


def test_nothing_upcoming_is_an_error():
    with pytest.raises(ValueError, match="no upcoming collections"):
        _run(_job("Empty Bin Refuse 240L", -7), uprn="1")
