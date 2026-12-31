import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import requests

from uk_bin_collection.uk_bin_collection.common import (
    check_paon,
    check_postcode,
    date_format,
    remove_ordinal_indicator_from_date_string,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://maps.inverclyde.gov.uk/noticeboard8"
REQUEST_TIMEOUT = 60
MAX_ADDRESSES = 500
# How the council's map identifies its bin day layer
LOCAL_KNOWLEDGE_ID = 3
BIN_COLLECTIONS_OVERLAY = 20
# Every address that matches is looked up, about a second each, as one street can have
# several schedules. With more than this the user is asked for a house number instead.
MAX_MATCHES = 60
WORKERS = 5
# The map answers with the nearest property it knows, which may be someone else's
MAX_DISTANCE_METRES = 30

ASK_NUMBER = "Enter your house number and street, for example '1 Aileymill Gardens'."

# The bins are only named by their pictures, e.g. img/refuse/blue.jpg
BIN_PICTURE = re.compile(r"img/refuse/(\w+)\.", re.IGNORECASE)
BIN_NAMES = {
    "blue": "Blue Recycling Bin",
    "brown": "Brown Garden Waste Bin",
    "black": "Black General Waste Bin",
    "food": "Green Food Waste Caddy",
}


def call(service: str, payload: dict):
    response = requests.post(
        f"{BASE_URL}/{service}",
        json=payload,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()["d"]


def search_addresses(text: str) -> list[dict]:
    """The council's addresses containing the text: address, and map position x and y."""
    results = call(
        "quicksearch.asmx/GetResults",
        {"filter": text, "startIndex": 0, "endIndex": MAX_ADDRESSES},
    )
    addresses = []
    for result in results or []:
        for row in result["Data"] or []:
            columns = {column["Name"]: column["Value"] for column in row["Columns"]}
            addresses.append(
                {
                    "address": columns["RESULTS"],
                    "x": float(columns["E"]),
                    "y": float(columns["N"]),
                }
            )
    return addresses


def matching(addresses: list[dict], wanted: str) -> list[dict]:
    """The addresses with a line that starts with what the user entered.

    A line's house number may be left out, as setups made before house numbers were
    used hold only a street name.
    """
    text = r"\s+".join(re.escape(word) for word in re.split(r"[\s,]+", wanted.strip()))
    line = re.compile(rf"^(?:\d+\w?\s+)?{text}(?!\w)", re.IGNORECASE | re.MULTILINE)
    whole = re.compile(rf"^{text}(?!\w)", re.IGNORECASE)

    exact = [a for a in addresses if whole.match(re.sub(r"[\s,]+", " ", a["address"]))]
    return exact or [a for a in addresses if line.search(a["address"])]


def find_addresses(postcode: str, paon: str) -> list[dict]:
    found = matching(search_addresses(postcode), paon)
    if not found and re.search(r"[a-z]{3}", paon, re.IGNORECASE):
        # A street name with the postcode of a neighbouring street
        area = re.compile(rf"\b{re.escape(postcode.split()[0])} ", re.IGNORECASE)
        found = [
            a
            for a in matching(search_addresses(paon), paon)
            if area.search(a["address"])
        ]
    if not found:
        raise ValueError(
            f"'{paon}' was not found at {postcode}. Enter the house number and street "
            "as the council writes them, for example '1 Aileymill Gardens'."
        )
    return found


def collections_at(address: dict) -> tuple:
    """The (date, bin name) pairs the council's map shows for an address, if any."""
    layers = call(
        "LocalKnowledge.asmx/AboutTheLocationForOverlay",
        {
            "localKnowledgeID": LOCAL_KNOWLEDGE_ID,
            "overlayNo": BIN_COLLECTIONS_OVERLAY,
            "x": address["x"],
            "y": address["y"],
        },
    )["FMNResults"]
    collections = []
    for layer in layers or []:
        for item in (layer["Items"] or [])[:1]:
            if item["Distance"] > MAX_DISTANCE_METRES:
                continue
            details = {a["Name"]: a["Value"] or "" for a in item["Attributes"]}
            for position in ("top_bin", "bottom_bin"):
                if not details.get(f"{position}_date2"):
                    continue
                day = datetime.strptime(
                    remove_ordinal_indicator_from_date_string(
                        details[f"{position}_date2"]
                    ),
                    "%A %d %B %Y",
                ).date()
                for picture in BIN_PICTURE.findall(details[f"{position}_graphic"]):
                    name = BIN_NAMES.get(picture.lower(), f"{picture.title()} Bin")
                    collections.append((day, name))
    return tuple(collections)


class CouncilClass(AbstractGetBinDataClass):
    """Reads the bin days on the council's map, which already allow for holidays."""

    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon")
        check_postcode(postcode)
        check_paon(paon)
        compact = re.sub(r"\s+", "", postcode).upper()
        postcode = f"{compact[:-3]} {compact[-3:]}"

        addresses = find_addresses(postcode, str(paon))
        if len(addresses) > MAX_MATCHES:
            raise ValueError(
                f"'{paon}' matches {len(addresses)} addresses. {ASK_NUMBER}"
            )
        with ThreadPoolExecutor(WORKERS) as pool:
            schedules = set(pool.map(collections_at, addresses)) - {()}

        if not schedules:
            raise ValueError(
                f"The council's map has no bin days for '{paon}' at {postcode}."
            )
        if len(schedules) > 1:
            raise ValueError(
                f"Addresses matching '{paon}' have different bin days. {ASK_NUMBER}"
            )

        today = datetime.now().date()
        return {
            "bins": [
                {"type": name, "collectionDate": day.strftime(date_format)}
                for day, name in sorted(schedules.pop())
                if day >= today
            ]
        }
