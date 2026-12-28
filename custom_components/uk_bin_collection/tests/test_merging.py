"""Merging and the other choices, made through the screens a user sees."""

import json
from unittest.mock import patch

import pytest
from homeassistant.components.repairs import repairs_flow_manager
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.setup import async_setup_component

from custom_components.uk_bin_collection.const import DOMAIN

from .home_assistant import (
    ENTRY_ID,
    add_entry,
    entities,
    refresh,
    state_of,
)

REGULAR = "Green general waste bin"
HOLIDAY = "Green general waste bin (Christmas and New Year)"
BLUE = "Blue recycling bin"
GREEN_SENSOR = "sensor.home_green_general_waste_bin"
HOLIDAY_SENSOR = "sensor.home_green_general_waste_bin_christmas_and_new_year"
BLUE_SENSOR = "sensor.home_blue_recycling_bin"
ACTION_NEEDED = "binary_sensor.home_bins_action_needed"


@pytest.fixture(autouse=True)
def council_list():
    with patch(
        "custom_components.uk_bin_collection.household.async_fetch_councils",
        return_value={},
    ):
        yield


@pytest.fixture
async def home(real_hass, council):
    """A household whose council has just changed a bin's name for Christmas."""
    council.lists(**{REGULAR: 3, BLUE: 10})
    entry = await add_entry(real_hass)
    council.lists_dates([(HOLIDAY, 4), (HOLIDAY, 18), (BLUE, 11)])
    await refresh(real_hass)
    return entry


async def configure(hass, *answers):
    """Open Configure and give these answers in turn. Returns the last screen."""
    flows = hass.config_entries.options
    return await answer(hass, flows, await flows.async_init(ENTRY_ID), *answers)


async def fix(hass, name, *answers):
    """Open the repair for a new name and give these answers in turn."""
    assert await async_setup_component(hass, "repairs", {})
    flows = repairs_flow_manager(hass)
    issue_id = f"{ENTRY_ID}_new_bin_name_{name}"
    first = await flows.async_init(DOMAIN, data={"issue_id": issue_id})
    return await answer(hass, flows, first, *answers)


async def answer(hass, flows, result, *answers):
    for user_input in answers:
        if isinstance(user_input, str):
            user_input = {"next_step_id": user_input}
        result = await flows.async_configure(result["flow_id"], user_input)
    await hass.async_block_till_done()
    return result


def merge(name, into):
    return ("merge", {"name": name, "into": into})


# --- Through the repair


async def test_merging_from_the_repair_keeps_the_old_sensor(real_hass, home):
    ids_before = {uid: e["entity_id"] for uid, e in entities(real_hass).items()}
    preview = await fix(
        real_hass, HOLIDAY, "same_bin", {"bin": REGULAR, "keep_new": False}
    )
    # Nothing has changed until the preview is accepted.
    assert preview["step_id"] == "confirm_merge"
    assert dict(home.options) == {}
    shown = preview["description_placeholders"]
    assert shown["kept"] == REGULAR
    assert shown["names"] == f"- {REGULAR}\n- {HOLIDAY}"
    assert shown["dates"] == "- 01/01/2027\n- 15/01/2027"
    assert f"`{HOLIDAY_SENSOR}`" in shown["old_entities"]
    assert f"`{GREEN_SENSOR}`" not in shown["old_entities"]

    preview = await fix(
        real_hass,
        HOLIDAY,
        "same_bin",
        {"bin": REGULAR, "keep_new": False},
        {"remove_old": False},
    )
    assert preview["type"] is FlowResultType.CREATE_ENTRY
    assert home.options["merged_bins"] == {HOLIDAY: REGULAR}
    assert home.state is ConfigEntryState.LOADED
    assert state_of(real_hass, GREEN_SENSOR) == "In 4 days"
    assert state_of(real_hass, HOLIDAY_SENSOR) == "unavailable"
    assert state_of(real_hass, ACTION_NEEDED) == "off"
    ids_after = {uid: e["entity_id"] for uid, e in entities(real_hass).items()}
    assert ids_before.items() <= ids_after.items()


async def test_the_user_can_keep_the_new_names_sensor(real_hass, home, council):
    await fix(
        real_hass,
        HOLIDAY,
        "same_bin",
        {"bin": REGULAR, "keep_new": True},
        {"remove_old": True},
    )
    assert home.options["merged_bins"] == {REGULAR: HOLIDAY}
    assert state_of(real_hass, HOLIDAY_SENSOR) == "In 4 days"
    assert state_of(real_hass, GREEN_SENSOR) is None

    council.lists(**{REGULAR: 6, BLUE: 11})
    await refresh(real_hass)
    assert state_of(real_hass, HOLIDAY_SENSOR) == "In 6 days"
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_a_different_bin_is_not_asked_about_again(real_hass, home, council):
    result = await fix(real_hass, HOLIDAY, "different_bin")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert dict(home.options) == {}
    await refresh(real_hass)
    assert state_of(real_hass, ACTION_NEEDED) == "off"
    assert state_of(real_hass, HOLIDAY_SENSOR) == "In 4 days"


