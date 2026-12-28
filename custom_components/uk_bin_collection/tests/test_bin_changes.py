"""What a household sees as its council changes names, goes down or stops a service."""

import json
from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import issue_registry as ir

from custom_components.uk_bin_collection.const import DOMAIN

from .home_assistant import (
    ENTRY_ID,
    add_entry,
    entities,
    home_assistant,
    refresh,
    reload_entry,
    start_entries,
    state_of,
)

REGULAR = "Green general waste bin"
HOLIDAY = "Green general waste bin (Christmas and New Year)"
BLUE = "Blue recycling bin"
GREEN_SENSOR = "sensor.home_green_general_waste_bin"
HOLIDAY_SENSOR = "sensor.home_green_general_waste_bin_christmas_and_new_year"
BLUE_SENSOR = "sensor.home_blue_recycling_bin"
ACTION_NEEDED = "binary_sensor.home_bins_action_needed"
COUNCILS = {
    "RushmoorCouncil": {"uprn": "1", "postcode": "x", "house_number": "1"},
}


@pytest.fixture(autouse=True)
def council_list():
    """The published list of councils, which must not be fetched in a test."""
    with patch(
        "custom_components.uk_bin_collection.household.async_fetch_councils",
        return_value=COUNCILS,
    ) as fetch:
        yield fetch


def repairs(hass) -> dict[str, dict]:
    """The repairs shown to the user, by kind."""
    return {
        issue.translation_key: issue.translation_placeholders
        for (domain, _), issue in ir.async_get(hass).issues.items()
        if domain == DOMAIN and issue.active
    }


def action(hass) -> dict:
    return hass.states.get(ACTION_NEEDED).attributes


# --- A normal household


async def test_nothing_needs_doing_in_a_normal_household(real_hass, council):
    council.lists(**{REGULAR: 3, BLUE: 10})
    await add_entry(real_hass)
    await refresh(real_hass)

    assert state_of(real_hass, ACTION_NEEDED) == "off"
    assert repairs(real_hass) == {}
    assert "reason" not in action(real_hass)
    assert action(real_hass)["showing_saved_dates"] is False


async def test_an_extra_bin_gets_sensors_without_a_restart(real_hass, council):
    council.lists(**{REGULAR: 3})
    await add_entry(real_hass)
    council.lists(**{REGULAR: 3, BLUE: 5})
    await refresh(real_hass)

    assert state_of(real_hass, BLUE_SENSOR) == "In 5 days"
    assert f"{ENTRY_ID}_{BLUE}_calendar" in entities(real_hass)
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_a_following_date_that_appears_later_gets_its_sensor(real_hass, council):
    council.lists(**{BLUE: 5})
    await add_entry(real_hass)
    following = f"{BLUE_SENSOR}_following_collection_date"
    assert state_of(real_hass, following) is None

    council.lists_dates([(BLUE, 5), (BLUE, 12)])
    await refresh(real_hass)
    assert state_of(real_hass, following) == "09/01/2027"


# --- A changed name


async def test_a_changed_name_is_shown_at_once_and_asked_about(real_hass, council):
    council.lists(**{REGULAR: 3, BLUE: 10})
    await add_entry(real_hass)
    council.lists(**{HOLIDAY: 4, BLUE: 11})
    await refresh(real_hass)

    # The date must not be lost while the question waits.
    assert state_of(real_hass, HOLIDAY_SENSOR) == "In 4 days"
    assert state_of(real_hass, GREEN_SENSOR) == "No collections scheduled"
    assert state_of(real_hass, ACTION_NEEDED) == "on"
    assert action(real_hass)["reason"] == "new_bin_name"
    assert action(real_hass)["new_name"] == HOLIDAY
    assert action(real_hass)["could_be"] == [REGULAR]
    assert repairs(real_hass)["new_bin_name"] == {
        "place": "Home",
        "name": HOLIDAY,
        "could_be": REGULAR,
    }


