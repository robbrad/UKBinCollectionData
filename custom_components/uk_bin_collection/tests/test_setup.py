"""Setting up, refreshing, reconfiguring and unloading on a real core."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_RECONFIGURE, ConfigEntryState
from homeassistant.helpers import issue_registry as ir

from custom_components.uk_bin_collection import build_ukbcd_args
from custom_components.uk_bin_collection.const import DOMAIN

from .home_assistant import ENTRY_ID, add_entry, refresh, state_of

BIN = "Blue recycling bin"
SENSOR = "sensor.home_blue_recycling_bin"
CHOICES = {"merged_bins": {f"{BIN} (Easter)": BIN}, "keep_known_dates": True}


@pytest.fixture(autouse=True)
def council_list():
    with patch(
        "custom_components.uk_bin_collection.household.async_fetch_councils",
        return_value={},
    ):
        yield


@pytest.fixture
async def home(real_hass, council):
    council.lists(**{BIN: 3})
    return await add_entry(real_hass, options=CHOICES)


def coordinator_of(hass):
    return hass.data[DOMAIN][ENTRY_ID]["coordinator"]


async def ask_for_refresh(hass, **data):
    await hass.services.async_call(DOMAIN, "manual_refresh", data, blocking=True)
    await hass.async_block_till_done()


async def test_the_refresh_action_fetches_again(real_hass, home, council):
    fetches = council.fetches
    await ask_for_refresh(real_hass, entry_id=ENTRY_ID)
    assert council.fetches == fetches + 1


@pytest.mark.parametrize("data", [{}, {"entry_id": "unknown"}])
async def test_the_refresh_action_without_a_real_entry_does_nothing(
    real_hass, home, council, data
):
    fetches = council.fetches
    await ask_for_refresh(real_hass, **data)
    assert council.fetches == fetches


async def test_the_refresh_action_before_setup_has_finished(real_hass, home, council):
    fetches = council.fetches
    with patch.dict(real_hass.data[DOMAIN], {ENTRY_ID: {}}):
        await ask_for_refresh(real_hass, entry_id=ENTRY_ID)
    assert council.fetches == fetches


@pytest.mark.parametrize("stored, used", [(5, 10), ("30", 30), ("soon", 60)])
async def test_a_poor_timeout_is_corrected(real_hass, council, stored, used):
    council.lists(**{BIN: 3})
    await add_entry(real_hass, data={"timeout": stored})
    assert coordinator_of(real_hass).timeout == used


@pytest.mark.parametrize("stored, used", [(0, 12), ("6", 6), ("often", 12)])
async def test_a_poor_update_interval_is_corrected(real_hass, council, stored, used):
    council.lists(**{BIN: 3})
    await add_entry(real_hass, data={"update_interval": stored})
    assert coordinator_of(real_hass).update_interval == timedelta(hours=used)


async def test_a_council_that_never_answers_times_out(real_hass, home, council):
    with patch(
        "custom_components.uk_bin_collection.coordinator.asyncio.wait_for",
        side_effect=TimeoutError,
    ):
        await refresh(real_hass)
    # This household chose to keep its known dates.
    assert state_of(real_hass, SENSOR) == "In 3 days"
    assert coordinator_of(real_hass).showing_saved_dates


async def test_a_reply_that_is_not_json_is_a_failure(real_hass, council):
    council.lists(**{BIN: 3})
    await add_entry(real_hass)
    coordinator = coordinator_of(real_hass)
    with patch.object(coordinator.ukbcd, "run", return_value="<html>"):
        await refresh(real_hass)
    assert state_of(real_hass, SENSOR) == "unavailable"


async def test_a_damaged_history_file_does_not_stop_the_sensors(
    real_hass, council, tmp_path
):
    store = tmp_path / ".storage" / f"{DOMAIN}.{ENTRY_ID}"
    store.parent.mkdir(exist_ok=True)
    store.write_text("{not json")
    council.lists(**{BIN: 3})
    entry = await add_entry(real_hass)
    assert entry.state is ConfigEntryState.LOADED
    assert state_of(real_hass, SENSOR) == "In 3 days"


async def test_reconfigure_keeps_the_choices_made_in_configure(real_hass, home):
    councils = {"RushmoorCouncil": {"wiki_name": "Rushmoor", "uprn": "x"}}
    with patch(
        "custom_components.uk_bin_collection.config_flow.async_fetch_councils",
        return_value=councils,
    ):
        flows = real_hass.config_entries.flow
        form = await flows.async_init(
            DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": ENTRY_ID}
        )
        answers = {"name": "Home", "council": "Rushmoor", "uprn": "2"}
        await flows.async_configure(form["flow_id"], answers)
        await real_hass.async_block_till_done()

    assert home.data["uprn"] == "2"
    assert dict(home.options) == CHOICES
    assert home.state is ConfigEntryState.LOADED


async def test_a_platform_that_will_not_unload_keeps_the_coordinator(real_hass, home):
    with patch.object(
        real_hass.config_entries, "async_forward_entry_unload", return_value=False
    ):
        assert not await real_hass.config_entries.async_unload(ENTRY_ID)
    assert coordinator_of(real_hass)


async def test_an_error_while_unloading_is_reported_as_a_failure(real_hass, home):
    with patch.object(
        real_hass.config_entries,
        "async_forward_entry_unload",
        side_effect=ValueError("never loaded"),
    ):
        assert not await real_hass.config_entries.async_unload(ENTRY_ID)


async def test_another_integrations_repair_is_ignored(real_hass, home):
    ir.async_create_issue(
        real_hass,
        "other",
        "problem",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="problem",
    )
    await real_hass.async_block_till_done()
    assert state_of(real_hass, "binary_sensor.home_bins_action_needed") == "off"


async def test_a_failed_migration_leaves_the_entry_as_it_was(real_hass, council):
    council.lists(**{BIN: 3})
    with patch.object(
        real_hass.config_entries, "async_update_entry", side_effect=ValueError
    ):
        entry = await add_entry(real_hass, version=3)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
    assert entry.version == 3


def test_browser_settings_are_passed_to_the_scraper():
    details = {"council": "X", "url": "u", "web_driver": "http://s:4444/"}
    args = build_ukbcd_args({**details, "headless": True})
    assert "--web_driver=http://s:4444" in args and "--headless" in args
    args = build_ukbcd_args({**details, "web_driver": None, "headless": False})
    assert args[2:] == ["--not-headless"]
