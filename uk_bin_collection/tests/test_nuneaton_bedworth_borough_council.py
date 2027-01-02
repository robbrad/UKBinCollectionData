"""Offline tests: Nuneaton must raise, not return a blank result, when it can't find a street."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    NuneatonBedworthBoroughCouncil as module,
)

SEARCH_HTML = (
    '<a class="list__link" href="/bins-recycling">Bins and recycling</a>'
    '<a class="list__link" href="/directory-record/1/newdigate-road">Newdigate Road</a>'
    '<a class="list__link" href="/directory-record/2/newdigate-road-east">Newdigate Road East</a>'
    '<a class="list__link" href="/directory-record/3/high-street-nuneaton">High Street, Nuneaton</a>'
    '<a class="list__link" href="/directory-record/4/high-street-bedworth">High Street, Bedworth</a>'
    '<a class="list__link" href="/directory-record/5/sample-road-2-40-evens-">Sample Road (2-40 Evens)</a>'
    '<a class="list__link" href="/directory-record/6/sample-road-1-39-odds-42-60-evens-">'
    "Sample Road (1-39 Odds, 42-60 Evens)</a>"
)

# The round of each street above, by the number in its link
ROUNDS = {
    "1": "monday-a",
    "2": "monday-b",
    "3": "tuesday-a",
    "4": "thursday-b",
    "5": "wednesday-a",
    "6": "friday-b",
}


def _response(html="", status=200):
    return SimpleNamespace(status_code=status, content=html.encode())


def _calendar_page(name):
    return _response(f'<a href="/downloads/file/1/bin-calendar-{name}">x</a>')


def _run(paon, search=None, street_page=None, rounds=ROUNDS):
    """parse_data with the search page and street pages stubbed out."""

    def fake_get(url, headers=None, timeout=None):
        if "directory/search" in url:
            return search or _response(SEARCH_HTML)
        record = url.split("/directory-record/")[1].split("/")[0]
        return street_page or _calendar_page(rounds[record])

    with patch.object(module.requests, "get", side_effect=fake_get):
        return module.CouncilClass().parse_data("", paon=paon)


def _bins_of(round_name):
    """What a street on this round must return, read through a one-street search."""
    search = _response(
        '<a class="list__link" href="/directory-record/9/only-lane">Only Lane</a>'
    )
    data = _run("Only Lane", search=search, rounds={"9": round_name})
    assert data["bins"]
    return data


def test_an_exact_street_name_wins_over_longer_names_that_contain_it():
    data = _run("Newdigate Road")
    # Resolved to Newdigate Road alone (not "... East"), so its calendar was read
    assert data["bins"]
    assert all(b["collectionDate"].count("/") == 2 for b in data["bins"])
    assert data == _bins_of("monday-a")
    assert data != _bins_of("monday-b")


def test_an_ambiguous_street_lists_the_candidates_instead_of_returning_nothing():
    with pytest.raises(ValueError, match="More than one street.*High Street, Bedworth"):
        _run("High Street")


@pytest.mark.parametrize("street", ["High Street, Bedworth", "high street bedworth"])
def test_the_town_settles_a_street_name_that_both_towns_have(street):
    assert _run(street) == _bins_of("thursday-b")


def test_an_unknown_street_is_an_error_not_an_empty_result():
    with pytest.raises(ValueError, match="No street matching 'Nowhere Lane'"):
        _run("Nowhere Lane")


@pytest.mark.parametrize("street", ["High", "Newdigate Road Ea"])
def test_part_of_a_street_name_is_not_a_match(street):
    with pytest.raises(ValueError, match=f"No street matching '{street}'"):
        _run(street)


@pytest.mark.parametrize(
    "address, round_name",
    [
        ("2 Sample Road", "wednesday-a"),
        ("40 Sample Road", "wednesday-a"),
        ("12a Sample Road", "wednesday-a"),
        ("39 Sample Road", "friday-b"),
        ("42 Sample Road", "friday-b"),
    ],
)
def test_the_house_number_picks_the_part_of_a_split_street(address, round_name):
    assert _run(address) == _bins_of(round_name)


def test_a_house_number_in_none_of_the_parts_is_an_error():
    with pytest.raises(ValueError, match="41 is in none of its parts"):
        _run("41 Sample Road")


def test_a_split_street_without_a_number_is_an_error_if_the_rounds_differ():
    with pytest.raises(ValueError, match="More than one street.*use the house number"):
        _run("Sample Road")


def test_a_split_street_without_a_number_works_if_the_parts_share_a_round():
    rounds = {**ROUNDS, "5": "friday-b"}
    assert _run("Sample Road", rounds=rounds) == _bins_of("friday-b")


def test_a_house_number_on_a_street_that_is_not_split():
    assert _run("7 Newdigate Road") == _bins_of("monday-a")


def test_a_house_number_without_a_street_is_an_error():
    with pytest.raises(ValueError, match="Give the street name"):
        _run("7")


def test_a_failed_search_is_an_error_not_an_empty_result():
    with pytest.raises(ConnectionError, match="search failed.*503"):
        _run("Newdigate Road", search=_response(status=503))


def test_a_street_page_without_a_calendar_link_is_an_error():
    with pytest.raises(ValueError, match="No bin calendar download link"):
        _run("Newdigate Road", street_page=_response("<p>nothing here</p>"))


def test_an_unrecognised_calendar_is_reported_not_a_key_error():
    with pytest.raises(ValueError, match="bin-calendar-new-round.*not one this"):
        _run("Newdigate Road", street_page=_calendar_page("new-round"))


def test_a_failed_street_page_is_an_error():
    with pytest.raises(ConnectionError, match="street page failed.*500"):
        _run("Newdigate Road", street_page=_response(status=500))
