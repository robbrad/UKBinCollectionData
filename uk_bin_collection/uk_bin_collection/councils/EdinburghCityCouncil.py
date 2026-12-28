import json
import logging
import re
import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

DIRECTORY_SEARCH = "https://www.edinburgh.gov.uk/directory/search"
DIRECTORY_RECORD = "https://www.edinburgh.gov.uk/directory-record"
LIVE_CALENDAR_URL = "https://edinburgh.bartecmunicipal.com/PublicDashboard"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "UKBinCollectionData/1.0 (+https://github.com/robbrad/UKBinCollectionData)"
}

CALENDAR_CODES = {
    "Mon": "Monday",
    "Tue": "Tuesday",
    "Wed": "Wednesday",
    "Thu": "Thursday",
    "Fri": "Friday",
    "Sat": "Saturday",
    "Sun": "Sunday",
}


class MissingCalendarCode(ValueError):
    """The street's directory record has no calendar code.

    Streets on box or sack collections are published with a "Box collection day"
    instead, and their glass and recycling fall in alternate weeks, so the fixed
    rota below cannot describe them."""


def _extract_street_from_paon(paon):
    """Extract street name from paon if it contains more than just a number.
    Handles formats like '157 Morningside Road' or 'Morningside Road'."""
    if not paon:
        return None
    stripped = re.sub(r"^\d+[a-zA-Z]?\s+", "", paon.strip())
    if stripped and stripped != paon.strip():
        return stripped
    if not paon.strip()[0].isdigit():
        return paon.strip()
    return None


def _resolve_street(postcode, paon):
    """Get street name from paon string or via postcode geocode + Nominatim reverse."""
    street = _extract_street_from_paon(paon)
    if street:
        return street
    # Use postcodes.io to get lat/lng, then Nominatim reverse to get street
    try:
        pc_clean = postcode.replace(" ", "")
        pc_resp = requests.get(
            f"https://api.postcodes.io/postcodes/{pc_clean}",
            headers=HEADERS,
            timeout=10,
        )
        if pc_resp.status_code == 200:
            pc_data = pc_resp.json()
            if pc_data.get("status") == 200 and pc_data.get("result"):
                lat = pc_data["result"]["latitude"]
                lng = pc_data["result"]["longitude"]
                rev_resp = requests.get(
                    NOMINATIM_URL.replace("/search", "/reverse"),
                    params={
                        "lat": lat,
                        "lon": lng,
                        "format": "json",
                        "addressdetails": 1,
                    },
                    headers=HEADERS,
                    timeout=10,
                )
                if rev_resp.status_code == 200:
                    addr = rev_resp.json().get("address", {})
                    road = addr.get("road") or addr.get("street")
                    if road:
                        return road
    except Exception:
        pass
    return None