async def test_a_question_answered_elsewhere_cannot_be_answered_twice(real_hass, home):
    assert await async_setup_component(real_hass, "repairs", {})
    coordinator = real_hass.data[DOMAIN][ENTRY_ID]["coordinator"]
    # Answered without the repair being closed, as in a second browser window.
    coordinator.household.history.answer(HOLIDAY)
    result = await fix(real_hass, HOLIDAY)
    assert result["reason"] == "already_answered"


async def test_the_repair_waits_for_the_integration(real_hass, home, council):
    council.goes_down()
    await real_hass.config_entries.async_reload(ENTRY_ID)
    result = await fix(real_hass, HOLIDAY)
    assert result["reason"] == "not_running"


# --- Through Configure


async def test_merging_from_configure_also_answers_the_repair(real_hass, home):
    await configure(real_hass, *merge(HOLIDAY, REGULAR), {"remove_old": True})
    assert home.options["merged_bins"] == {HOLIDAY: REGULAR}
    assert state_of(real_hass, GREEN_SENSOR) == "In 4 days"
    assert state_of(real_hass, HOLIDAY_SENSOR) is None
    assert not any(HOLIDAY in unique_id for unique_id in entities(real_hass))
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_a_bin_cannot_be_merged_with_itself(real_hass, home):
    result = await configure(real_hass, *merge(BLUE, BLUE))
    assert result["errors"] == {"base": "same_bin"}
    assert dict(home.options) == {}


async def test_undoing_a_merge_brings_the_sensors_back(real_hass, home):
    menu = await configure(real_hass)
    assert menu["menu_options"] == ["merge", "appearance", "reliability"]
    await configure(real_hass, *merge(HOLIDAY, REGULAR), {"remove_old": True})

    menu = await configure(real_hass)
    assert "undo" in menu["menu_options"]
    await configure(real_hass, "undo", {"names": [HOLIDAY]})
    assert home.options["merged_bins"] == {}
    assert state_of(real_hass, HOLIDAY_SENSOR) == "In 4 days"
    # The user decided this, so it must not come back as a question.
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_undoing_a_merge_never_asks_about_the_name(real_hass, council):
    """Even if the council was not using the name when it was merged."""
    council.lists(**{REGULAR: 3, BLUE: 10})
    await add_entry(real_hass, options={"merged_bins": {HOLIDAY: REGULAR}})
    await configure(real_hass, "undo", {"names": [HOLIDAY]})
    council.lists(**{HOLIDAY: 4, BLUE: 11})
    await refresh(real_hass)
    assert state_of(real_hass, HOLIDAY_SENSOR) == "In 4 days"
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_configure_keeps_options_it_does_not_know(real_hass, council):
    """Such as those of a later version, after a rollback to this one."""
    council.lists(**{REGULAR: 3, BLUE: 10})
    entry = await add_entry(real_hass, options={"from_later": 1})
    await configure(real_hass, *merge(BLUE, REGULAR), {"remove_old": False})
    assert entry.options["from_later"] == 1


async def test_configure_works_while_the_council_is_down(real_hass, home, council):
    council.goes_down()
    await real_hass.config_entries.async_reload(ENTRY_ID)
    preview = await configure(real_hass, *merge(HOLIDAY, REGULAR))
    assert preview["description_placeholders"]["dates"] == "- None"
    await configure(real_hass, *merge(HOLIDAY, REGULAR), {"remove_old": False})

    council.lists(**{HOLIDAY: 4})
    await real_hass.config_entries.async_reload(ENTRY_ID)
    await real_hass.async_block_till_done()
    assert state_of(real_hass, GREEN_SENSOR) == "In 4 days"
    assert state_of(real_hass, ACTION_NEEDED) == "off"


async def test_configure_needs_a_bin(real_hass, council):
    council.goes_down()
    await add_entry(real_hass)
    result = await configure(real_hass)
    assert result["reason"] == "no_bins"


async def test_one_bin_has_nothing_to_merge_with(real_hass, council):
    council.lists(**{BLUE: 3})
    await add_entry(real_hass)
    menu = await configure(real_hass)
    assert menu["menu_options"] == ["appearance", "reliability"]


# --- When dates are missing


async def test_reliability_choices_are_saved_beside_merges(real_hass, home):
    await configure(real_hass, *merge(HOLIDAY, REGULAR), {"remove_old": False})
    choices = {"match_notes": [REGULAR], "keep_paused": [BLUE], "keep_dates": True}
    await configure(real_hass, "reliability", choices)
    assert home.options == {
        "merged_bins": {HOLIDAY: REGULAR},
        "match_notes": [REGULAR],
        "keep_paused_bins": [BLUE],
        "keep_known_dates": True,
    }


