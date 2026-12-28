"""Run the integration on a real Home Assistant core, with a pretend council.

Most tests here mock Home Assistant, which cannot show what an upgrade does to someone's
entities. These helpers start the real core on a config folder, so a test can also stop
it and start it again on the same folder, as a restart, an upgrade or a rollback would.

pytest-homeassistant-custom-component is not used because it blocks network access for
every test in the environment, including the live council suite.
"""

import json
import pathlib
from contextlib import asynccontextmanager
from datetime import timedelta
from types import MappingProxyType
from unittest.mock import MagicMock, patch

from homeassistant import auth, config_entries, loader
from homeassistant.bootstrap import async_load_base_functionality
from homeassistant.const import EVENT_HOMEASSISTANT_START
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import entity_registry, frame
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util

import custom_components
from custom_components.uk_bin_collection.const import DOMAIN

ENTRY_ID = "entry1"
APP = "uk_bin_collection.uk_bin_collection.collect_data.UKBinCollectionApp"

ENTRY_DATA = {
    "name": "Home",
    "council": "RushmoorCouncil",
    "url": "https://example.test",
    "uprn": "1",
    "postcode": "GU14 7JU",
    "timeout": 60,
    "update_interval": 12,
    "auto_refresh_enabled": True,
    "icon_color_mapping": "",
}


@asynccontextmanager
async def home_assistant(config_dir: pathlib.Path):
    """Start Home Assistant on `config_dir`, and stop it properly afterwards."""
    frame_hass = frame._hass.hass
    time_zone = dt_util.get_default_time_zone()
    hass = HomeAssistant(str(config_dir))
    hass.config.skip_pip = True
    await hass.config.async_set_time_zone("Europe/London")
    hass.config_entries = config_entries.ConfigEntries(hass, {})

    loader.async_setup(hass)
    await async_load_base_functionality(hass)
    hass.auth = await auth.auth_manager_from_config(hass, [], [])
    hass.data[loader.DATA_CUSTOM_COMPONENTS] = {
        DOMAIN: loader.Integration.resolve_from_root(hass, custom_components, DOMAIN)
    }
    # The calendar needs a web server; pretend, rather than open a port in a test.
    hass.http = MagicMock()
    hass.config.components.add("http")
    hass.set_state(CoreState.running)
    try:
        yield hass
    finally:
        await hass.async_stop(force=True)
        frame._hass.hass = frame_hass
        dt_util.set_default_time_zone(time_zone)


class Council:
    """A council website whose answer a test can change."""

    def __init__(self):
        self.bins: list[dict] = []
        self.error: Exception | None = None
        self.fetches = 0

    def lists(self, **days_by_bin: int) -> None:
        """Answer with these bins; `lists(**{"Blue bin": 3})` is due in three days."""
        self.lists_dates([(name, days) for name, days in days_by_bin.items()])

    def lists_dates(self, collections: list[tuple[str, int]]) -> None:
        """Answer with these (bin, days from today) pairs; a bin may repeat."""
        self.error = None
        self.bins = [
            {
                "type": name,
                "collectionDate": (
                    dt_util.now().date() + timedelta(days=days)
                ).strftime("%d/%m/%Y"),
            }
            for name, days in collections
        ]

    def goes_down(self) -> None:
        self.error = ConnectionError("council site is down")

    def _run(self) -> str:
        self.fetches += 1
        if self.error:
            raise self.error
        return json.dumps({"bins": self.bins})

    def patched(self):
        return patch.multiple(
            APP, run=lambda _app: self._run(), set_args=lambda _app, _args: None
        )


async def add_entry(
    hass, *, version=4, data=None, options=None, entry_id=ENTRY_ID, without=()
):
    """Add a config entry as Home Assistant would have stored it, and set it up.

    `without` names standard details that an older version did not store.
    """
    standard = {k: v for k, v in ENTRY_DATA.items() if k not in without}
    entry = config_entries.ConfigEntry(
        data={**standard, **(data or {})},
        discovery_keys=MappingProxyType({}),
        domain=DOMAIN,
        entry_id=entry_id,
        minor_version=1,
        options=options or {},
        source=config_entries.SOURCE_USER,
        subentries_data=None,
        title=(data or {}).get("name", "Home"),
        unique_id=None,
        version=version,
    )
    await hass.config_entries.async_add(entry)
    await hass.async_block_till_done()
    return entry


async def start_entries(hass):
    """Set up the entries already stored in the config folder, as a restart does."""
    await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()
    # Home Assistant now gives entities that nothing has set up an unavailable state.
    hass.bus.async_fire(EVENT_HOMEASSISTANT_START)
    await hass.async_block_till_done()
    return hass.config_entries.async_get_entry(ENTRY_ID)


async def refresh(hass):
    """Fetch from the council now, as the 12-hourly update does."""
    await hass.data[DOMAIN][ENTRY_ID]["coordinator"].async_refresh()
    await hass.async_block_till_done()


async def reload_entry(hass):
    await hass.config_entries.async_reload(ENTRY_ID)
    await hass.async_block_till_done()


def entities(hass) -> dict[str, dict]:
    """Every registered entity, by unique ID, with what a dashboard would show."""
    registry = entity_registry.async_get(hass)
    found = {}
    for item in entity_registry.async_entries_for_config_entry(registry, ENTRY_ID):
        state = hass.states.get(item.entity_id)
        found[item.unique_id] = {
            "entity_id": item.entity_id,
            "state": state and state.state,
            "attributes": state
            and json.loads(json.dumps(dict(state.attributes), default=str)),
        }
    return found


def state_of(hass, entity_id: str) -> str | None:
    state = hass.states.get(entity_id)
    return state and state.state
