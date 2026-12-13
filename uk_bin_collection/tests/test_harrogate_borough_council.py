"""Offline tests for the Harrogate scraper, which reads North Yorkshire's bin calendar.

The fixture is cut down from the live Drupal AJAX response: a list of commands,
one of which inserts the results table into #init-results-container.
"""

from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils.HarrogateBoroughCouncil import (
    CouncilClass,
)

MODULE = "uk_bin_collection.uk_bin_collection.councils.HarrogateBoroughCouncil"


def table_row(date: str, day: str, *services: str) -> str:
    names = " <br> ".join(f'<i class="fa"> </i> {service}' for service in services)
    return f"<tr><td>{date}</td><td>{day}</td><td>{names} <br></td></tr>"


def ajax_response(*rows: str, selector: str = "#init-results-container") -> list:
    table = (
        "<table><thead><tr><th>Collection date</th><th>Collection day</th>"
        f"<th>Bin type</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
    )
    return [
        {"command": "add_css", "data": []},
        {"command": "insert", "selector": selector, "data": table},
    ]


def parse(payload: list, uprn: str = "100000000001") -> dict:
    response = Mock()
    response.json.return_value = payload
    with patch(f"{MODULE}.requests.get", return_value=response) as get:
        result = CouncilClass().parse_data("", uprn=uprn)
    assert get.call_args.kwargs["timeout"] == 30
    return result


def test_rows_become_bins_sorted_by_date_with_the_historic_refuse_label():
    result = parse(
        ajax_response(
            table_row("22 December 2026", "Tuesday", "Recycling"),
            table_row("15 December 2026", "Tuesday", "Household waste"),
        )
    )

    assert result == {
        "bins": [
            {"type": "Refuse", "collectionDate": "15/12/2026"},
            {"type": "Recycling", "collectionDate": "22/12/2026"},
        ]
    }


def test_a_row_listing_several_services_gives_a_bin_for_each():
    result = parse(
        ajax_response(
            table_row(
                "30 December 2026", "Wednesday", "Household waste", "Garden waste"
            )
        )
    )

    assert {b["type"] for b in result["bins"]} == {"Refuse", "Garden waste"}


def test_no_results_command_is_an_error_not_an_empty_result():
    with pytest.raises(ValueError, match="Could not find bin collection data"):
        parse(ajax_response(selector="#something-else"))


def test_a_page_without_a_table_is_an_error():
    payload = [
        {
            "command": "insert",
            "selector": "#init-results-container",
            "data": "<p>No bins</p>",
        }
    ]

    with pytest.raises(ValueError, match="Could not find bin collection table"):
        parse(payload)


def test_an_unreadable_date_is_an_error_not_a_skipped_row():
    with pytest.raises(ValueError, match="Unexpected collection date"):
        parse(ajax_response(table_row("Soon", "Tuesday", "Recycling")))
