"""Unit tests for Hinckley & Bosworth's collection-round link lookup."""

import pytest
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.councils.HinckleyandBosworthBoroughCouncil import (
    find_round_link,
)


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def test_round_link_is_found():
    link = find_round_link(_soup('<a href="/collections?round=R1">All dates</a>'))
    assert link["href"] == "/collections?round=R1"


def test_street_information_unavailable_gives_specific_error():
    html = "<p>Unfortunately, your street information is not available online.</p>"
    with pytest.raises(ValueError, match="publishes no collection dates"):
        find_round_link(_soup(html))


def test_unknown_page_gives_generic_error():
    with pytest.raises(ValueError, match="Could not determine collection round"):
        find_round_link(_soup("<p>Something else</p>"))
