"""What a user has chosen about their bins, kept in the config entry's options.

The council's own names are only changed by a choice made here. An entry without any of
these options behaves exactly as it did before they existed.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace

OPTION_MERGED = "merged_bins"
OPTION_MATCH_NOTES = "match_notes"
OPTION_KEEP_PAUSED = "keep_paused_bins"
OPTION_KEEP_DATES = "keep_known_dates"


def is_name_with_note(name: str, bin_name: str) -> bool:
    """Whether `name` is `bin_name` with a note after it, as in "Blue bin (Easter)"."""
    return name.startswith(bin_name) and bool(
        re.fullmatch(r"\s*\(.*\)\s*", name[len(bin_name) :])
    )


@dataclass(frozen=True)
class BinSettings:
    """The choices, with each change returned as a new object."""

    # Council's name -> the bin it belongs to. The bin's sensors are the ones kept.
    merged: Mapping[str, str] = field(default_factory=dict)
    # Bins whose name with any note in brackets after it is still that bin.
    match_notes: frozenset[str] = frozenset()
    # Bins that keep their sensors after a restart while nothing is scheduled.
    keep_paused: frozenset[str] = frozenset()
    # Whether to show the last dates fetched while the council cannot be reached.
    keep_dates: bool = False

    @classmethod
    def from_options(cls, options: Mapping[str, object]) -> "BinSettings":
        return cls(
            merged=dict(options.get(OPTION_MERGED) or {}),
            match_notes=frozenset(options.get(OPTION_MATCH_NOTES) or ()),
            keep_paused=frozenset(options.get(OPTION_KEEP_PAUSED) or ()),
            keep_dates=bool(options.get(OPTION_KEEP_DATES)),
        )

    def to_options(self) -> dict[str, object]:
        return {
            OPTION_MERGED: dict(self.merged),
            OPTION_MATCH_NOTES: sorted(self.match_notes),
            OPTION_KEEP_PAUSED: sorted(self.keep_paused),
            OPTION_KEEP_DATES: self.keep_dates,
        }

    def bin_for(self, name: str) -> str:
        """The bin that a council's name belongs to: itself, unless the user said so."""
        if name in self.merged:
            return self.merged[name]
        noted = [b for b in self.match_notes if is_name_with_note(name, b)]
        if not noted:
            return name
        closest = max(noted, key=len)
        return self.merged.get(closest, closest)

    def merge(self, bins: Iterable[dict]) -> list[dict]:
        """The council's collections, each under the bin it belongs to."""
        return [
            {**item, "type": self.bin_for(item["type"])} if item.get("type") else item
            for item in bins
        ]

    def with_merge(self, name: str, into: str) -> "BinSettings":
        """Merge `name` into another bin, bringing along anything already merged into it."""
        into = self.bin_for(into)
        if name == into:
            raise ValueError(f"{name!r} already belongs to that bin")

        def moved(names: frozenset[str]) -> frozenset[str]:
            return frozenset(into if n == name else n for n in names)

        merged = {n: into if b == name else b for n, b in self.merged.items()}
        return replace(
            self, merged={**merged, name: into}, keep_paused=moved(self.keep_paused)
        )

    def without_merges(self, names: Iterable[str]) -> "BinSettings":
        """Undo merges, so each of these names is its own bin again."""
        undone = set(names)
        return replace(
            self, merged={n: b for n, b in self.merged.items() if n not in undone}
        )
