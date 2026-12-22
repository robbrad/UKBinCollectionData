"""Offline tests for the North Kesteven scraper.

Fixtures are hand-built in the shape of the council's /bins/details and
/bins/display pages. No live requests are made.
"""

from unittest.mock import Mock, patch

import pytest
import requests

from uk_bin_collection.uk_bin_collection.councils.NorthKestevenDistrictCouncil import (
    CouncilClass,
    parse_details,
)

MODULE = "uk_bin_collection.uk_bin_collection.councils.NorthKestevenDistrictCouncil"


def details_page(*blocks):
    return f'<div class="bin-dates"><h2>Bins</h2>{"".join(blocks)}</div>'


def bin_block(colour, name, future_dates, next_collection=None):
    if next_collection is None and future_dates:
        next_collection = future_dates[0]
    dates = "".join(f"<li>{date}</li>" for date in future_dates)
    return (
        f'<div class="bg-{colour} text-white bin-{colour}-next bins-next position-relative">'
        f"<h3>{name}</h3>"
        f"<p>Normally collected on a Tuesday<br>"
        f"<strong>Next Collection: {next_collection}</strong></p>"
        "</div>"
        f'<div id="{colour}-view" class="bin-{colour}-future future-bin-dates" '
        'style="display:none"><ul class="row">'
        f"{dates}</ul></div>"
    )


def response(text, status=200):
    result = Mock(status_code=status, text=text)
    result.raise_for_status = Mock(
        side_effect=None if status == 200 else requests.HTTPError(f"HTTP {status}")
    )
    return result


def summary_page():
    return (
        '<div class="bin-dates"><ul>'
        '<li class="text-large"><span class="text-orange font-weight-bold">'
        "Orange lidded caddy</span> (Foodwaste) bin on "
        "<strong>Monday, 21 December 2026</strong></li>"
        "</ul></div>"
    )


def run_parse(**kwargs):
    with patch(f"{MODULE}.requests.get") as get, patch(f"{MODULE}.check_uprn"):
        get.return_value = response(
            details_page(
                bin_block(
                    "black",
                    "Black (Domestic)",
                    ["Monday, 21 December 2026", "Tuesday, 5 January 2027"],
                )
            )
        )
        result = CouncilClass().parse_data("", **kwargs)
    return result, get


def test_details_returns_nearest_and_following_for_every_bin():
    page = details_page(
        bin_block(
            "black",
            "Black (Domestic)",
            ["Monday, 21 December 2026", "Tuesday, 5 January 2027"],
        ),
        bin_block(
            "green",
            "Green (Recycling)",
            [
                "Tuesday, 29 December 2026",
                "Tuesday, 26 January 2027",
                "Tuesday, 23 February 2027",
            ],
        ),
        bin_block(
            "purple",
            "Purple (Paper/Card)",
            ["Tuesday, 12 January 2027", "Tuesday, 9 February 2027"],
        ),
        bin_block(
            "orange",
            "Orange lidded caddy (Food waste)",
            ["Monday, 21 December 2026", "Tuesday, 29 December 2026"],
        ),
        bin_block(
            "brown",
            "Brown (Garden Waste)",
            ["Wednesday, 13 January 2027", "Wednesday, 27 January 2027"],
        ),
    )

    assert parse_details(page) == [
        {"type": "Black", "collectionDate": "21/12/2026"},
        {"type": "Orange lidded caddy", "collectionDate": "21/12/2026"},
        {"type": "Green", "collectionDate": "29/12/2026"},
        {"type": "Orange lidded caddy", "collectionDate": "29/12/2026"},
        {"type": "Black", "collectionDate": "05/01/2027"},
        {"type": "Purple", "collectionDate": "12/01/2027"},
        {"type": "Brown", "collectionDate": "13/01/2027"},
        {"type": "Green", "collectionDate": "26/01/2027"},
        {"type": "Brown", "collectionDate": "27/01/2027"},
        {"type": "Purple", "collectionDate": "09/02/2027"},
    ]


def test_details_request_uses_uprn_and_referer():
    _, get = run_parse(uprn="10006516458")

    assert get.call_count == 1
    args, kwargs = get.call_args
    assert args[0] == ("https://www.n-kesteven.org.uk/bins/details?uprn=10006516458")
    assert "Chrome/147.0.0.0" in kwargs["headers"]["User-Agent"]
    assert kwargs["headers"]["Referer"] == (
        "https://www.n-kesteven.org.uk/bins/display?uprn=10006516458"
    )
    assert kwargs["timeout"] == 30


def test_bins_without_a_future_dates_block_use_the_next_collection_line():
    page = details_page(
        '<div class="bin-black-next bins-next"><h3>Black (Domestic)</h3>'
        "<strong>Next Collection: Today - Monday, 21 December 2026</strong></div>"
    )

    assert parse_details(page) == [{"type": "Black", "collectionDate": "21/12/2026"}]


def test_falls_back_to_display_page_when_details_request_fails(caplog):
    with patch(f"{MODULE}.requests.get") as get, patch(f"{MODULE}.check_uprn"):
        get.side_effect = [
            response("", status=403),
            response(summary_page()),
        ]
        result = CouncilClass().parse_data("", uprn="10006516458")

    assert result == {
        "bins": [{"type": "Orange lidded caddy", "collectionDate": "21/12/2026"}]
    }
    assert "10006516458" not in caplog.text
    assert "HTTPError" in caplog.text
    assert get.call_count == 2
    assert get.call_args_list[1].args[0] == (
        "https://www.n-kesteven.org.uk/bins/display?uprn=10006516458"
    )


def test_falls_back_to_display_page_when_details_have_no_bins():
    with patch(f"{MODULE}.requests.get") as get, patch(f"{MODULE}.check_uprn"):
        get.side_effect = [response("<div></div>"), response(summary_page())]
        result = CouncilClass().parse_data("", uprn="10006516458")

    assert result["bins"][0]["collectionDate"] == "21/12/2026"
    assert get.call_count == 2
