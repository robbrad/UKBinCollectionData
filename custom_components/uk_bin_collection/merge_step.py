"""The last step of a merge, shared by Configure and by the repair for a new name."""

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback

from .bin_settings import BinSettings
from .const import DOMAIN
from .coordinator import HouseholdBinCoordinator, upcoming_dates
from .household import bin_entity_ids, registered_bins, remove_bin_entities

REMOVE_OLD = "remove_old"
DATES_SHOWN = 4


def coordinator_for(
    hass: HomeAssistant, entry: ConfigEntry
) -> HouseholdBinCoordinator | None:
    """The entry's coordinator, or None while the entry is not running."""
    return hass.data.get(DOMAIN, {}).get(entry.entry_id, {}).get("coordinator")


def known_names(hass: HomeAssistant, entry: ConfigEntry) -> list[str]:
    """Every name a user might recognise: their sensors, and the council's list now."""
    settings = BinSettings.from_options(entry.options)
    names = {*registered_bins(hass, entry.entry_id), *settings.merged}
    names.update(settings.merged.values())
    if coordinator := coordinator_for(hass, entry):
        names.update(coordinator.council_names)
    return sorted(names)


@callback
def async_save_settings(
    hass: HomeAssistant, entry: ConfigEntry, settings: BinSettings
) -> dict:
    """Store the settings and reload the entry in the background. Returns the options.

    The reload fetches from the council, which can take a minute, so a form must not
    wait for it.
    """
    options = {**entry.options, **settings.to_options()}
    hass.config_entries.async_update_entry(entry, options=options)
    async_reload_later(hass, entry)
    return options


@callback
def async_reload_later(hass: HomeAssistant, entry: ConfigEntry) -> None:
    hass.async_create_task(hass.config_entries.async_reload(entry.entry_id))


class ConfirmMergeStep:
    """Shows what a merge would do, and makes it if the user agrees."""

    merge_entry: ConfigEntry
    merge_settings: BinSettings
    merge_name: str

    async def async_step_confirm_merge(self, user_input=None):
        entry, settings, name = (
            self.merge_entry,
            self.merge_settings,
            self.merge_name,
        )
        if user_input is None:
            return self.async_show_form(
                step_id="confirm_merge",
                data_schema=vol.Schema({vol.Required(REMOVE_OLD, default=False): bool}),
                description_placeholders=self._preview(),
            )

        if coordinator := coordinator_for(self.hass, entry):
            await self._async_answer_questions(coordinator.household)
        if user_input[REMOVE_OLD]:
            remove_bin_entities(self.hass, entry.entry_id, name)
        options = async_save_settings(self.hass, entry, settings)
        return self.async_create_entry(title="", data=options)

    async def _async_answer_questions(self, household) -> None:
        """Stop asking about both names, whichever of them keeps its sensors."""
        for name in (self.merge_name, self.merge_settings.bin_for(self.merge_name)):
            await household.async_answer(name)

    def _preview(self) -> dict[str, str]:
        settings = self.merge_settings
        kept = settings.bin_for(self.merge_name)
        coordinator = coordinator_for(self.hass, self.merge_entry)
        collections = coordinator.council_collections if coordinator else []
        dates = upcoming_dates({"bins": settings.merge(collections)}).get(kept, [])
        names = [
            name
            for name in known_names(self.hass, self.merge_entry)
            if settings.bin_for(name) == kept
        ]
        old_ids = bin_entity_ids(self.hass, self.merge_entry.entry_id, self.merge_name)
        return {
            "kept": kept,
            "names": _as_list(names),
            "dates": _as_list(day.strftime("%d/%m/%Y") for day in dates[:DATES_SHOWN]),
            "old_entities": _as_list(f"`{entity_id}`" for entity_id in old_ids),
        }


def _as_list(items) -> str:
    return "\n".join(f"- {item}" for item in items) or "- None"
