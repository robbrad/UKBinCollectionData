from datetime import datetime as real_datetime
from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import GuernseyCouncil

ADDRESSES = """<ul>
<li><a href="/view/aaa/">10 Havelet, St. Peter Port. GY1 1BB</a></li>
<li><a href="/view/bbb/">1 Havelet, St. Peter Port. GY1 1BB</a></li>
</ul>"""
CALENDAR = """<table><tr>
<td><abbr title="Tuesday 29th December">29</abbr><img title="Residual waste"></td>
<td><abbr title="Thursday 31st December">31</abbr><img title="Food"></td>
<td><abbr title="Friday 1st January 2027">1</abbr><img title="Glass"><img title="Food"></td>
<td><abbr title="Saturday 2nd January 2027">2</abbr></td>
</tr></table>"""


def parse(html=ADDRESSES, **kwargs):
    class FrozenDatetime(real_datetime):
        @classmethod
        def now(cls, tz=None):
            return real_datetime(2026, 12, 31, 9)

    search = MagicMock()
    search.json.return_value = {"html": html}
    with patch.object(GuernseyCouncil.requests, "Session") as session, patch.object(
        GuernseyCouncil, "datetime", FrozenDatetime
    ):
        get = session.return_value.get
        get.side_effect = [search, MagicMock(text=CALENDAR)]
        result = GuernseyCouncil.CouncilClass().parse_data("", **kwargs)
    return result["bins"], [call.args[0] for call in get.call_args_list]


def test_reads_the_calendar_for_the_one_matching_address():
    bins, urls = parse(postcode="gy11bb", paon="1")
    assert urls == [
        "https://guernsey.isl-fusion.com/address/GY1%201BB",
        "https://guernsey.isl-fusion.com/view/bbb/",
    ]
    assert bins == [
        {"type": "Food", "collectionDate": "31/12/2026"},
        {"type": "Food", "collectionDate": "01/01/2027"},
        {"type": "Glass", "collectionDate": "01/01/2027"},
    ]


@pytest.mark.parametrize(
    "html, details, message",
    [
        (ADDRESSES, {"postcode": "SW1A 1AA", "paon": "1"}, "not a Guernsey postcode"),
        ("<ul></ul>", {"postcode": "GY1 1BB", "paon": "1"}, "No addresses were found"),
        (ADDRESSES, {"postcode": "GY1 1BB", "paon": "2"}, "No address starting with"),
    ],
)
def test_unusable_details_say_why(html, details, message):
    with pytest.raises(ValueError, match=message):
        parse(html, **details)
