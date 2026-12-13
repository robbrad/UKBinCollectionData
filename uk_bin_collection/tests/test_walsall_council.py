"""Unit tests for Walsall's two-step page parsers (bin list, then per-bin dates)."""

from uk_bin_collection.uk_bin_collection.councils.WalsallCouncil import (
    parse_bin_links,
    parse_collection_dates,
)

BIN_LIST_HTML = """
<table><tr><td><a class="select-bin"
 href="/BinCollections/Details?roundname=C10%20THU%20RA&amp;bintype=green%20bin%20%28recycling%29">
 See green bin (recycling) dates</a></td></tr>
<tr><td><a class="select-bin"
 href="/BinCollections/Details?roundname=C10%20THU%20DA&amp;bintype=grey%20bin%20%28general%20waste%29">
 See grey bin (general waste) dates</a></td></tr></table>
"""

DETAILS_HTML = """
<table><tr><th>Day</th><th>Collection Date</th></tr>
<tr><td>Thursday</td><td>10/12/2026</td></tr>
<tr><td>Thursday</td><td>24/12/2026</td></tr></table>
"""


def test_bin_links_give_colour_and_path():
    assert parse_bin_links(BIN_LIST_HTML) == [
        (
            "Green",
            "/BinCollections/Details?roundname=C10%20THU%20RA&bintype=green%20bin%20%28recycling%29",
        ),
        (
            "Grey",
            "/BinCollections/Details?roundname=C10%20THU%20DA&bintype=grey%20bin%20%28general%20waste%29",
        ),
    ]


def test_challenge_page_has_no_bin_links():
    assert parse_bin_links("<html><title>Azure WAF</title></html>") == []


def test_collection_dates_skip_header_row():
    assert parse_collection_dates(DETAILS_HTML) == ["10/12/2026", "24/12/2026"]
