"""What has been fetched for a household so far, kept between restarts.

This is how the integration notices that a bin's name has changed, or that the council
has been failing for a while. It only records and asks; it never changes a bin.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from .bin_settings import is_name_with_note

# A bin not listed for longer than this is taken to be retired, not renamed. It covers a
# garden waste service that stops for the winter.
RECENTLY_LISTED = timedelta(days=180)
# With the default 12-hourly update, this is the third failure in a row.
FAILING_TOO_LONG = timedelta(hours=24)


@dataclass
class Question:
    """A new name that might be one of the bins already known."""

    could_be: list[str]
    since: datetime


@dataclass
class BinHistory:
    """Names, last collections and failures. Save it after each change."""

    # Bin -> the day it was last listed, or None if only known from before.
    last_listed: dict[str, date | None] = field(default_factory=dict)
    questions: dict[str, Question] = field(default_factory=dict)
    collections: list[dict] = field(default_factory=list)
    last_success: datetime | None = None
    # The integration version that last worked for this household.
    last_working_version: str | None = None
    failing_since: datetime | None = None
    # Entry fields that the council needs and the entry does not have.
    missing_details: list[str] = field(default_factory=list)

    def remember(self, names) -> None:
        """Treat these names as already known, so nothing is asked about them."""
        for name in names:
            self.last_listed.setdefault(name, None)

    def record_success(
        self, names: set[str], collections: list[dict], now: datetime, version: str
    ) -> None:
        """Note what the council listed, and ask about a name that may be a known bin."""
        for name in self.questions.keys() - names:
            # The council has stopped using it, so there is nothing left to answer.
            # Forget it, to ask again if it comes back.
            del self.questions[name]
            self.last_listed.pop(name, None)

        new_names = sorted(names - self.last_listed.keys())
        for name in new_names:
            if could_be := self._could_be(name, names, now.date()):
                self.questions[name] = Question(could_be, now)

        self.last_listed.update(dict.fromkeys(names, now.date()))
        self.collections = collections
        self.last_success = now
        self.last_working_version = version
        self.failing_since = None
        self.missing_details = []

    def _could_be(self, name: str, listed: set[str], today: date) -> list[str]:
        """Known bins that `name` may be, the likeliest first."""
        same_but_for_a_note = {
            known
            for known in self.last_listed
            if is_name_with_note(name, known) or is_name_with_note(known, name)
        }
        gone_missing = {
            known
            for known, day in self.last_listed.items()
            if day and today - day <= RECENTLY_LISTED and known not in listed
        }
        return sorted(same_but_for_a_note) + sorted(gone_missing - same_but_for_a_note)

    def answer(self, name: str) -> None:
        """Stop asking about a name. It stays known, so it is not asked about again."""
        self.questions.pop(name, None)

    def record_failure(self, now: datetime) -> None:
        self.failing_since = self.failing_since or now

    def failing_too_long(self, now: datetime) -> bool:
        if not self.failing_since:
            return False
        # Subtracting local times would be an hour out when the clocks change.
        seconds = now.timestamp() - self.failing_since.timestamp()
        return seconds >= FAILING_TOO_LONG.total_seconds()

    def to_dict(self) -> dict:
        def text(moment):
            return moment and moment.isoformat()

        return {
            "last_listed": {n: text(day) for n, day in self.last_listed.items()},
            "questions": {
                name: {"could_be": q.could_be, "since": text(q.since)}
                for name, q in self.questions.items()
            },
            "collections": self.collections,
            "last_success": text(self.last_success),
            "last_working_version": self.last_working_version,
            "failing_since": text(self.failing_since),
            "missing_details": self.missing_details,
        }

    @classmethod
    def from_dict(cls, stored: dict) -> "BinHistory":
        def moment(text):
            return datetime.fromisoformat(text) if text else None

        return cls(
            last_listed={
                name: date.fromisoformat(day) if day else None
                for name, day in stored["last_listed"].items()
            },
            questions={
                name: Question(q["could_be"], moment(q["since"]))
                for name, q in stored["questions"].items()
            },
            collections=stored["collections"],
            last_success=moment(stored["last_success"]),
            last_working_version=stored["last_working_version"],
            failing_since=moment(stored["failing_since"]),
            missing_details=stored["missing_details"],
        )
