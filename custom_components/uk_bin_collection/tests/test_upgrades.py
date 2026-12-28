"""Moving between versions: old entries upgrade, and new ones survive a rollback."""

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import (
    entity_registry as er,
    issue_registry as ir,
)

from custom_components.uk_bin_collection.const import CONFIG_ENTRY_VERSION, DOMAIN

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

BIN = "Blue recycling bin"
SENSOR = "sensor.home_blue_recycling_bin"
ACTION_NEEDED = "binary_sensor.home_bins_action_needed"


def test_the_entry_version_has_not_been_raised():
    """0.175.0 refuses to load a higher version, so raising it would block a rollback."""
    assert CONFIG_ENTRY_VERSION == 4


@pytest.mark.parametrize(
    "version, stored, interval",
    [
        (1, {}, 12),
        (1, {"update_interval": 6}, 6),
        (2, {"manual_refresh_only": True}, 12),
        (3, {"manual_refresh_only": False}, 12),
        (3, {"manual_refresh_only": True, "update_interval": 24}, 24),
        (4, {"auto_refresh_enabled": False}, 12),
    ],
)
async def test_every_old_entry_loads(real_hass, council, version, stored, interval):
    council.lists(**{BIN: 3})
    entry = await add_entry(
        real_hass,
        version=version,
        data=stored,
        without=("update_interval", "auto_refresh_enabled"),
    )
    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == CONFIG_ENTRY_VERSION
    assert "manual_refresh_only" not in entry.data
    assert entry.data["auto_refresh_enabled"] is (version < 4)
    assert entry.data.get("update_interval", 12) == interval
    assert dict(entry.options) == {}
    assert state_of(real_hass, SENSOR) == "In 3 days"


async def test_a_newer_entry_is_refused_not_damaged(real_hass, council):
    council.lists(**{BIN: 3})
    entry = await add_entry(real_hass, version=5)
    assert entry.state is ConfigEntryState.MIGRATION_ERROR
    assert entry.version == 5


async def test_leftover_sensors_raise_no_questions_on_upgrade(council, tmp_path):
    """Someone who has already been through a changed name has the old sensors still."""
    council.lists(**{BIN: 3, f"{BIN} (Easter)": 4, "Old bin": 5})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass)
    # 0.175.0 kept no history, so an upgrade starts without one.
    (tmp_path / ".storage" / f"{DOMAIN}.{ENTRY_ID}").unlink()

    council.lists(**{BIN: 3, "New bin": 6})
    async with home_assistant(tmp_path) as hass:
        await start_entries(hass)
        assert state_of(hass, ACTION_NEEDED) == "off"
        assert not [key for key in ir.async_get(hass).issues if key[0] == DOMAIN]

        # Nor when the council goes back to a name that already has sensors.
        council.lists(**{f"{BIN} (Easter)": 4, "New bin": 6})
        await refresh(hass)
        assert state_of(hass, ACTION_NEEDED) == "off"


async def test_a_renamed_entity_keeps_its_new_id_through_a_merge(council, tmp_path):
    """Entity IDs that users changed themselves must survive as well."""
    council.lists(**{BIN: 3})
    async with home_assistant(tmp_path) as hass:
        await add_entry(hass)
        er.async_get(hass).async_update_entity(SENSOR, new_entity_id="sensor.recycling")

    council.lists(**{f"{BIN} (Easter)": 8})
    async with home_assistant(tmp_path) as hass:
        entry = await start_entries(hass)
        hass.config_entries.async_update_entry(
            entry, options={"merged_bins": {f"{BIN} (Easter)": BIN}}
        )
        await reload_entry(hass)
        assert state_of(hass, "sensor.recycling") == "In 8 days"


async def test_an_upgrade_adds_one_entity(real_hass, council):
    council.lists(**{BIN: 3})
    await add_entry(real_hass)
    added = [
        unique_id
        for unique_id, item in entities(real_hass).items()
        if item["entity_id"].startswith("binary_sensor.")
    ]
    assert added == [f"{ENTRY_ID}_action_needed"]


@pytest.mark.parametrize("options", [{}, {"merged_bins": {}}, {"unknown": 1}])
async def test_empty_or_unknown_options_change_nothing(real_hass, council, options):
    council.lists(**{BIN: 3})
    entry = await add_entry(real_hass, options=options)
    assert entry.state is ConfigEntryState.LOADED
    assert state_of(real_hass, SENSOR) == "In 3 days"
