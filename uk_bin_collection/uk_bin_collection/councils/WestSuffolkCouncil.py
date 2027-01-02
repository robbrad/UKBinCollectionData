import random
import re
import time

import requests
from dateutil.parser import parse as date_parse

from uk_bin_collection.uk_bin_collection.common import (
    check_uprn,
    date_format,
    get_nearest_occurrence_from_day_month,
    matching_addresses,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://maps.westsuffolk.gov.uk/getdata.aspx"
# West Suffolk's IIS returns 404 to requests without a User-Agent
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
    )
}
# The service sometimes fails when two people look up their address at the same
# moment, and works when asked again
ATTEMPTS = 3


# First part of an address inside a building, as in "Flat 3, 12 High Street"
INSIDE_A_BUILDING = re.compile(
    r"\b(flat|apartment|maisonette|studio|bedsit|room|floor|basement|annexe?|unit|suite|"
    r"office|rear)\b",
    re.IGNORECASE,
)


def plain(name: str) -> str:
    """The service writes spaces as underscores: "Black__Bins" is "Black Bins"."""
    return " ".join(name.replace("_", " ").split())


def call_service(params: dict) -> requests.Response:
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(random.uniform(0.5, 1.5))
        response = requests.get(API_URL, params=params, headers=HEADERS, timeout=30)
        response.raise_for_status()
        if "Error in the application" not in response.text[:500]:
            break
    return response


def address_forms(address: str) -> list:
    """
    The ways to write one address from the council's list. "The Hollies, 7 Church Road"
    is also "7 Church Road", and "Flat 2, Langton House, 22 Hatter Street" is also
    "Flat 2, 22 Hatter Street", but a flat is never just the number of its building.
    """
    parts = [" ".join(part.split()) for part in address.split(",")]
    forms = [", ".join(parts)]
    for i, part in enumerate(parts[1:], start=1):
        if part[:1].isdigit():
            inside = parts[:1] if INSIDE_A_BUILDING.search(parts[0]) else []
            forms.append(", ".join(inside + parts[i:]))
            break
    return forms


def select_address(addresses: list, wanted: str) -> tuple:
    """
    The one (UPRN, address) that `wanted` names, or ValueError. `wanted` is a house
    number or name, or a longer address. Its village, town or county may differ from the
    council's, so parts at the end are dropped until something matches, but never so far
    that only a number or a flat is left.
    """

    def matches(text: str) -> list:
        return [
            option
            for option in addresses
            if matching_addresses(address_forms(option[1]), text)
        ]

    parts = [part.strip() for part in wanted.split(",") if part.strip()]
    while len(parts) > 1 and not matches(", ".join(parts)):
        shorter = parts[:-1]
        if (
            re.search(r"\d", parts[-1])
            or re.fullmatch(r"[\d\s-]+[A-Za-z]?", shorter[-1])
            or INSIDE_A_BUILDING.search(shorter[-1])
        ):
            break
        parts = shorter
    text = ", ".join(parts)
    found = matches(text)
    if len(found) == 1:
        return found[0]
    # Raises, and lists the addresses
    return select_unique_address(found or addresses, text, lambda option: option[1])


def find_uprn(postcode: str, wanted: str) -> str:
    """Find a home with the address search of the "My West Suffolk" page."""
    response = call_service(
        {
            "RequestType": "LocationSearch",
            "location": postcode,
            "mapsource": "mapsources/MyHouse",
            "type": "json",
            "pagesize": 300,
            "startnum": 1,
            "gettotals": "true",
        }
    )
    # The reply is empty for a postcode the council doesn't know
    result = response.json() if response.text.strip() else {"columns": [], "data": []}
    rows = [dict(zip(result["columns"], row)) for row in result["data"]]
    end = postcode.replace(" ", "").upper()
    addresses = [
        (row["UniqueId"], row["Name"])
        for row in rows
        if row["Type"] == "Property"
        and row["Name"].replace(" ", "").upper().endswith(end)
    ]
    if not addresses:
        raise ValueError(f"No addresses found for postcode {postcode}")
    # The address may come with its postcode
    wanted = re.sub(
        rf"[,\s]*{re.escape(end[:-3])}\s*{re.escape(end[-3:])}\s*$",
        "",
        wanted,
        flags=re.IGNORECASE,
    )
    return select_address(addresses, wanted)[0]


class CouncilClass(AbstractGetBinDataClass):
    """
    "My West Suffolk" is Astun iShare. Its data service returns the "Waste and
    recycling" panel on its own, without the rest of the page.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        if not user_uprn:
            user_postcode = (kwargs.get("postcode") or "").strip()
            user_paon = str(
                kwargs.get("paon") or kwargs.get("house_number") or ""
            ).strip()
            if not user_postcode or not user_paon:
                raise ValueError(
                    "Give a UPRN, or a postcode and a house number or name."
                )
            user_uprn = find_uprn(user_postcode, user_paon)
        check_uprn(user_uprn)

        response = call_service(
            {
                "RequestType": "LocalInfo",
                "ms": "mapsources/MyHouse",
                "group": "Waste and recycling",
                "format": "JSON",
                "uid": user_uprn,
            }
        )
        if response.text.startswith("ERROR"):
            raise ValueError(f"No data for UPRN {user_uprn}: {response.text[:200]}")

        data = {"bins": []}
        for entry in response.json():
            for heading, result in entry["Results"].items():
                # Has also been called "Bin collection days current"
                if not plain(heading).startswith("Bin collection days"):
                    continue
                for bin_name, collection_date in result.items():
                    if not collection_date or not collection_date.strip():
                        continue
                    next_collection = get_nearest_occurrence_from_day_month(
                        date_parse(collection_date)
                    )
                    data["bins"].append(
                        {
                            "type": plain(bin_name),
                            "collectionDate": next_collection.strftime(date_format),
                        }
                    )
        if not data["bins"]:
            raise ValueError(f"No collection dates found for UPRN {user_uprn}")
        return data
