"""Fetches a household's bin collections and works out the next dates."""

import asyncio
import inspect
import json
import logging
from datetime import date, datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from uk_bin_collection.uk_bin_collection.collect_data import UKBinCollectionApp

from .const import LOG_PREFIX
from .household import Household

_LOGGER = logging.getLogger(__name__)


class HouseholdBinCoordinator(DataUpdateCoordinator):
    """Coordinator to manage fetching and updating UK Bin Collection data."""

    # DataUpdateCoordinator only accepts `config_entry` from Home Assistant
    # 2024.11.0 onward - older cores raise TypeError on an unknown kwarg. This
    # integration documents support back to HA 2023.10.0, so only pass it
    # through when the installed core actually supports it; otherwise fall
    # back to the coordinator's own (deprecated but still functional) default
    # of resolving the entry from a ContextVar.
    _SUPPORTS_CONFIG_ENTRY_KWARG = (
        "config_entry" in inspect.signature(DataUpdateCoordinator.__init__).parameters
    )

    def __init__(
        self,
        hass: HomeAssistant,
        ukbcd: UKBinCollectionApp,
        name: str,
        config_entry: ConfigEntry | None = None,
        timeout: int = 60,
        update_interval: timedelta = timedelta(hours=12),
        household: Household | None = None,
    ) -> None:
        """Initialize the data coordinator."""
        extra_kwargs = (
            {"config_entry": config_entry} if self._SUPPORTS_CONFIG_ENTRY_KWARG else {}
        )
        super().__init__(
            hass,
            _LOGGER,
            name="UK Bin Collection Data",
            update_interval=update_interval,
            **extra_kwargs,
        )
        self.ukbcd = ukbcd
        self.name = name
        self.timeout = timeout

        self.household = household
        # Whether the dates shown are saved ones, because the council did not answer.
        self.showing_saved_dates = False
        self._last_good_data = {}
        self.following_collection_dates = {}

        _LOGGER.debug(
            "%s HouseholdBinCoordinator initialized (timeout=%s, update_interval=%s).",
            LOG_PREFIX,
            timeout,
            update_interval,
        )

    @property
    def council_names(self) -> set[str]:
        """The bin names in the council's own words, before any merging."""
        return {item["type"] for item in self.council_collections if item.get("type")}

    @property
    def council_collections(self) -> list[dict]:
        """The last collections fetched, before any merging."""
        return self.household.history.collections if self.household else []

    async def _async_update_data(self) -> dict:
        """Fetch the next collection dates, or say why there are none."""
        try:
            collections, next_dates, following = await self._async_fetch()
        except UpdateFailed:
            if saved := await self._async_saved_dates():
                return saved
            raise

        if not next_dates:
            _LOGGER.warning(
                f"{LOG_PREFIX} No bin data found. Using last known good data."
            )
            saved = await self._async_saved_dates()
            if saved or (self.household and self.household.settings.keep_dates):
                return saved
            if not self._last_good_data:
                _LOGGER.warning(f"{LOG_PREFIX} No previous data to fall back to.")
            return self._last_good_data

        self._last_good_data = next_dates
        self.following_collection_dates = following
        self.showing_saved_dates = False
        if self.household:
            await self.household.async_fetched(
                set(next_dates), _with_full_dates(collections)
            )
        _LOGGER.info(f"{LOG_PREFIX} Bin collection data updated successfully.")
        return next_dates

    async def _async_fetch(self) -> tuple[list[dict], dict, dict]:
        """Get the council's collections, and the next and following date of each bin."""
        _LOGGER.info(
            f"{LOG_PREFIX} Fetching latest bin collection data with timeout={self.timeout}"
        )
        try:
            data = await asyncio.wait_for(
                self.hass.async_add_executor_job(self.ukbcd.run),
                timeout=self.timeout,
            )
            collections = json.loads(data).get("bins", [])
            return collections, *self._next_and_following(collections)
        except asyncio.TimeoutError as exc:
            _LOGGER.error(f"{LOG_PREFIX} Timeout while updating data: {exc}")
            raise UpdateFailed(f"Timeout while updating data: {exc}") from exc
        except json.JSONDecodeError as exc:
            _LOGGER.error(f"{LOG_PREFIX} JSON decode error: {exc}")
            raise UpdateFailed(f"JSON decode error: {exc}") from exc
        except Exception as exc:
            _LOGGER.exception(f"{LOG_PREFIX} Unexpected error: {exc}")
            raise UpdateFailed(f"Unexpected error: {exc}") from exc

    async def _async_saved_dates(self) -> dict:
        """Record a failed fetch. Returns saved dates if the user chose to keep them."""
        if not self.household:
            return {}
        await self.household.async_failed()
        if not self.household.settings.keep_dates:
            return {}
        next_dates, following = self._next_and_following(self.council_collections)
        self.following_collection_dates = following
        self.showing_saved_dates = bool(next_dates)
        return next_dates

    def _next_and_following(self, collections: list[dict]) -> tuple[dict, dict]:
        """The next and second-next dates for each of the user's bins."""
        if self.household:
            collections = self.household.settings.merge(collections)
        data = {"bins": collections}
        return self.process_bin_data(data), self.process_following_bin_data(data)

    @staticmethod
    def _parse_collection_date(collection_date_str: str, bin_type: str, current_date):
        """Parse a collection date, applying the existing year rollover rule."""
        try:
            collection_date = datetime.strptime(collection_date_str, "%d/%m/%Y").date()
        except (ValueError, TypeError) as exc:
            _LOGGER.warning(
                f"{LOG_PREFIX} Invalid date format '{collection_date_str}' for bin type '{bin_type}'. Error: {exc}"
            )
            return None

        if (
            collection_date < current_date
            and current_date.month == 12
            and collection_date.month == 1
        ):
            collection_date = collection_date.replace(year=current_date.year + 1)
            _LOGGER.debug(
                f"{LOG_PREFIX} Corrected rollover year for '{bin_type}' to {collection_date}"
            )

        return collection_date

    @staticmethod
    def process_bin_data(data: dict) -> dict:
        """The next collection date for each bin type."""
        return {bin_type: dates[0] for bin_type, dates in upcoming_dates(data).items()}

    @staticmethod
    def process_following_bin_data(data: dict) -> dict:
        """The second upcoming collection date for each bin type, None if not known."""
        return {
            bin_type: dates[1] if len(dates) > 1 else None
            for bin_type, dates in upcoming_dates(data).items()
        }


