"""Offline tests for the Wyre Forest result-page parser (#2351).

The council's page gives each bin a relative phrase ("This Tuesday", "Next
Tuesday") and, on some days, a literal date ("15 December 2026") instead.
The two bins alternate weeks, so a literal date on either one fixes both.
"""

from datetime import datetime, timedelta

from bs4 import BeautifulSoup
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils.WyreForestDistrictCouncil import (
    _parse_result_page,
)


def result_page(day: str, rubbish: str, recycling: str) -> BeautifulSoup:
    return BeautifulSoup(
        f"<p>Your rubbish and recycling will be collected on a {day} on alternate weeks.</p>"
        f'<font color="#539253">{day}</font>'
        f'<font color="#539253">{rubbish}</font>'
        f'<font color="#539253">{recycling}</font>',
        "html.parser",
    )


def next_collections(result: dict) -> tuple[str, str]:
    """First rubbish and recycling date on or after today, as the scraper emits them."""
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    def first_upcoming(start: datetime) -> str:
        while start < today:
            start += timedelta(weeks=2)
        return start.strftime("%Y-%m-%d")

    return (
        first_upcoming(result["rubbish_start"]),
        first_upcoming(result["recycling_start"]),
    )


@freeze_time("2026-12-03")  # a Thursday
def test_literal_recycling_date_fixes_both_bins():
    # The reporter's page on 3 Dec 2026 (#2351).
    result = _parse_result_page(
        result_page("Tuesday", "Next Tuesday", "15 December 2026")
    )

    assert next_collections(result) == ("2026-12-08", "2026-12-15")


@freeze_time("2026-12-03")
def test_literal_rubbish_date_fixes_both_bins():
    result = _parse_result_page(
        result_page("Tuesday", "15 December 2026", "Next Tuesday")
    )

    assert next_collections(result) == ("2026-12-15", "2026-12-08")


@freeze_time("2026-12-03")
def test_a_literal_date_in_the_past_still_sets_the_alternation():
    result = _parse_result_page(
        result_page("Tuesday", "Next Tuesday", "1 December 2026")
    )

    assert next_collections(result) == ("2026-12-08", "2026-12-15")


@freeze_time("2026-11-19")  # a Thursday; Tuesday 24 Nov is "This Tuesday"
def test_relative_phrases_still_work():
    result = _parse_result_page(result_page("Tuesday", "This Tuesday", "Next Tuesday"))

    assert next_collections(result) == ("2026-11-24", "2026-12-01")
