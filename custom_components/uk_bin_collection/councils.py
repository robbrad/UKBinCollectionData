"""The published list of councils and the details each one needs."""

import json
import logging
from typing import Any

import aiohttp

from .const import INPUT_JSON_URL

_LOGGER = logging.getLogger(__name__)

# Setting up waits for this while a council is failing, so it must not take long.
FETCH_TIMEOUT = aiohttp.ClientTimeout(total=20)

# Config entry field -> the input.json key that says a council needs it.
COUNCIL_DETAILS = {
    "uprn": "uprn",
    "postcode": "postcode",
    "number": "house_number",
}

WIKI_URL = "https://github.com/robbrad/UKBinCollectionData/wiki/Councils"


async def async_fetch_councils() -> dict[str, Any]:
    """Fetch the councils by key, with aliases, sorted. Empty if it cannot be fetched."""
    try:
        async with aiohttp.ClientSession(timeout=FETCH_TIMEOUT) as session:
            async with session.get(INPUT_JSON_URL) as response:
                response.raise_for_status()
                original_data = json.loads(await response.text())
    except Exception as e:
        _LOGGER.exception("Error fetching council data: %s", e)
        return {}

    councils = {}
    for key, value in original_data.items():
        councils[key] = value
        for alias in value.get("supported_councils", []):
            councils[alias] = {
                **value,
                "original_parser": key,
                "wiki_name": (
                    f"{alias.replace('Council', ' Council')} (via Google Calendar)"
                ),
            }
    _LOGGER.debug("Loaded and sorted %d councils (with aliases)", len(councils))
    return dict(sorted(councils.items()))


def missing_details(council_info: dict[str, Any], entry_data: dict) -> list[str]:
    """The entry fields that the council needs and the entry does not have.

    One left blank is not missing: the user has seen it, and some councils can do
    without one of the details they ask for.
    """
    return [
        field
        for field, council_key in COUNCIL_DETAILS.items()
        if council_key in council_info and entry_data.get(field) is None
    ]


def council_settings(council: str, council_info: dict[str, Any]) -> dict[str, Any]:
    """What an entry for this council must store, besides what the user types."""
    settings = {"council": council}
    if "original_parser" in council_info:
        settings["original_parser"] = council_info["original_parser"]
    if council_info.get("skip_get_url"):
        settings["skip_get_url"] = True
        settings["url"] = council_info.get("url", "")
    return settings


def council_help(council_info: dict[str, Any]) -> str:
    """How to fill in this council's details, as Markdown."""
    return council_info.get("wiki_note") or f"See [the council's notes]({WIKI_URL})."
