import html
import logging
import time

from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

_LOGGER = logging.getLogger(__name__)

BASE_URL = "https://lewisham.gov.uk"
COLLECTION_PAGE_URL = (
    f"{BASE_URL}/myservices/recycling-and-rubbish/your-bins/collection"
)
ROUNDS_INFORMATION_PATH = "/api/roundsinformation"
# Home Assistant drops the whole update after 60 seconds by default, so the optional
# holiday lookup (up to 10 seconds each to connect and to read) must start by now.
HOLIDAY_LOOKUP_CUTOFF_SECONDS = 30
# Identifies the "rounds information" widget on the collection page in Lewisham's
# CMS (Sitecore). The site's JS calls this same endpoint+id to render the
# schedule text, so we call it directly instead of driving a browser.
ROUNDS_INFORMATION_ITEM_GUID = "{23423835-d2a6-41b1-9637-29e5e8cc2df7}"

_DAY_PATTERN = re.compile(
    r"on\s*(?P<day>Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)",
    re.IGNORECASE,
)
_NEXT_DATE_PATTERN = re.compile(
    r"your\s+next\s+collection\s+date\s+is\s*(?P<date>\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)


def _parse_table_date(text, today):
    """
    Parse a date from the holiday table, e.g. "Friday 25 December". The table
    leaves out the year, so pick the nearby year in which the weekday matches.
    """
    text = re.sub(r"\(.*?\)|,", " ", remove_ordinal_indicator_from_date_string(text))
    text = " ".join(text.split())
    weekday = text.split(" ")[0].lower()
    years = (today.year, today.year + 1, today.year - 1)
    for value in (text, *(f"{text} {year}" for year in years)):
        try:
            candidate = datetime.strptime(value, "%A %d %B %Y").date()
        except ValueError:
            continue
        # strptime accepts a weekday that doesn't belong to the date.
        if candidate.strftime("%A").lower() == weekday:
            return candidate
    return None


def _parse_revised_days(page_html, today):
    """
    Read the "Normal collection day" / "Revised collection day" table that the
    council adds to the collection page around holidays. The per-address API
    never reflects it. Returns {normal date: revised date}, empty if no table.
    """
    revised = {}
    for table in BeautifulSoup(page_html, "html.parser").find_all("table"):
        if "revised collection" not in " ".join(table.get_text(" ").split()).lower():
            continue
        for row in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
            if len(cells) != 2:
                continue
            normal, actual = (_parse_table_date(c, today) for c in cells)
            if normal and actual and normal != actual:
                revised[normal] = actual
    return revised


def _fetch_revised_days(today):
    """
    Get the revised days from the collection page. They only correct dates, so
    try once, without retries, and carry on without them if that fails.
    """
    try:
        resp = requests.get(
            COLLECTION_PAGE_URL,
            headers={"User-Agent": get_scraper_user_agent()},
            timeout=10,
        )
        resp.raise_for_status()
    except requests.RequestException as ex:
        _LOGGER.warning("Could not check Lewisham's revised collection days: %s", ex)
        return {}
    return _parse_revised_days(resp.text, today)


def _apply_revised_days(collection_date, interval_days, revised, today):
    """
    Correct a scheduled date for holiday changes. Also covers the days on which
    the schedule and the revised date fall either side of today, which needs the
    interval between collections (None if unknown).
    """
    if interval_days is None:
        actual = revised.get(collection_date, collection_date)
        # Already collected early, but the next round is unknown: keep the schedule.
        return actual if actual >= today else collection_date
    interval = timedelta(days=interval_days)
    previous = collection_date - interval
    if previous in revised and previous <= today <= revised[previous]:
        # Schedule has moved on, but the postponed collection is still to come.
        return revised[previous]
    actual = revised.get(collection_date, collection_date)
    if actual < today <= collection_date:
        # Collected early, so the next one is a full interval later.
        following = collection_date + interval
        return revised.get(following, following)
    return actual


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        if not user_uprn:
            raise ValueError(
                "Could not resolve UPRN. Provide a valid UPRN, e.g. via FindMyAddress."
            )

        started = time.monotonic()
        session = build_retry_session(
            headers={
                "User-Agent": get_scraper_user_agent(),
                "Accept": "application/json, text/html, */*",
                "Accept-Language": "en-GB,en;q=0.9",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": COLLECTION_PAGE_URL,
            },
            retry_methods=("POST",),
        )

        resp = session.post(
            f"{BASE_URL}{ROUNDS_INFORMATION_PATH}",
            params={"item": ROUNDS_INFORMATION_ITEM_GUID, "uprn": user_uprn},
            timeout=30,
        )
        resp.raise_for_status()

        # The API response body is itself a JSON string containing an HTML fragment,
        # e.g. "<strong>Food waste</strong>&nbsp;is collected <span ...>WEEKLY</span>
        # on Thursday...". json.loads unwraps that outer string; html.unescape then
        # decodes entities like &nbsp; so the regexes below can match plain text.
        try:
            raw_html = json.loads(resp.text)
        except json.JSONDecodeError as ex:
            raise ValueError(
                "Unexpected response from Lewisham roundsinformation API (not JSON)."
            ) from ex

        normalised = html.unescape(raw_html).replace("\xa0", " ")
        soup = BeautifulSoup(normalised, "html.parser")

        # Each bin type is a <strong> tag; the day/frequency/date for that bin
        # follows as plain text and <span> markup up until the next <strong> tag.
        strong_tags = soup.find_all("strong")
        if not strong_tags:
            raise ValueError("No collection entries found for this UPRN.")

        today = datetime.now().date()
        revised = {}
        if time.monotonic() - started <= HOLIDAY_LOOKUP_CUTOFF_SECONDS:
            revised = _fetch_revised_days(today)
        else:
            _LOGGER.warning(
                "Skipped Lewisham's revised collection days: the API was too slow"
            )

        bindata = {"bins": []}
        for strong in strong_tags:
            bin_type = strong.get_text(strip=True)

            segment = ""
            for sibling in strong.next_siblings:
                if getattr(sibling, "name", None) == "strong":
                    break
                # Tags have get_text(); loose text nodes (NavigableString) don't.
                segment += (
                    sibling.get_text() if hasattr(sibling, "get_text") else str(sibling)
                )

            date_match = _NEXT_DATE_PATTERN.search(segment)
            day_match = _DAY_PATTERN.search(segment)

            if date_match:
                # An explicit "your next collection date is dd/mm/yyyy" was given.
                next_collection_date = date_match.group("date")
            elif day_match:
                # No explicit date (e.g. fortnightly collections without one) -
                # fall back to the next occurrence of the named weekday. .title()
                # normalises case, since get_next_day_of_week does an exact match.
                next_collection_date = get_next_day_of_week(
                    day_match.group("day").title(), date_format
                )
            else:
                raise ValueError(
                    f"Could not determine a collection day or date for '{bin_type}'."
                )

            frequency = segment.lower()
            if "fortnightly" in frequency:
                interval_days = 14
            elif "weekly" in frequency:
                interval_days = 7
            else:
                interval_days = None
            next_collection_date = _apply_revised_days(
                datetime.strptime(next_collection_date, date_format).date(),
                interval_days,
                revised,
                today,
            ).strftime(date_format)

            bindata["bins"].append(
                {"type": bin_type, "collectionDate": next_collection_date}
            )

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return bindata
