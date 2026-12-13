"""Unit tests for Belfast's results-grid parser.

Belfast answers "Bin Collection information ... is not available" with an empty grid
when it has no data for a UPRN; the scraper used to return an empty list for that.
"""

import pytest
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.councils.BelfastCityCouncil import (
    CouncilClass,
)

GRID_HTML = """<div id="BinDetailsPnl"><div id="binsGrid"><table>
<tr><th>Type</th><th>x</th><th>y</th><th>Next</th></tr>
<tr><td>Grey bin</td><td></td><td></td><td>Mon Dec  7 2026</td></tr>
<tr><td>Blue bin</td><td></td><td></td><td>Tue Dec 15 2026</td></tr>
</table></div></div>"""

NOT_AVAILABLE_HTML = """<div id="BinDetailsPnl"><span id="lblMessage">
Unfortunately the Bin Collection information you have requested is not available.
</span><div id="binsGrid"><div></div></div></div>"""


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def test_grid_rows_become_bins():
    bins = CouncilClass.parse_bins_grid(_soup(GRID_HTML), "1", "BT1 1AA")
    assert bins == [
        {"type": "Grey bin", "collectionDate": "07/12/2026"},
        {"type": "Blue bin", "collectionDate": "15/12/2026"},
    ]


def test_council_not_available_message_raises_value_error():
    with pytest.raises(ValueError, match="information you have requested is not"):
        CouncilClass.parse_bins_grid(_soup(NOT_AVAILABLE_HTML), "1", "BT1 1AA")


def test_missing_grid_raises_value_error():
    with pytest.raises(ValueError, match="no results grid"):
        CouncilClass.parse_bins_grid(_soup("<html></html>"), "1", "BT1 1AA")