def upcoming_dates(data: dict) -> dict[str, list[date]]:
    """Every collection date from today on, in order, for each bin type."""
    today = dt_util.now().date()
    dates_by_type: dict[str, set[date]] = {}
    for item in data.get("bins", []):
        bin_type, text = item.get("type"), item.get("collectionDate")
        if not bin_type or not text:
            _LOGGER.warning(
                f"{LOG_PREFIX} Missing 'type' or 'collectionDate' in bin data: {item}"
            )
            continue
        day = HouseholdBinCoordinator._parse_collection_date(text, bin_type, today)
        if day and day >= today:
            dates_by_type.setdefault(bin_type, set()).add(day)
    return {bin_type: sorted(days) for bin_type, days in dates_by_type.items()}


def _with_full_dates(collections: list[dict]) -> list[dict]:
    """The upcoming collections, with any date's year corrected.

    The correction depends on the day of the fetch, so it must be made before saving.
    """
    return [
        {"type": bin_type, "collectionDate": day.strftime("%d/%m/%Y")}
        for bin_type, days in upcoming_dates({"bins": collections}).items()
        for day in days
    ]


def add_entities_as_they_appear(
    config_entry, coordinator, create_entities, async_add_entities
) -> None:
    """Add what `create_entities` returns now, and after a fetch, anything new in it."""
    added = set()

    @callback
    def add_new() -> None:
        new = [e for e in create_entities() if e.unique_id not in added]
        if new:
            added.update(entity.unique_id for entity in new)
            async_add_entities(new)

    add_new()
    config_entry.async_on_unload(coordinator.async_add_listener(add_new))