async def test_the_question_clears_when_the_old_name_returns(real_hass, council):
    council.lists(**{REGULAR: 3})
    await add_entry(real_hass)
    council.lists(**{HOLIDAY: 4})
    await refresh(real_hass)
    council.lists(**{REGULAR: 10})
    await refresh(real_hass)

    assert state_of(real_hass, ACTION_NEEDED) == "off"
    assert repairs(real_hass) == {}
    assert state_of(real_hass, GREEN_SENSOR) == "In 10 days"


async def test_ignoring_the_repair_turns_the_sensor_off(real_hass, council):
    council.lists(**{REGULAR: 3})
    await add_entry(real_hass)
    council.lists(**{HOLIDAY: 4})
    await refresh(real_hass)

    issue_id = f"{ENTRY_ID}_new_bin_name_{HOLIDAY}"
    ir.async_ignore_issue(real_hass, DOMAIN, issue_id, True)
    await real_hass.async_block_till_done()
    assert state_of(real_hass, ACTION_NEEDED) == "off"

    await refresh(real_hass)
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_the_question_survives_a_restart(council, tmp_path):
    council.lists(**{REGULAR: 3})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass)
        council.lists(**{HOLIDAY: 4})
        await refresh(hass)

    async with home_assistant(tmp_path) as hass:
        await start_entries(hass)
        assert state_of(hass, ACTION_NEEDED) == "on"
        assert "new_bin_name" in repairs(hass)


async def test_a_name_that_changed_during_a_restart_is_noticed(council, tmp_path):
    council.lists(**{REGULAR: 3})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass)

    council.lists(**{HOLIDAY: 4})
    async with home_assistant(tmp_path) as hass:
        await start_entries(hass)
        assert "new_bin_name" in repairs(hass)


async def test_two_households_are_asked_separately(real_hass, council):
    """One household's fetches must not clear another's repairs."""
    council.lists(**{REGULAR: 3})
    await add_entry(real_hass)
    council.lists(**{HOLIDAY: 4})
    await refresh(real_hass)
    await add_entry(real_hass, entry_id="entry2", data={"name": "Mum"})

    assert list(repairs(real_hass)) == ["new_bin_name"]
    assert state_of(real_hass, ACTION_NEEDED) == "on"
    assert state_of(real_hass, "binary_sensor.mum_bins_action_needed") == "off"


# --- Merged bins


async def test_a_merged_bin_carries_on_through_the_holiday_and_back(real_hass, council):
    council.lists(**{REGULAR: 3, BLUE: 10})
    before = await add_entry(real_hass, options={"merged_bins": {HOLIDAY: REGULAR}})
    ids = {uid: item["entity_id"] for uid, item in entities(real_hass).items()}

    council.lists_dates([(HOLIDAY, 4), (REGULAR, 18), (BLUE, 11)])
    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "In 4 days"
    following = f"{GREEN_SENSOR}_following_collection_date"
    assert state_of(real_hass, following) == "15/01/2027"
    assert state_of(real_hass, HOLIDAY_SENSOR) is None
    assert state_of(real_hass, ACTION_NEEDED) == "off"

    council.lists(**{REGULAR: 18, BLUE: 11})
    await refresh(real_hass)
    await reload_entry(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "In 18 days"
    now = {uid: item["entity_id"] for uid, item in entities(real_hass).items()}
    assert ids.items() <= now.items()
    assert before.state is ConfigEntryState.LOADED


# --- A paused service


@pytest.mark.parametrize(
    "options, state",
    [
        ({}, "unavailable"),
        ({"keep_paused_bins": [REGULAR]}, "No collections scheduled"),
    ],
)
async def test_a_paused_bin_after_a_restart(council, tmp_path, options, state):
    council.lists(**{REGULAR: 3, BLUE: 10})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass, options=options)

    council.lists(**{BLUE: 5})
    async with home_assistant(tmp_path) as hass:
        await start_entries(hass)
        assert state_of(hass, GREEN_SENSOR) == state
        assert state_of(hass, ACTION_NEEDED) == "off"

        council.lists(**{REGULAR: 7, BLUE: 5})
        await refresh(hass)
        assert state_of(hass, GREEN_SENSOR) == "In 7 days"
        assert state_of(hass, ACTION_NEEDED) == "off"


