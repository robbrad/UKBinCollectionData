"""A sensor that is on while there is something for the user to do."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.issue_registry import (
    EVENT_REPAIRS_ISSUE_REGISTRY_UPDATED,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HouseholdBinCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]
    async_add_entities([ActionNeededSensor(coordinator, config_entry.entry_id)])


class ActionNeededSensor(CoordinatorEntity, BinarySensorEntity):
    """On with the same notices as Repairs, for alerts and dashboards."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HouseholdBinCoordinator, entry_id: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry_id}_action_needed"
        self._attr_name = f"{coordinator.name} Bins Action Needed"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry_id)},
            "name": f"{coordinator.name} Bins",
            "manufacturer": "UK Bin Collection",
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Repairs change without a fetch, for example when the user ignores one.
        self.async_on_remove(
            self.hass.bus.async_listen(
                EVENT_REPAIRS_ISSUE_REGISTRY_UPDATED, self._repairs_changed
            )
        )

    @callback
    def _repairs_changed(self, event) -> None:
        if event.data["domain"] == DOMAIN:
            self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Always, as this matters most while the council cannot be reached."""
        return True

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.household.unignored_notices())

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """The most urgent notice, and how fresh the dates are."""
        household = self.coordinator.household
        attributes = {
            "last_successful_update": household.history.last_success,
            "showing_saved_dates": self.coordinator.showing_saved_dates,
        }
        notices = household.unignored_notices()
        if notices:
            first = notices[0]
            attributes |= {
                "reason": first.reason,
                "since": first.since,
                "notices": len(notices),
                **first.attributes,
            }
        return attributes
