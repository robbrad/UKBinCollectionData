"""Fetches a household's bin collections and works out the next dates."""

import asyncio
import inspect
import json
import logging
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from uk_bin_collection.uk_bin_collection.collect_data import UKBinCollectionApp

from .const import LOG_PREFIX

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

        self._last_good_data = {}
        self.following_collection_dates = {}

        _LOGGER.debug(
            "%s HouseholdBinCoordinator initialized (timeout=%s, update_interval=%s).",
            LOG_PREFIX,
            timeout,
            update_interval,
        )

    async def _async_update_data(self) -> dict:
        """Fetch and process the latest bin collection data."""
        _LOGGER.debug(f"{LOG_PREFIX} _async_update_data called.")
        _LOGGER.info(
            f"{LOG_PREFIX} Fetching latest bin collection data with timeout={self.timeout}"
        )

        try:
            data = await asyncio.wait_for(
                self.hass.async_add_executor_job(self.ukbcd.run),
                timeout=self.timeout,
            )
            _LOGGER.debug("%s Raw bin data fetched from ukbcd.run().", LOG_PREFIX)

            parsed_data = json.loads(data)
            _LOGGER.debug("%s JSON response parsed successfully.", LOG_PREFIX)

            processed_data = self.process_bin_data(parsed_data)
            following_data = self.process_following_bin_data(parsed_data)

            if not processed_data:
                _LOGGER.warning(
                    f"{LOG_PREFIX} No bin data found. Using last known good data."
                )
                if self._last_good_data:
                    return self._last_good_data
                else:
                    _LOGGER.warning(f"{LOG_PREFIX} No previous data to fall back to.")
                    return {}

            self._last_good_data = processed_data
            self.following_collection_dates = following_data
            _LOGGER.debug(
                "%s Processed %d bin collection entries.",
                LOG_PREFIX,
                len(processed_data),
            )

            _LOGGER.info(f"{LOG_PREFIX} Bin collection data updated successfully.")
            return processed_data

        except asyncio.TimeoutError as exc:
            _LOGGER.error(f"{LOG_PREFIX} Timeout while updating data: {exc}")
            raise UpdateFailed(f"Timeout while updating data: {exc}") from exc
        except json.JSONDecodeError as exc:
            _LOGGER.error(f"{LOG_PREFIX} JSON decode error: {exc}")
            raise UpdateFailed(f"JSON decode error: {exc}") from exc
        except Exception as exc:
            _LOGGER.exception(f"{LOG_PREFIX} Unexpected error: {exc}")
            raise UpdateFailed(f"Unexpected error: {exc}") from exc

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
        """Process raw data to determine the next collection dates."""
        _LOGGER.debug("%s Processing bin collection response.", LOG_PREFIX)

        current_date = dt_util.now().date()
        next_collection_dates = {}

        bins = data.get("bins", [])
        _LOGGER.debug("%s Bins found: %d", LOG_PREFIX, len(bins))
        for bin_data in bins:
            bin_type = bin_data.get("type")
            collection_date_str = bin_data.get("collectionDate")
            _LOGGER.debug("%s Processing a bin collection entry.", LOG_PREFIX)

            if not bin_type or not collection_date_str:
                _LOGGER.warning(
                    f"{LOG_PREFIX} Missing 'type' or 'collectionDate' in bin data: {bin_data}"
                )
                continue

            collection_date = HouseholdBinCoordinator._parse_collection_date(
                collection_date_str, bin_type, current_date
            )
            if collection_date is None:
                continue

            existing_date = next_collection_dates.get(bin_type)
            if collection_date >= current_date and (
                not existing_date or collection_date < existing_date
            ):
                next_collection_dates[bin_type] = collection_date
                _LOGGER.debug(
                    f"{LOG_PREFIX} Updated next collection for '{bin_type}' to {collection_date}"
                )

        _LOGGER.debug(
            f"{LOG_PREFIX} Final next_collection_dates={next_collection_dates}"
        )
        return next_collection_dates

    @staticmethod
    def process_following_bin_data(data: dict) -> dict:
        """Return the second upcoming collection date for each bin type."""
        current_date = dt_util.now().date()
        dates_by_type = {}

        for bin_data in data.get("bins", []):
            bin_type = bin_data.get("type")
            collection_date_str = bin_data.get("collectionDate")
            if not bin_type or not collection_date_str:
                _LOGGER.warning(
                    f"{LOG_PREFIX} Missing 'type' or 'collectionDate' in bin data: {bin_data}"
                )
                continue

            collection_date = HouseholdBinCoordinator._parse_collection_date(
                collection_date_str, bin_type, current_date
            )
            if collection_date is None or collection_date < current_date:
                continue

            dates_by_type.setdefault(bin_type, set()).add(collection_date)

        following_dates = {
            bin_type: sorted(dates)[1] if len(dates) > 1 else None
            for bin_type, dates in dates_by_type.items()
        }
        _LOGGER.debug(
            f"{LOG_PREFIX} Final following_collection_dates={following_dates}"
        )
        return following_dates
