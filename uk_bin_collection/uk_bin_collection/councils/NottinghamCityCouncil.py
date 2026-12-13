import re
from datetime import datetime, timedelta

import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

# The old geoserver.nottinghamcity.gov.uk/bincollections2 API was removed (404) and
# the council's "Check my bin collection day" page now embeds a ReCollect widget.

AREA = "NottinghamCityCoun"
SUGGEST_SERVICE = "waste"
EVENTS_SERVICE = "50003"
SUGGEST_URL = (
    f"https://api.eu.recollect.net/api/areas/{AREA}/services/{SUGGEST_SERVICE}"
    "/address-suggest"
)
EVENTS_URL = (
    "https://api.eu.recollect.net/api/places/{place_id}/services/{service}/events"
)
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
REQUEST_TIMEOUT_SECONDS = 30
LOOKAHEAD_DAYS = 60


def _normalise(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", " ", str(text).upper()).strip()


def select_place_id(parcels: list, house_number: str, postcode: str) -> str:
    """Return the single parcel whose address starts with house_number (whole
    words) and ends with the postcode. Raises ValueError on zero or several."""
    wanted_start = _normalise(house_number)
    wanted_end = _normalise(postcode).replace(" ", "")
    matches = [
        p
        for p in parcels
        if p.get("type") == "parcel"
        and p.get("place_id")
        and re.match(rf"{re.escape(wanted_start)}\b", _normalise(p.get("name", "")))
        and _normalise(p.get("name", "")).replace(" ", "").endswith(wanted_end)
    ]
    if len(matches) == 1:
        return matches[0]["place_id"]
    names = sorted(p.get("name", "") for p in (matches or parcels))
    if not matches:
        raise ValueError(
            f"No address starting '{house_number}' in {postcode}. "
            f"Candidates: {names}"
        )
    raise ValueError(
        f"'{house_number}' in {postcode} is ambiguous; use number and street. "
        f"Candidates: {names}"
    )


def parse_events(events_json: dict) -> dict:
    """Turn a ReCollect events payload into the bins structure."""
    seen = set()
    bins = []
    for event in events_json.get("events", []):
        day = event.get("day")
        if not day:
            continue
        for flag in event.get("flags", []):
            if flag.get("event_type") != "pickup":
                continue
            bin_type = flag.get("subject") or flag.get("name", "Unknown")
            collection_date = datetime.strptime(day, "%Y-%m-%d").strftime(date_format)
            if (bin_type, collection_date) not in seen:
                seen.add((bin_type, collection_date))
                bins.append({"type": bin_type, "collectionDate": collection_date})
    if not bins:
        raise ValueError("No collections found for this address")
    bins.sort(key=lambda x: datetime.strptime(x["collectionDate"], date_format))
    return {"bins": bins}


def _get_json(url: str, params: dict):
    response = requests.get(
        url, headers=HEADERS, params=params, timeout=REQUEST_TIMEOUT_SECONDS
    )
    response.raise_for_status()
    return response.json()


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        house_number = kwargs.get("paon") or kwargs.get("house_number")
        postcode = kwargs.get("postcode")
        if not house_number or not postcode:
            raise ValueError(
                "Nottingham needs house_number (number and street, e.g. "
                "'10 Downing Street') and postcode"
            )
        # The council's address search is free text and ignores the postcode, so a bare number
        # would match parcels all over the city. The street has to be part of the house number.
        if not re.search(r"[A-Za-z]{2,}", str(house_number)):
            raise ValueError(
                f"Nottingham needs the street name as well as the number in the house number "
                f"field, for example '{str(house_number).strip()} Example Street' (got "
                f"'{str(house_number).strip()}'). The postcode alone cannot pick the street."
            )
        check_postcode(postcode)

        qualifiers = [
            q
            for q in _get_json(SUGGEST_URL, {"q": postcode, "locale": "en-GB"})
            if q.get("type") == "place_qualifier"
            and _normalise(q.get("name", "")) == _normalise(postcode)
        ]
        if len(qualifiers) != 1:
            raise ValueError(f"Postcode {postcode} not found in Nottingham's lookup")

        parcels = _get_json(
            SUGGEST_URL,
            {
                "q": house_number,
                "locale": "en-GB",
                "place_qualifier_id": qualifiers[0]["qualifier_id"],
            },
        )
        place_id = select_place_id(parcels, house_number, postcode)

        today = datetime.now()
        events = _get_json(
            EVENTS_URL.format(place_id=place_id, service=EVENTS_SERVICE),
            {
                "nomerge": "1",
                "hide": "reminder_only",
                "after": today.strftime("%Y-%m-%d"),
                "before": (today + timedelta(days=LOOKAHEAD_DAYS)).strftime("%Y-%m-%d"),
                "locale": "en-GB",
            },
        )
        return parse_events(events)
