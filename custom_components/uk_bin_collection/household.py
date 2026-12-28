"""One household's history and settings, and what its user needs to act on."""

from dataclasses import dataclass, field

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from .bin_history import BinHistory
from .bin_settings import BinSettings
from .const import DOMAIN
from .councils import async_fetch_councils, missing_details

STORAGE_VERSION = 1
ISSUES_URL = "https://github.com/robbrad/UKBinCollectionData/issues"

NEW_BIN_NAME = "new_bin_name"
DETAILS_MISSING = "details_missing"
COUNCIL_UNAVAILABLE = "council_unavailable"


@dataclass(frozen=True)
class Notice:
    """Something for the user to do, shown in Repairs and by the sensor."""

    reason: str
    issue_id: str
    since: str
    placeholders: dict[str, str]
    # What the repair's fix flow needs. Only a notice with a fix has any.
    fix: dict[str, str] | None = None
    attributes: dict[str, object] = field(default_factory=dict)


def _store(hass: HomeAssistant, entry_id: str) -> Store:
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")


async def async_open_household(hass: HomeAssistant, entry: ConfigEntry) -> "Household":
    """The household for a config entry, with its history loaded."""
    integration = await async_get_integration(hass, DOMAIN)
    household = Household(hass, entry, str(integration.version))
    await household.async_load()
    return household


class Household:
    """Remembers what was fetched for a config entry and keeps its notices up to date."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, version: str) -> None:
        self.hass = hass
        self.entry = entry
        self.version = version
        self.settings = BinSettings.from_options(entry.options)
        self.history = BinHistory()
        self._store = _store(hass, entry.entry_id)

    async def async_load(self) -> None:
        """Load the history. Bins from before there was one count as already known."""
        if stored := await self._store.async_load():
            self.history = BinHistory.from_dict(stored)
        else:
            self.history.remember(registered_bins(self.hass, self.entry.entry_id))
        self.history.remember(self.settings.merged)

    async def async_fetched(self, names: set[str], collections: list[dict]) -> None:
        """Record a successful fetch: the bins with dates, and the council's own data."""
        if self.history.last_success is None:
            # The first fetch says which bins there are; there is no change to ask about.
            self.history.remember(names)
        self.history.record_success(names, collections, dt_util.now(), self.version)
        await self._async_save()

    async def async_failed(self) -> None:
        """Record a failed fetch, and see whether the council now needs more details."""
        self.history.record_failure(dt_util.now())
        if self.history.last_working_version != self.version:
            # It has not worked since the last update, so its needs may have changed.
            councils = await async_fetch_councils()
            # Without the list, what was missing before still is.
            if council := councils.get(self.entry.data.get("council")):
                self.history.missing_details = missing_details(council, self.entry.data)
        await self._async_save()

    async def async_answer(self, name: str) -> None:
        """Record that the user has dealt with a new name."""
        self.history.answer(name)
        await self._async_save()

    async def _async_save(self) -> None:
        await self._store.async_save(self.history.to_dict())
        self._sync_repairs()

    def notices(self) -> list[Notice]:
        """Everything the user could act on, the most urgent first."""
        found = []
        history = self.history
        place = self.entry.title
        failing_since = history.failing_since and history.failing_since.isoformat()

        if history.missing_details:
            found.append(
                Notice(
                    DETAILS_MISSING,
                    self._issue_id(DETAILS_MISSING),
                    failing_since,
                    {"place": place, "details": ", ".join(history.missing_details)},
                    attributes={"missing_details": history.missing_details},
                )
            )
        elif history.failing_too_long(dt_util.now()):
            found.append(
                Notice(
                    COUNCIL_UNAVAILABLE,
                    self._issue_id(COUNCIL_UNAVAILABLE),
                    failing_since,
                    {"place": place, "issues_url": ISSUES_URL},
                )
            )
        for name, question in history.questions.items():
            found.append(
                Notice(
                    NEW_BIN_NAME,
                    self._issue_id(f"{NEW_BIN_NAME}_{name}"),
                    question.since.isoformat(),
                    {
                        "place": place,
                        "name": name,
                        "could_be": ", ".join(question.could_be),
                    },
                    fix={"entry_id": self.entry.entry_id, "name": name},
                    attributes={"new_name": name, "could_be": question.could_be},
                )
            )
        return found

    def unignored_notices(self) -> list[Notice]:
        """The notices that the user has not chosen to ignore in Repairs."""
        registry = ir.async_get(self.hass)

        def ignored(notice: Notice) -> bool:
            issue = registry.async_get_issue(DOMAIN, notice.issue_id)
            return bool(issue and issue.dismissed_version)

        return [notice for notice in self.notices() if not ignored(notice)]

    def _issue_id(self, suffix: str) -> str:
        return f"{self.entry.entry_id}_{suffix}"

    def _sync_repairs(self) -> None:
        """Make Repairs show exactly the current notices for this household."""
        notices = self.notices()
        for notice in notices:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                notice.issue_id,
                data=notice.fix,
                is_fixable=notice.fix is not None,
                severity=ir.IssueSeverity.WARNING,
                translation_key=notice.reason,
                translation_placeholders=notice.placeholders,
            )
        _delete_issues(
            self.hass, self.entry.entry_id, keep={n.issue_id for n in notices}
        )


def _delete_issues(hass: HomeAssistant, entry_id: str, keep: set[str]) -> None:
    for domain, issue_id in list(ir.async_get(hass).issues):
        if (
            domain == DOMAIN
            and issue_id.startswith(f"{entry_id}_")
            and issue_id not in keep
        ):
            ir.async_delete_issue(hass, domain, issue_id)


async def async_forget_household(hass: HomeAssistant, entry_id: str) -> None:
    """Remove everything kept for a config entry that the user has deleted."""
    await _store(hass, entry_id).async_remove()
    _delete_issues(hass, entry_id, keep=set())


def registered_bins(hass: HomeAssistant, entry_id: str) -> list[str]:
    """Every bin that has ever had entities, including ones no longer listed."""
    prefix, suffix = f"{entry_id}_", "_calendar"
    # Each bin has one calendar. Sensor IDs cannot be split into bin and attribute
    # reliably, as either may contain the other's words.
    return sorted(
        item.unique_id[len(prefix) : -len(suffix)]
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry_id)
        if item.domain == "calendar"
    )


def _bin_devices(
    hass: HomeAssistant, entry_id: str, bin_name: str
) -> list[dr.DeviceEntry]:
    """A bin's devices: one for its sensors and one for its calendar."""
    device_id = f"{entry_id}_{bin_name}"
    identifiers = {(DOMAIN, device_id), (DOMAIN, f"{device_id}_calendar")}
    return [
        device
        for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry_id)
        if device.identifiers & identifiers
    ]


def bin_entity_ids(hass: HomeAssistant, entry_id: str, bin_name: str) -> list[str]:
    """The entity IDs that belong to a bin, so a user can check what uses them."""
    registry = er.async_get(hass)
    return sorted(
        item.entity_id
        for device in _bin_devices(hass, entry_id, bin_name)
        for item in er.async_entries_for_device(
            registry, device.id, include_disabled_entities=True
        )
    )


def remove_bin_entities(hass: HomeAssistant, entry_id: str, bin_name: str) -> None:
    """Remove a bin's devices, and with them its entities."""
    for device in _bin_devices(hass, entry_id, bin_name):
        dr.async_get(hass).async_remove_device(device.id)