async def test_matching_notes_cannot_merge_a_bin_unseen(real_hass, home):
    choices = {"match_notes": [REGULAR], "keep_paused": [], "keep_dates": False}
    result = await configure(real_hass, "reliability", choices)
    assert result["errors"] == {"match_notes": "would_merge"}
    assert result["description_placeholders"] == {"names": HOLIDAY}
    assert dict(home.options) == {}


async def test_a_matched_note_needs_no_question(real_hass, council):
    council.lists(**{REGULAR: 3})
    await add_entry(real_hass, options={"match_notes": [REGULAR]})
    council.lists(**{f"{REGULAR} (Easter)": 5})
    await refresh(real_hass)
    assert state_of(real_hass, GREEN_SENSOR) == "In 5 days"
    assert state_of(real_hass, ACTION_NEEDED) == "off"


# --- Icon and colour


async def test_icon_and_colour_can_be_set_and_cleared(real_hass, home):
    details = dict(home.data)
    await configure(
        real_hass,
        "appearance",
        {"bin": BLUE},
        {"icon": "mdi:recycle", "color": "blue"},
    )
    assert json.loads(home.data["icon_color_mapping"]) == {
        BLUE: {"icon": "mdi:recycle", "color": "blue"}
    }
    assert real_hass.states.get(BLUE_SENSOR).attributes["icon"] == "mdi:recycle"

    await configure(real_hass, "appearance", {"bin": BLUE}, {})
    # The council, address and everything else are as they were.
    assert dict(home.data) == {**details, "icon_color_mapping": ""}


async def test_setting_one_bins_icon_leaves_the_others(real_hass, council):
    council.lists(**{REGULAR: 3, BLUE: 10})
    saved = {REGULAR: {"icon": "mdi:trash-can"}, BLUE: {"color": "blue"}}
    entry = await add_entry(real_hass, data={"icon_color_mapping": json.dumps(saved)})
    await configure(real_hass, "appearance", {"bin": BLUE}, {"color": "navy"})
    assert json.loads(entry.data["icon_color_mapping"]) == {
        REGULAR: {"icon": "mdi:trash-can"},
        BLUE: {"color": "navy"},
    }


@pytest.mark.parametrize("colour", ["green", "navy", "#2e7d32", "Dark Green"])
async def test_a_colour_can_be_chosen_or_typed(real_hass, home, colour):
    await configure(real_hass, "appearance", {"bin": BLUE}, {"color": colour})
    assert state_of(real_hass, f"{BLUE_SENSOR}_colour") == colour


async def test_the_colour_already_set_is_shown_even_if_not_in_the_list(
    real_hass, council
):
    council.lists(**{BLUE: 3})
    saved = json.dumps({BLUE: {"color": "Navy"}})
    await add_entry(real_hass, data={"icon_color_mapping": saved})
    form = await configure(real_hass, "appearance", {"bin": BLUE})
    [field] = [key for key in form["data_schema"].schema if key == "color"]
    assert field.description == {"suggested_value": "Navy"}


async def test_a_bin_that_is_not_offered_is_refused(real_hass, home):
    with pytest.raises(InvalidData):
        await configure(real_hass, "appearance", {"bin": "Purple bin"})


# --- More than one thing at once


async def test_a_repair_made_while_configure_is_open_is_kept(real_hass, home):
    flows = real_hass.config_entries.options
    menu = await flows.async_init(ENTRY_ID)
    await fix(
        real_hass,
        HOLIDAY,
        "same_bin",
        {"bin": REGULAR, "keep_new": False},
        {"remove_old": False},
    )
    choices = {"match_notes": [], "keep_paused": [BLUE], "keep_dates": False}
    await answer(real_hass, flows, menu, "reliability", choices)
    assert home.options["merged_bins"] == {HOLIDAY: REGULAR}
    assert home.options["keep_paused_bins"] == [BLUE]


async def test_undo_explains_a_name_that_matching_notes_would_keep_merged(
    real_hass, council
):
    council.lists(**{REGULAR: 3, BLUE: 10})
    options = {"merged_bins": {HOLIDAY: REGULAR}, "match_notes": [REGULAR]}
    entry = await add_entry(real_hass, options=options)
    result = await configure(real_hass, "undo", {"names": [HOLIDAY]})
    assert result["errors"] == {"base": "matched_by_note"}
    assert result["description_placeholders"] == {"names": HOLIDAY}
    assert dict(entry.options) == options


async def test_keeping_a_third_name_brings_the_earlier_ones_along(real_hass, council):
    easter = f"{REGULAR} (Easter)"
    council.lists(**{HOLIDAY: 3, BLUE: 10})
    entry = await add_entry(real_hass, options={"merged_bins": {REGULAR: HOLIDAY}})
    council.lists(**{easter: 5, BLUE: 10})
    await refresh(real_hass)
    await fix(
        real_hass,
        easter,
        "same_bin",
        {"bin": REGULAR, "keep_new": True},
        {"remove_old": False},
    )
    assert entry.options["merged_bins"] == {REGULAR: easter, HOLIDAY: easter}
