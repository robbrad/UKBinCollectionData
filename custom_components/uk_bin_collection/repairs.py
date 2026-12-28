"""The repair offered when a council's list has a name that may be a known bin."""

import voluptuous as vol
from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant

from .bin_settings import BinSettings
from .merge_step import ConfirmMergeStep, coordinator_for


async def async_create_fix_flow(
    hass: HomeAssistant, issue_id: str, data: dict[str, str]
) -> RepairsFlow:
    return NewBinNameFlow(data["entry_id"], data["name"])


class NewBinNameFlow(ConfirmMergeStep, RepairsFlow):
    """Ask whether a new name is a known bin, and merge them if it is."""

    def __init__(self, entry_id: str, name: str) -> None:
        self._entry_id = entry_id
        self._name = name

    async def async_step_init(self, user_input=None):
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        coordinator = entry and coordinator_for(self.hass, entry)
        if not coordinator:
            return self.async_abort(reason="not_running")
        question = coordinator.household.history.questions.get(self._name)
        if not question:
            return self.async_abort(reason="already_answered")

        self.merge_entry = entry
        self._household = coordinator.household
        self._could_be = question.could_be
        return self.async_show_menu(
            step_id="init",
            menu_options=["same_bin", "different_bin"],
            description_placeholders={"name": self._name},
        )

    async def async_step_different_bin(self, user_input=None):
        await self._household.async_answer(self._name)
        return self.async_create_entry(title="", data={})

    async def async_step_same_bin(self, user_input=None):
        if user_input is None:
            schema = vol.Schema(
                {
                    vol.Required("bin", default=self._could_be[0]): vol.In(
                        self._could_be
                    ),
                    vol.Required("keep_new", default=False): bool,
                }
            )
            return self.async_show_form(
                step_id="same_bin",
                data_schema=schema,
                description_placeholders={"name": self._name},
            )

        settings = BinSettings.from_options(self.merge_entry.options)
        # The bin they chose may itself have been merged into another.
        merged, kept = self._name, settings.bin_for(user_input["bin"])
        if user_input["keep_new"]:
            merged, kept = kept, merged
        self.merge_name = merged
        self.merge_settings = settings.with_merge(merged, kept)
        return await self.async_step_confirm_merge()