def _search_directory(street_name, record):
    """Search Edinburgh's waste collection directory for a street name.
    Returns list of (record_url, record_title) tuples."""
    params = {"directoryID": f"{record}", "keywords": street_name}
    resp = requests.get(DIRECTORY_SEARCH, params=params, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for link in soup.select("a.list__link"):
        href = link.get("href", "")
        if "/directory-record/" in href:
            title = link.get_text(strip=True)
            if not href.startswith("http"):
                href = "https://www.edinburgh.gov.uk" + href
            results.append((href, title))
    return results


def _get_calendar_code(record_url):
    """Fetch a directory record page and extract the calendar code."""
    resp = requests.get(record_url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    dts = soup.find_all("dt")
    for dt in dts:
        if "calendar code" in dt.get_text(strip=True).lower():
            dd = dt.find_next_sibling("dd")
            if dd:
                return dd.get_text(strip=True)
    return None


def _get_collection_day(record_url):
    """Fetch a directory record page and extract the collection day."""
    resp = requests.get(record_url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    dts = soup.find_all("dt")
    for dt in dts:
        if "collection day" in dt.get_text(strip=True).lower():
            dd = dt.find_next_sibling("dd")
            if dd:
                return dd.get_text(strip=True)
    return None


def _get_garden_calendar_code(record_url):
    """Fetch a directory record page and extract the calendar code."""
    resp = requests.get(record_url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    dts = soup.find_all("dt")
    for dt in dts:
        if "calendar" in dt.get_text(strip=True).lower():
            dd = dt.find_next_sibling("dd")
            if dd:
                cal_link = dd.find("a", href=True)
                if cal_link:
                    cal_url = cal_link["href"].strip()
                    cal_target = "garden-waste-calendar-"
                    target_idx = cal_url.find(cal_target)
                    if target_idx >= 0:
                        return cal_url[(target_idx + len(cal_target)) :]
    return None


def _parse_calendar_code(code):
    """Parse a calendar code like 'Tue_2' into (day_name, week_index).
    Returns (day_name, week_index) where week_index is 0-based."""
    m = re.match(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun)_(\d)", code)
    if not m:
        return None, None
    day_abbr = m.group(1)
    week_num = int(m.group(2))
    day_name = CALENDAR_CODES.get(day_abbr)
    return day_name, week_num - 1


def _parse_garden_calendar_code(code):
    """Parse a calendar code like 'friday-1' into (day_name, week_index).
    Returns (day_name, week_index) where week_index is 0-based."""
    m = re.match(
        r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)-(\d)", code
    )
    if not m:
        return None, None
    day_name = m.group(1).capitalize()
    week_num = int(m.group(2))
    return day_name, week_num - 1


def _get_best_url(street_name, record):
    """Extract best URL for a street and target record number."""
    records = _search_directory(street_name, record)
    if not records:
        raise ValueError(
            f"No Edinburgh collection records found for street '{street_name}'"
        )

    # If multiple results, prefer exact match on street name
    best_url = records[0][0]
    street_upper = street_name.upper()
    for url, title in records:
        if title.upper() == street_upper:
            best_url = url
            break

    return best_url


# Published "we won't collect garden waste from ... to ..." windows. Edinburgh
# announces these in each year's calendar; add the next one when it is published.
GARDEN_WINTER_BREAKS = [
    (datetime(2025, 12, 15), datetime(2026, 1, 11)),
    (datetime(2026, 12, 14), datetime(2027, 1, 10)),
]


days_of_week = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def _get_three_bins(street_name):
    """Extract start dates and offsets for the three bins (general waste, recycling,
    glass) which come from a single record on the Edinburgh council site."""
    best_url = _get_best_url(street_name, 10251)

    calendar_code = _get_calendar_code(best_url)
    if not calendar_code:
        raise MissingCalendarCode(
            f"No calendar code found for '{street_name}' at {best_url}"
        )

    day_name, week_index = _parse_calendar_code(calendar_code)
    if not day_name:
        raise ValueError(f"Could not parse calendar code '{calendar_code}'")

    three_offset_days = days_of_week.index(day_name)

    if week_index == 0:
        recycling_start = datetime(2025, 11, 3)
        glass_start = datetime(2025, 11, 3)
        refuse_start = datetime(2025, 11, 10)
    else:
        recycling_start = datetime(2025, 11, 10)
        glass_start = datetime(2025, 11, 10)
        refuse_start = datetime(2025, 11, 3)

    return recycling_start, glass_start, refuse_start, three_offset_days


def _get_food_bin(street_name):
    """Extract the start offset day for food waste, which is collected every week."""
    best_url = _get_best_url(street_name, 10248)
    food_collection_day = _get_collection_day(best_url)
    if not food_collection_day:
        raise ValueError(
            f"No food waste collection day found for '{street_name}' at {best_url}"
        )
    food_offset_day = days_of_week.index(food_collection_day)

    return food_offset_day


def _get_garden_bin(street_name):
    """Extract the start date, offset, and holiday break days for garden waste bins."""
    best_url = _get_best_url(street_name, 10250)
    calendar_code = _get_garden_calendar_code(best_url)
    if not calendar_code:
        raise ValueError(f"No calendar code found for '{street_name}' at {best_url}")

    day_name, week_index = _parse_garden_calendar_code(calendar_code)
    if not day_name:
        raise ValueError(f"Could not parse calendar code '{calendar_code}'")

    garden_offset_day = days_of_week.index(day_name)

    if week_index == 0:
        garden_start = datetime(2025, 11, 10)
    else:
        garden_start = datetime(2025, 11, 3)

    return garden_start, garden_offset_day, GARDEN_WINTER_BREAKS


def _get_csrf_token(html):
    """Read the anti-forgery token the live calendar needs with every search."""
    token = BeautifulSoup(html, "html.parser").find(
        "input", {"name": "__RequestVerificationToken"}
    )
    if not token or not token.get("value"):
        raise ValueError("Could not find the form token on Edinburgh's live calendar")
    return token["value"]


def _extract_records(html, key):
    """Return the first list of objects containing `key` that is embedded in the
    page's scripts as isJson([...]), or an empty list."""
    decoder = json.JSONDecoder()
    for match in re.finditer(r"DataUtil\.parse\.isJson\(\s*(?=\[)", html):
        try:
            records, _ = decoder.raw_decode(html, match.end())
        except json.JSONDecodeError:
            continue
        if records and isinstance(records[0], dict) and key in records[0]:
            return records
    return []


def _normalise_uprn(value):
    """UPRNs arrive as floats from the calendar (906271387.0) and may be typed with
    leading zeros."""
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return ""


def _select_premises(addresses, uprn, paon):
    """Pick the UPRN to look up: an exact UPRN match, otherwise the only address
    that starts with the house number or name."""
    uprns = [_normalise_uprn(address.get("UPRN")) for address in addresses]
    if uprn:
        wanted = _normalise_uprn(uprn)
        if wanted in uprns:
            return wanted
        raise ValueError(f"UPRN {uprn} was not found at this postcode")

    pattern = re.compile(rf"{re.escape((paon or '').strip())}\b", re.IGNORECASE)
    matches = [
        found
        for found, address in zip(uprns, addresses)
        if paon and pattern.match(str(address.get("Premises", "")).strip())
    ]
    if len(matches) != 1:
        raise ValueError(
            f"{len(matches)} addresses match '{paon}' at this postcode. "
            "Provide a UPRN to choose one."
        )
    return matches[0]


def _get_live_bins(postcode, uprn, paon):
    """Read the collections for one address from the council's live calendar."""
    session = requests.Session()
    session.headers.update(HEADERS)
    page = session.get(LIVE_CALENDAR_URL, timeout=30)
    page.raise_for_status()

    def submit(handler, **fields):
        resp = session.post(
            LIVE_CALENDAR_URL,
            params={"handler": handler},
            data={
                "SelectedPostcode": postcode,
                "__RequestVerificationToken": _get_csrf_token(page.text),
                **fields,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp

    page = submit("SearchPostcode")
    addresses = _extract_records(page.text, "UPRN")
    if not addresses:
        raise ValueError(f"No Edinburgh addresses found for postcode {postcode}")

    page = submit(
        "SelectPrem", SelectedPremises=_select_premises(addresses, uprn, paon)
    )
    events = _extract_records(page.text, "Subject")
    if not events:
        raise ValueError("No collections are published for this address")

    collections = sorted(
        {
            (datetime.strptime(event["StartTime"][:10], "%Y-%m-%d"), event["Subject"])
            for event in events
        }
    )
    # The calendar also lists the last few months of completed collections.
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    return {
        "bins": [
            {"type": subject, "collectionDate": day.strftime(date_format)}
            for day, subject in collections
            if day >= today
        ]
    }


class CouncilClass(AbstractGetBinDataClass):

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon")
        user_uprn = kwargs.get("uprn")
        check_postcode(user_postcode)

        live = None
        if user_uprn:
            live = _get_live_bins(user_postcode, user_uprn, user_paon)
            # Homes sharing communal bins may only have their Christmas tree on
            # the live calendar; their rounds come from the street directory
            if any("xmas" not in b["type"].lower() for b in live["bins"]):
                return live

        street_name = _resolve_street(user_postcode, user_paon)
        if not street_name:
            if live:
                return live
            raise ValueError(
                f"Could not resolve street name for {user_paon}, {user_postcode}"
            )

        try:
            recycling_start, glass_start, refuse_start, three_offset_days = (
                _get_three_bins(street_name)
            )
        except MissingCalendarCode:
            return live or _get_live_bins(user_postcode, user_uprn, user_paon)
        food_offset_day = _get_food_bin(street_name)
        garden_start, garden_offset_day, winter_breaks = _get_garden_bin(street_name)

        today = datetime.now()
        if today.month >= 10 and not any(end >= today for _, end in winter_breaks):
            logger.warning(
                "No published garden waste winter break on or after today is known "
                "for Edinburgh; garden waste collections over Christmas may be shown "
                "when the council has suspended them. Add the new dates to "
                "GARDEN_WINTER_BREAKS."
            )

        # Anything only the live calendar has, such as a tree, is kept
        bindata = {"bins": list(live["bins"]) if live else []}

        food_start = min([refuse_start, recycling_start, glass_start])

        for base_date in get_dates_every_x_days_ahead(food_start, 7):
            collection_date = (
                datetime.strptime(base_date, "%d/%m/%Y")
                + timedelta(days=food_offset_day)
            ).strftime(date_format)
            bindata["bins"].append(
                {"type": "Food Waste Bin", "collectionDate": collection_date}
            )

        for base_date in get_dates_every_x_days_ahead(garden_start, 14):
            collection_date = datetime.strptime(base_date, "%d/%m/%Y") + timedelta(
                days=garden_offset_day
            )
            if any(start <= collection_date <= end for start, end in winter_breaks):
                continue

            collection_date = (collection_date).strftime(date_format)

            bindata["bins"].append(
                {"type": "Brown Garden Waste Bin", "collectionDate": collection_date}
            )

        for base_date in get_dates_every_x_days_ahead(refuse_start, 14):
            collection_date = (
                datetime.strptime(base_date, "%d/%m/%Y")
                + timedelta(days=three_offset_days)
            ).strftime(date_format)
            bindata["bins"].append(
                {"type": "Grey Bin", "collectionDate": collection_date}
            )

        for base_date in get_dates_every_x_days_ahead(recycling_start, 14):
            collection_date = (
                datetime.strptime(base_date, "%d/%m/%Y")
                + timedelta(days=three_offset_days)
            ).strftime(date_format)
            bindata["bins"].append(
                {"type": "Green Bin", "collectionDate": collection_date}
            )

        for base_date in get_dates_every_x_days_ahead(glass_start, 14):
            collection_date = (
                datetime.strptime(base_date, "%d/%m/%Y")
                + timedelta(days=three_offset_days)
            ).strftime(date_format)
            bindata["bins"].append(
                {"type": "Glass Box", "collectionDate": collection_date}
            )

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x.get("collectionDate"), date_format)
        )

        return bindata
