"""Unit tests for the Hammersmith & Fulham results-page parser.

The page used to crash with AttributeError ('NoneType' has no 'find_all') when the
council returned its "No results were found" message instead of the list.
"""

import pytest

from uk_bin_collection.uk_bin_collection.councils.LondonBoroughHammersmithandFulham import (
    CouncilClass,
)

RESULTS_HTML = """<div class="nearest-search-results"><ol>
<li><a href="/x">Thursday - Refuse</a></li>
<li><a href="/y">Thursday - Recycling</a></li></ol></div>"""

NO_RESULTS_HTML = """<div class="nearest-search-results">
<p>No results were found for postcode W12 0BQ.</p></div>"""


def test_result_links_are_returned():
    links = CouncilClass.parse_result_links(RESULTS_HTML, "W120BQ")
    assert [a.get_text() for a in links] == [
        "Thursday - Refuse",
        "Thursday - Recycling",
    ]


def test_no_results_message_raises_value_error():
    with pytest.raises(ValueError, match="No results were found"):
        CouncilClass.parse_result_links(NO_RESULTS_HTML, "W120BQ")


def test_missing_results_container_raises_value_error():
    with pytest.raises(ValueError, match="no results div"):
        CouncilClass.parse_result_links("<html></html>", "W120BQ")
