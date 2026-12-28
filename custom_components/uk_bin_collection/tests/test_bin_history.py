import json
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from custom_components.uk_bin_collection.bin_history import BinHistory

NOW = datetime(2026, 12, 28, 9, tzinfo=timezone.utc)
REGULAR, HOLIDAY, BLUE = "Green bin", "Green bin (Christmas)", "Blue bin"


def listed(history, *names, on=NOW):
    history.record_success(set(names), [], on, "1.0")


@pytest.fixture
def history():
    """A household whose council has listed a green and a blue bin."""
    history = BinHistory()
    history.remember([REGULAR, BLUE])
    listed(history, REGULAR, BLUE)
    return history


def asked(history):
    return {name: question.could_be for name, question in history.questions.items()}


def test_nothing_is_asked_while_the_names_stay_the_same(history):
    listed(history, REGULAR, BLUE)
    assert asked(history) == {}


def test_a_replacement_name_is_asked_about(history):
    listed(history, "Household waste", BLUE)
    assert asked(history) == {"Household waste": [REGULAR]}


def test_an_extra_bin_is_not_asked_about(history):
    listed(history, REGULAR, BLUE, "Food caddy")
    assert asked(history) == {}


def test_a_note_is_asked_about_even_when_both_names_are_listed(history):
    listed(history, REGULAR, HOLIDAY, BLUE)
    assert asked(history) == {HOLIDAY: [REGULAR]}


def test_the_name_without_a_note_is_asked_about_if_the_noted_one_came_first():
    history = BinHistory()
    history.remember([HOLIDAY])
    listed(history, HOLIDAY)
    listed(history, REGULAR)
    assert asked(history) == {REGULAR: [HOLIDAY]}


def test_when_every_bin_is_renamed_the_matching_one_is_offered_first(history):
    listed(history, HOLIDAY, "Blue bin (Christmas)")
    assert asked(history) == {
        HOLIDAY: [REGULAR, BLUE],
        "Blue bin (Christmas)": [BLUE, REGULAR],
    }


def test_a_bin_missing_since_an_earlier_fetch_can_still_be_offered(history):
    listed(history, BLUE, on=NOW + timedelta(days=100))
    listed(history, BLUE, "Household waste", on=NOW + timedelta(days=180))
    assert asked(history) == {"Household waste": [REGULAR]}


def test_a_bin_not_listed_for_half_a_year_is_not_offered(history):
    listed(history, BLUE, on=NOW + timedelta(days=100))
    listed(history, BLUE, "Household waste", on=NOW + timedelta(days=181))
    assert asked(history) == {}


def test_bins_from_before_the_history_began_are_not_offered(history):
    history.remember(["Old bin"])
    listed(history, REGULAR, BLUE, "New bin")
    assert asked(history) == {}


def test_a_question_stays_until_it_is_answered(history):
    listed(history, HOLIDAY, BLUE)
    first = history.questions[HOLIDAY]
    listed(history, HOLIDAY, BLUE, on=NOW + timedelta(days=1))
    assert history.questions[HOLIDAY] is first and first.since == NOW


def test_an_answered_name_is_not_asked_about_again(history):
    listed(history, HOLIDAY, BLUE)
    history.answer(HOLIDAY)
    listed(history, REGULAR, BLUE)
    listed(history, HOLIDAY, BLUE)
    assert asked(history) == {}


def test_an_unanswered_name_that_goes_is_dropped_and_asked_about_if_it_returns(history):
    listed(history, HOLIDAY, BLUE)
    listed(history, REGULAR, BLUE)
    assert asked(history) == {}
    listed(history, HOLIDAY, BLUE)
    assert asked(history) == {HOLIDAY: [REGULAR]}


def test_answering_an_unknown_name_is_harmless(history):
    history.answer("never seen")


def test_failing_for_a_day_is_too_long(history):
    history.record_failure(NOW)
    history.record_failure(NOW + timedelta(hours=12))
    assert not history.failing_too_long(NOW + timedelta(hours=23, minutes=59))
    assert history.failing_too_long(NOW + timedelta(hours=24))


def test_a_success_ends_the_failing(history):
    history.record_failure(NOW)
    listed(history, REGULAR, on=NOW + timedelta(hours=30))
    assert not history.failing_too_long(NOW + timedelta(days=9))


def test_it_survives_being_stored(history):
    history.remember(["Old bin"])
    listed(history, HOLIDAY, BLUE)
    history.record_failure(NOW)
    stored = json.loads(json.dumps(history.to_dict()))
    assert BinHistory.from_dict(stored) == history


def test_an_empty_history_survives_being_stored():
    assert BinHistory.from_dict(BinHistory().to_dict()) == BinHistory()


def test_an_outage_is_timed_correctly_when_the_clocks_change():
    london = ZoneInfo("Europe/London")
    history = BinHistory()
    history.record_failure(datetime(2026, 3, 28, 12, tzinfo=london))
    # Noon to noon is only 23 hours when the clocks go forward.
    assert not history.failing_too_long(datetime(2026, 3, 29, 12, tzinfo=london))
    assert history.failing_too_long(datetime(2026, 3, 29, 13, tzinfo=london))
