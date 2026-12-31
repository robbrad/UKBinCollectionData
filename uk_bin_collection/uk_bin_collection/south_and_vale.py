"""Bin days for South Oxfordshire and Vale of White Horse, which share one service."""

from datetime import date, datetime, timedelta

import requests

from uk_bin_collection.uk_bin_collection.common import date_format, is_holiday

API_URL = "https://forms.southandvale.gov.uk/api/property/bins/{uprn}"
REQUEST_TIMEOUT = 30


def week_has_bank_holiday(collection_date: date) -> bool:
    """True if an English bank holiday falls Monday to Friday of that week.

    A bank holiday shifts every collection in its week, not just the day
    itself, so the whole working week is checked.
    """
    monday = collection_date - timedelta(days=collection_date.weekday())
    return any(
        is_holiday(
            datetime.combine(monday + timedelta(days=offset), datetime.min.time())
        )
        for offset in range(5)
    )


def in_christmas_period(collection_date: date) -> bool:
    """True from 24 December to 17 January, when collections run late for
    weeks after the last bank holiday.

    The council's 2026/27 leaflet revises every collection from 25 December
    to 15 January (two days late until 9 January, one day late the week
    after), and 2025/26 returned to normal on 12 January. No bank holiday
    falls in those January weeks, so the week check alone does not see them.
    """
    return (collection_date.month == 12 and collection_date.day >= 24) or (
        collection_date.month == 1 and collection_date.day <= 17
    )


def next_collection(collection_date: date, today: date) -> date | None:
    """The date itself, or if it has passed, the next one in the fortnightly cycle.

    The service publishes the current fortnight, so a bin already collected this
    fortnight has a date in the past. None if the next date lands where the council
    collects on a different day: only the service knows which, so the bin is left out
    until the service shows it rather than published as a guess. Only where the date
    lands matters, as the cycle resumes on the usual day after a holiday.
    """
    if collection_date >= today:
        return collection_date
    while collection_date < today:
        collection_date += timedelta(days=14)
    if week_has_bank_holiday(collection_date) or in_christmas_period(collection_date):
        return None
    return collection_date


def get_bins(uprn: str, bin_names: dict[str, str]) -> dict:
    """The property's next collections, in the common output format.

    bin_names maps the service's bin_type to the name to publish; other types are left out.
    """
    response = requests.get(
        API_URL.format(uprn=uprn),
        headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    body = response.json()
    weeks = (body.get("setData") or {}).get("week")
    if not weeks:
        raise ValueError(
            f"The council has no bin days for UPRN {uprn}. "
            f"{body.get('setMessage') or 'Please check the UPRN.'}"
        )

    today = datetime.now().date()
    upcoming, already_collected = set(), set()
    for week in weeks:
        for day in week["day"]:
            published = datetime.strptime(day["collection_date"], "%d/%m/%Y").date()
            for bin_ in day["bins"]:
                name = bin_names.get(bin_["bin_type"])
                # "N": not collected that day, e.g. garden waste over Christmas
                if not name or bin_["allow_collection"] != "Y":
                    continue
                if published >= today:
                    upcoming.add((published, name))
                else:
                    already_collected.add((published, name))

    # Food waste is weekly: roll a past date forward only if no later one is published
    published_names = {name for _, name in upcoming}
    for published, name in already_collected:
        following = next_collection(published, today)
        if name not in published_names and following:
            upcoming.add((following, name))

    return {
        "bins": [
            {"type": name, "collectionDate": when.strftime(date_format)}
            for when, name in sorted(upcoming)
        ]
    }
