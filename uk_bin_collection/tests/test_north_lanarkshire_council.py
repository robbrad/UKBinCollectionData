"""Unit tests for North Lanarkshire's error handling.

The council now redirects an unknown address URL to /no-information-found, a page with
no bin data; the parser used to return an empty list for it.
"""

from types import SimpleNamespace

import pytest

from uk_bin_collection.uk_bin_collection.councils.NorthLanarkshireCouncil import (
    CouncilClass,
)

NO_INFO_URL = (
    "https://www.northlanarkshire.gov.uk/bin-collection-dates/no-information-found"
)
GOOD_URL = "https://www.northlanarkshire.gov.uk/bin-collection-dates/1/2"

GOOD_HTML = """<div class="waste-type-container-grey"><div><h3>Grey Bin</h3>
<p>14 December 2026</p><p>28 December 2026</p></div></div>"""


def _page(url: str, text: str):
    return SimpleNamespace(url=url, text=text)


def test_parses_both_dates_for_each_bin():
    result = CouncilClass().parse_data(_page(GOOD_URL, GOOD_HTML))
    assert result == {
        "bins": [
            {"type": "Grey Bin", "collectionDate": "14/12/2026"},
            {"type": "Grey Bin", "collectionDate": "28/12/2026"},
        ]
    }


def test_no_information_redirect_raises_value_error():
    with pytest.raises(ValueError, match="no bin collection dates"):
        CouncilClass().parse_data(_page(NO_INFO_URL, "<p>No information was found</p>"))


def test_page_without_containers_raises_value_error():
    with pytest.raises(ValueError, match="No waste collection containers"):
        CouncilClass().parse_data(_page(GOOD_URL, "<p>nothing</p>"))
