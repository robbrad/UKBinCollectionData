"""Tests for the shared address matcher used when a council lists many addresses."""

import pytest

from uk_bin_collection.uk_bin_collection.common import select_unique_address

OPTIONS = [
    ("u1", "1 High Street, Townsville"),
    ("u10", "10 High Street, Townsville"),
    ("u11", "11 High Street, Townsville"),
    ("u1a", "1A High Street, Townsville"),
    ("u21", "21 High Street, Townsville"),
    ("uflat", "Flat 2, 5 Mill Lane, Townsville"),
    ("uhouse", "The Old Rectory, Church Road, Townsville"),
]


def pick(wanted: str) -> str:
    return select_unique_address(OPTIONS, wanted, label=lambda option: option[1])[0]


def test_a_number_matches_only_that_number_not_longer_ones_or_suffixes():
    assert pick("1") == "u1"
    assert pick("10") == "u10"
    assert pick("1A") == "u1a"


def test_a_number_is_not_found_in_the_middle_of_an_address():
    # "5" is inside "Flat 2, 5 Mill Lane" and "21 High Street" has a 1 in it.
    with pytest.raises(ValueError, match="No address starting with '5'"):
        pick("5")


def test_a_fuller_address_matches_across_commas_and_case():
    assert pick("flat 2, 5 mill lane") == "uflat"
    assert pick("The Old Rectory") == "uhouse"


def test_no_match_lists_the_addresses_that_were_offered():
    with pytest.raises(ValueError) as error:
        pick("99")

    assert "1 High Street" in str(error.value)
    assert "The Old Rectory" in str(error.value)


def test_several_matches_raise_and_list_the_candidates():
    options = [("a", "7 Mill Lane, North"), ("b", "7 Mill Lane, South")]

    with pytest.raises(ValueError, match="matches 2 addresses") as error:
        select_unique_address(options, "7", label=lambda option: option[1])

    assert "North" in str(error.value) and "South" in str(error.value)


def test_an_exact_duplicate_listing_is_one_address():
    options = [("a", "7 Mill Lane"), ("a", "7 Mill Lane")]

    assert select_unique_address(options, "7", label=lambda option: option[1]) == (
        "a",
        "7 Mill Lane",
    )


def test_plain_string_options_work_without_a_label_function():
    assert select_unique_address(["3 Elm Road", "30 Elm Road"], "3") == "3 Elm Road"


def test_a_blank_house_number_is_rejected():
    with pytest.raises(ValueError):
        select_unique_address(["3 Elm Road"], "  ")


def test_options_that_are_dicts_work_and_exact_duplicates_collapse():
    options = [
        {"text": "7 Mill Lane", "id": 1},
        {"text": "7 Mill Lane", "id": 1},
        {"text": "70 Mill Lane", "id": 2},
    ]

    assert (
        select_unique_address(options, "7", label=lambda option: option["text"])["id"]
        == 1
    )
