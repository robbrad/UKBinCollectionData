"""Tries a council's details before they are saved, and shows what was found.

Without this, a wrong UPRN is only noticed as an entry that never finishes setting up.
"""

import asyncio
import json
from datetime import date

from homeassistant.core import HomeAssistant

from uk_bin_collection.uk_bin_collection.collect_data import UKBinCollectionApp

from .coordinator import upcoming_dates

LONGEST_PROBLEM = 300


class NothingFound(Exception):
    """The details gave no collections. The message says why, for the user to read."""


async def async_find_bins(
    hass: HomeAssistant, args: list[str], timeout: int
) -> dict[str, list[date]]:
    """The upcoming dates of each bin that these scraper arguments give."""

    def run() -> str:
        app = UKBinCollectionApp()
        app.set_args(args)
        return app.run()

    try:
        reply = await asyncio.wait_for(hass.async_add_executor_job(run), timeout)
        found = upcoming_dates(json.loads(reply))
    except TimeoutError as err:
        raise NothingFound(f"No answer within {timeout} seconds.") from err
    except Exception as err:
        # A scraper can fail in any way, and none of them should end the setup.
        reason = " ".join(str(err).split()) or type(err).__name__
        raise NothingFound(reason[:LONGEST_PROBLEM]) from err
    if not found:
        raise NothingFound("The council answered, but listed no upcoming collections.")
    return found


class CheckDetailsSteps:
    """Flow steps that try `self.data`, then offer to save it or go back.

    The flow supplies `async_step_edit_details` and `async_step_save`.
    """

    data: dict
    _search: asyncio.Task | None = None
    _found: dict[str, list[date]]
    _problem = ""

    def scraper_args(self) -> list[str]:
        raise NotImplementedError

    async def async_step_check_details(self, user_input=None):
        """Show progress while the council is asked, which can take a minute."""
        if self._search is None:
            self._search = self.hass.async_create_task(
                async_find_bins(
                    self.hass, self.scraper_args(), self.data.get("timeout", 60)
                )
            )
        elif self._search.done():
            search, self._search = self._search, None
            try:
                self._found = search.result()
            except NothingFound as err:
                self._problem = str(err)
                return self.async_show_progress_done(next_step_id="not_found")
            return self.async_show_progress_done(next_step_id="found")
        return self.async_show_progress(
            step_id="check_details",
            progress_action="check_details",
            progress_task=self._search,
        )

    async def async_step_found(self, user_input=None):
        bins = "\n".join(
            f"- **{name}**: {dates[0]:%d/%m/%Y}"
            for name, dates in sorted(self._found.items())
        )
        return self.async_show_menu(
            step_id="found",
            menu_options=["save", "edit_details"],
            description_placeholders={"bins": bins},
        )

    async def async_step_not_found(self, user_input=None):
        return self.async_show_menu(
            step_id="not_found",
            menu_options=["edit_details", "save"],
            description_placeholders={"problem": self._problem},
        )