# --- A council that cannot be reached


async def fail_for(hass, clock, hours):
    """Fetch every 12 hours, as the integration does, for this long."""
    for _ in range(hours // 12):
        clock.tick(timedelta(hours=12))
        await refresh(hass)


async def test_the_action_sensor_works_while_the_council_is_down(
    real_hass, council, clock
):
    council.lists(**{REGULAR: 9})
    await add_entry(real_hass)
    council.goes_down()

    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "unavailable"
    assert state_of(real_hass, ACTION_NEEDED) == "off"
    await fail_for(real_hass, clock, 12)
    assert state_of(real_hass, ACTION_NEEDED) == "off"
    await fail_for(real_hass, clock, 12)
    assert state_of(real_hass, ACTION_NEEDED) == "on"
    assert action(real_hass)["reason"] == "council_unavailable"
    assert "council_unavailable" in repairs(real_hass)

    council.lists(**{REGULAR: 8})
    await refresh(real_hass)
    assert state_of(real_hass, ACTION_NEEDED) == "off"
    assert repairs(real_hass) == {}


async def test_a_council_that_lists_nothing_counts_as_failing(
    real_hass, council, clock
):
    council.lists(**{REGULAR: 9})
    await add_entry(real_hass)
    council.lists()
    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "In 9 days"
    await fail_for(real_hass, clock, 24)
    assert action(real_hass)["reason"] == "council_unavailable"


async def test_saved_dates_are_shown_if_the_user_chose_that(real_hass, council, clock):
    council.lists_dates([(HOLIDAY, 1), (REGULAR, 15)])
    await add_entry(
        real_hass,
        options={"merged_bins": {HOLIDAY: REGULAR}, "keep_known_dates": True},
    )
    council.goes_down()
    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "Tomorrow"
    assert action(real_hass)["showing_saved_dates"] is True

    # The saved dates move on as days pass, rather than sticking at the first one.
    await fail_for(real_hass, clock, 48)
    assert state_of(real_hass, GREEN_SENSOR) == "In 13 days"
    assert state_of(real_hass, ACTION_NEEDED) == "on"

    council.lists(**{REGULAR: 13})
    await refresh(real_hass)
    assert action(real_hass)["showing_saved_dates"] is False


async def test_saved_dates_are_shown_when_the_council_lists_nothing(council, tmp_path):
    council.lists(**{REGULAR: 9})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass, options={"keep_known_dates": True})

    council.lists()
    async with home_assistant(tmp_path) as hass:
        await start_entries(hass)
        assert state_of(hass, GREEN_SENSOR) == "In 9 days"


async def test_saved_dates_survive_a_restart(council, tmp_path):
    council.lists_dates([(REGULAR, 9), (REGULAR, 23)])
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass, options={"keep_known_dates": True})

    council.goes_down()
    async with home_assistant(tmp_path) as hass:
        entry = await start_entries(hass)
        assert entry.state is ConfigEntryState.LOADED
        assert state_of(hass, GREEN_SENSOR) == "In 9 days"
        following = f"{GREEN_SENSOR}_following_collection_date"
        assert state_of(hass, following) == "20/01/2027"


async def test_saved_dates_run_out(real_hass, council, clock):
    council.lists(**{REGULAR: 1})
    await add_entry(real_hass, options={"keep_known_dates": True})
    council.goes_down()
    await fail_for(real_hass, clock, 48)
    assert state_of(real_hass, GREEN_SENSOR) == "unavailable"


