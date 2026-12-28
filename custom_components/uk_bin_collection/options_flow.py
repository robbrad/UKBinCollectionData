"""The Configure screen, where users decide how their bins are shown."""

import json

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, OptionsFlow
from homeassistant.helpers.selector import (
    IconSelector,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .bin_settings import BinSettings, is_name_with_note
from .merge_step import (
    ConfirmMergeStep,
    async_reload_later,
    async_save_settings,
    known_names,
)
from .sensor import load_icon_color_mapping

# Saved as these words, in any language: they are what automations read.
BIN_COLOURS = [
    "black",
    "blue",
    "brown",
    "green",
    "grey",
    "orange",
    "pink",
    "purple",
    "red",
    "white",
    "yellow",
]
COLOUR_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=BIN_COLOURS,
        custom_value=True,
        mode=SelectSelectorMode.DROPDOWN,
        translation_key="bin_colour",
    )
)


def _choice(options, multiple=False) -> SelectSelector:
    return SelectSelector(SelectSelectorConfig(options=options, multiple=multiple))


class BinOptionsFlow(ConfirmMergeStep, OptionsFlow):
    """Merge bins, undo merges, and set how each bin is shown.

    Council details such as the address belong to Reconfigure, not here.
    """

    def __init__(self, entry: ConfigEntry) -> None:
        # `OptionsFlow.config_entry` only exists on newer Home Assistant versions.
        self.merge_entry = entry
        self._bin = ""

    @property
    def settings(self) -> BinSettings:
        """As they are now: a repair can change them while this screen is open."""
        return BinSettings.from_options(self.merge_entry.options)

    async def async_step_init(self, user_input=None):
        names = self._names()
        if not names:
            return self.async_abort(reason="no_bins")
        steps = ["appearance", "reliability"]
        if len(self._separate(names)) > 1:
            steps.insert(0, "merge")
        if self.settings.merged:
            steps.insert(1, "undo")
        return self.async_show_menu(step_id="init", menu_options=steps)

    def _names(self) -> list[str]:
        return known_names(self.hass, self.merge_entry)

    def _separate(self, names: list[str]) -> list[str]:
        """The names that have not been merged into another."""
        return [name for name in names if self.settings.bin_for(name) == name]

    async def async_step_merge(self, user_input=None):
        errors = {}
        if user_input is not None:
            self.merge_name = user_input["name"]
            try:
                self.merge_settings = self.settings.with_merge(
                    self.merge_name, user_input["into"]
                )
            except ValueError:
                errors["base"] = "same_bin"
            else:
                return await self.async_step_confirm_merge()

        bins = _choice(self._separate(self._names()))
        schema = vol.Schema({vol.Required("name"): bins, vol.Required("into"): bins})
        return self.async_show_form(step_id="merge", data_schema=schema, errors=errors)

    async def async_step_undo(self, user_input=None):
        errors, placeholders = {}, {"names": ""}
        if user_input is not None:
            names = user_input["names"]
            chosen = self.settings.without_merges(names)
            still_merged = [name for name in names if chosen.bin_for(name) != name]
            if not still_merged:
                return self._save(chosen)
            errors["base"] = "matched_by_note"
            placeholders["names"] = ", ".join(still_merged)
        merges = [
            SelectOptionDict(value=name, label=f"{name} → {into}")
            for name, into in self.settings.merged.items()
        ]
        schema = vol.Schema({vol.Required("names"): _choice(merges, multiple=True)})
        return self.async_show_form(
            step_id="undo",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    async def async_step_reliability(self, user_input=None):
        errors, placeholders = {}, {"names": ""}
        names = self._names()
        chosen = self.settings
        if user_input is not None:
            chosen = BinSettings(
                merged=self.settings.merged,
                match_notes=frozenset(user_input["match_notes"]),
                keep_paused=frozenset(user_input["keep_paused"]),
                keep_dates=user_input["keep_dates"],
            )
            swallowed = self._would_swallow(names, chosen)
            if not swallowed:
                return self._save(chosen)
            errors["match_notes"] = "would_merge"
            placeholders["names"] = ", ".join(swallowed)

        bins = _choice(self._separate(names), multiple=True)
        schema = vol.Schema(
            {
                vol.Required("match_notes", default=sorted(chosen.match_notes)): bins,
                vol.Required("keep_paused", default=sorted(chosen.keep_paused)): bins,
                vol.Required("keep_dates", default=chosen.keep_dates): bool,
            }
        )
        return self.async_show_form(
            step_id="reliability",
            data_schema=schema,
            errors=errors,
            description_placeholders=placeholders,
        )

    def _would_swallow(self, names: list[str], chosen: BinSettings) -> list[str]:
        """Separate bins that newly matched notes would merge without showing a preview."""
        added = chosen.match_notes - self.settings.match_notes
        return [
            name
            for name in self._separate(names)
            if any(is_name_with_note(name, bin_name) for bin_name in added)
        ]

    async def async_step_appearance(self, user_input=None):
        if user_input is not None:
            self._bin = user_input["bin"]
            return await self.async_step_bin_appearance()
        bins = _choice(self._separate(self._names()))
        schema = vol.Schema({vol.Required("bin"): bins})
        return self.async_show_form(step_id="appearance", data_schema=schema)

    async def async_step_bin_appearance(self, user_input=None):
        # Kept as the JSON that Reconfigure edits, so the two always agree.
        entry = self.merge_entry
        mapping = load_icon_color_mapping(entry.data.get("icon_color_mapping", ""))
        current = mapping.get(self._bin, {})
        if user_input is None:
            schema = vol.Schema(
                {
                    vol.Optional("icon"): IconSelector(),
                    vol.Optional("color"): COLOUR_SELECTOR,
                }
            )
            return self.async_show_form(
                step_id="bin_appearance",
                data_schema=self.add_suggested_values_to_schema(schema, current),
                description_placeholders={"bin": self._bin},
            )

        kept = {k: v for k, v in current.items() if k not in ("icon", "color")}
        mapping[self._bin] = {**kept, **{k: v for k, v in user_input.items() if v}}
        if not mapping[self._bin]:
            del mapping[self._bin]
        text = json.dumps(mapping) if mapping else ""
        self.hass.config_entries.async_update_entry(
            entry, data={**entry.data, "icon_color_mapping": text}
        )
        async_reload_later(self.hass, entry)
        return self.async_create_entry(title="", data=dict(entry.options))

    def _save(self, settings: BinSettings):
        options = async_save_settings(self.hass, self.merge_entry, settings)
        return self.async_create_entry(title="", data=options)
