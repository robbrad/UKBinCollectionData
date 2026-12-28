"""The automation in the README must work as written, as people will copy it."""

import pathlib
import re
from unittest.mock import patch

import pytest
import yaml
from homeassistant.core import CoreState
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component

from custom_components.uk_bin_collection.const import DOMAIN

from .home_assistant import (
    ENTRY_ID,
    add_entry,
    home_assistant,
    refresh,
    reload_entry,
)

BIN = "Blue bin"
NEW_NAME = "Blue bin (Easter)"
README = pathlib.Path(__file__).parent.parent / "README.md"


@pytest.fixture(autouse=True)
def council_list():
    needs_number = {"RushmoorCouncil": {"house_number": "1"}}
    with patch(
        "custom_components.uk_bin_collection.household.async_fetch_councils",
        return_value=needs_number,
    ):
        yield


async def add_automation(hass) -> list[str]:
    """Load the README's automation. Returns the messages it sends, as they come."""
    messages = []
    hass.services.async_register(
        "notify", "notify", lambda call: messages.append(call.data["message"])
    )
    blocks = re.findall(r"```yaml\n(.*?)```", README.read_text(), re.DOTALL)
    config = next(yaml.safe_load(b) for b in blocks if "Bins need attention" in b)
    assert await async_setup_component(hass, "automation", config)
    await hass.async_block_till_done()
    return messages


async def test_it_tells_once_about_a_new_name(real_hass, council):
    council.lists(**{BIN: 3})
    await add_entry(real_hass)
    messages = await add_automation(real_hass)
    await refresh(real_hass)
    assert messages == []

    council.lists(**{NEW_NAME: 4})
    await refresh(real_hass)
    await refresh(real_hass)
    await reload_entry(real_hass)
    assert len(messages) == 1
    assert "new bin name" in messages[0] and "more details" not in messages[0]


@pytest.mark.parametrize("ignored", [False, True])
async def test_it_tells_about_a_problem_found_while_starting(
    council, tmp_path, ignored
):
    council.goes_down()
    async with home_assistant(tmp_path) as hass:
        hass.set_state(CoreState.not_running)
        messages = await add_automation(hass)
        await add_entry(hass)
        if ignored:
            issue_id = f"{ENTRY_ID}_details_missing"
            ir.async_ignore_issue(hass, DOMAIN, issue_id, True)
        # Automations only start now, after the notice has appeared.
        await hass.async_start()
        await hass.async_block_till_done()
    assert len(messages) == (0 if ignored else 1)
    assert ignored or "more details" in messages[0]