async def test_a_long_outage_is_reported_even_if_setup_cannot_finish(
    council, tmp_path, clock
):
    council.lists(**{REGULAR: 9})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass)

    council.goes_down()
    async with home_assistant(tmp_path) as hass:
        entry = await start_entries(hass)
        assert entry.state is ConfigEntryState.SETUP_RETRY
        # Home Assistant retries quickly at first; that must not count as a long outage.
        for _ in range(4):
            await reload_entry(hass)
        assert repairs(hass) == {}

        clock.tick(timedelta(hours=24))
        await reload_entry(hass)
        assert "council_unavailable" in repairs(hass)


# --- A council that needs more details


async def test_new_details_are_asked_for_at_once_after_an_update(council, tmp_path):
    council.lists(**{REGULAR: 9})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass)
    store = tmp_path / ".storage" / f"{DOMAIN}.{ENTRY_ID}"
    saved = json.loads(store.read_text())
    saved["data"]["last_working_version"] = "0.1.0"
    store.write_text(json.dumps(saved))

    council.goes_down()
    async with home_assistant(tmp_path) as hass:
        entry = await start_entries(hass)
        assert repairs(hass)["details_missing"]["details"] == "number"

        council.lists(**{REGULAR: 9})
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, "number": "1"}
        )
        await reload_entry(hass)
        assert repairs(hass) == {}
        assert state_of(hass, ACTION_NEEDED) == "off"


async def test_missing_details_are_not_blamed_if_this_version_has_worked(
    real_hass, council, council_list
):
    council.lists(**{REGULAR: 9})
    await add_entry(real_hass)
    council.goes_down()
    await refresh(real_hass)
    assert repairs(real_hass) == {}
    council_list.assert_not_called()


@pytest.mark.parametrize("councils", [{}, {"OtherCouncil": {}}])
async def test_an_unknown_council_does_not_break_the_failure_handling(
    real_hass, council, council_list, councils
):
    council_list.return_value = councils
    council.goes_down()
    entry = await add_entry(real_hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert repairs(real_hass) == {}


# --- Removing it


async def test_deleting_the_entry_leaves_nothing_behind(real_hass, council, tmp_path):
    council.lists(**{REGULAR: 3})
    await add_entry(real_hass)
    council.lists(**{HOLIDAY: 4})
    await refresh(real_hass)
    store = tmp_path / ".storage" / f"{DOMAIN}.{ENTRY_ID}"
    assert store.exists() and repairs(real_hass)

    await real_hass.config_entries.async_remove(ENTRY_ID)
    await real_hass.async_block_till_done()
    assert not store.exists()
    assert repairs(real_hass) == {}
    assert entities(real_hass) == {}


async def test_known_missing_details_stay_known_without_the_council_list(
    real_hass, council, council_list
):
    council.goes_down()
    council_list.return_value = COUNCILS
    await add_entry(real_hass)
    assert "details_missing" in repairs(real_hass)
    council_list.return_value = {}
    await reload_entry(real_hass)
    assert repairs(real_hass)["details_missing"]["details"] == "number"


async def test_a_saved_date_that_has_passed_is_not_shown_again(
    real_hass, council, clock
):
    council.lists(**{REGULAR: 1})
    await add_entry(real_hass, options={"keep_known_dates": True})
    council.lists()
    clock.tick(timedelta(days=2))
    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "No collections scheduled"
    assert action(real_hass)["showing_saved_dates"] is False


async def test_a_january_date_with_the_old_year_is_kept_into_january(
    real_hass, council, clock
):
    council.bins = [{"type": REGULAR, "collectionDate": "04/01/2026"}]
    await add_entry(real_hass, options={"keep_known_dates": True})
    assert state_of(real_hass, GREEN_SENSOR) == "In 7 days"
    council.goes_down()
    clock.tick(timedelta(days=4))
    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "In 3 days"
