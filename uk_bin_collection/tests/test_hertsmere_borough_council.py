"""Hertsmere's collection dates come from its calendar PDFs."""

from datetime import date

import pytest

from uk_bin_collection.uk_bin_collection.councils.HertsmereBoroughCouncil import (
    build_collections,
    calendar_letter,
    read_christmas_changes,
    read_weeks,
)


def words(x, top, line):
    return [
        {"text": text, "x0": x + i * 10, "top": top}
        for i, text in enumerate(line.split())
    ]


CHRISTMAS = """Monday 21 December No change
Tuesday 29 December Tuesday 29 or Wednesday 30 December*
Thursday 31 December Thursday 31 December or Saturday 2 January*
Friday 1 January Saturday 2 January"""


def test_weeks_are_read_from_both_columns():
    page = (
        words(20, 50, "March 2027")
        + words(20, 60, "W2 1 2 3 4 5 6 7")
        + words(20, 70, "W1 8 9")
        + words(250, 50, "April 2027")
        + words(250, 60, "W2 1 2 3 4")
    )

    assert read_weeks(page, 420) == {
        date(2027, 3, 1): "W2",
        date(2027, 3, 8): "W1",
        date(2027, 3, 29): "W2",
    }


def test_christmas_changes_use_the_first_day_given():
    assert read_christmas_changes(CHRISTMAS, 2027) == {
        date(2026, 12, 21): date(2026, 12, 21),
        date(2026, 12, 29): date(2026, 12, 29),
        date(2026, 12, 31): date(2026, 12, 31),
        date(2027, 1, 1): date(2027, 1, 2),
    }


def test_bins_alternate_and_food_is_weekly():
    rounds = {"Refuse": "Friday", "Recycling": "Friday", "Food": "Friday"}
    weeks = {date(2027, 1, 11): "W1", date(2027, 1, 18): "W2"}

    bins = build_collections(rounds, weeks, {}, date(2027, 1, 1))

    assert [(b["type"], b["collectionDate"]) for b in bins] == [
        ("Food", "15/01/2027"),
        ("Refuse", "15/01/2027"),
        ("Food", "22/01/2027"),
        ("Recycling", "22/01/2027"),
    ]


def test_a_bank_holiday_moves_that_week_a_day_later():
    # 3 May 2027 is a bank holiday Monday
    bins = build_collections(
        {"Food": "Tuesday"}, {date(2027, 5, 3): "W1"}, {}, date(2027, 1, 1)
    )

    assert bins == [{"type": "Food", "collectionDate": "05/05/2027"}]


def test_no_garden_waste_over_christmas_and_past_dates_are_left_out():
    changes = read_christmas_changes(CHRISTMAS, 2027)
    rounds = {"Green": "Tuesday", "Food": "Tuesday"}

    bins = build_collections(
        rounds, {date(2026, 12, 28): "W2"}, changes, date(2026, 12, 29)
    )

    assert bins == [{"type": "Food", "collectionDate": "29/12/2026"}]
    assert (
        build_collections(rounds, {date(2026, 12, 28): "W2"}, changes, date(2027, 1, 1))
        == []
    )


@pytest.mark.parametrize(
    "names, letter",
    [
        (["Rec 3 Thu A", "Food 2 Thu"], "A"),
        (["Refuse Fri 3 B"], "B"),
        (["Narrow Refuse Tue"], "NARROW"),
    ],
)
def test_calendar_letter(names, letter):
    assert calendar_letter(names) == letter


def test_unknown_calendar_is_an_error():
    with pytest.raises(ValueError, match="Cannot tell"):
        calendar_letter(["Food 2 Thu"])
