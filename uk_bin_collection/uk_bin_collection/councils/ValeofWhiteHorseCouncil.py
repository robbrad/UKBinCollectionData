import json
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import matching_addresses
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.south_and_vale import get_bins

FORM_URL = "https://forms.southandvale.gov.uk/binday.eb"
REQUEST_TIMEOUT = 30

# Recycling and Rubbish are the names existing sensors were created with
BIN_NAMES = {
    "Recycling": "Recycling",
    "Non-recyclable refuse waste": "Rubbish",
    "Food waste": "Food waste",
    "Garden Waste subscribers": "Garden waste",
    "Textiles/Clothes": "Textiles",
    "Batteries": "Batteries",
    "Small electricals": "Small electricals",
}

FLAT = re.compile(r"\b(?:flat|apartment|maisonette|studio|room|unit)\b", re.IGNORECASE)


def form_fields(soup: BeautifulSoup) -> dict:
    """The values the page's form would send, without its buttons."""
    return {
        field["name"]: field.get("value", "")
        for field in soup.select("form[name=RW] input[name]")
        if field.get("type") != "button"
    }


def search_postcode(postcode: str) -> list:
    """(UPRN, address) for every home the council's own bin day page lists."""
    session = requests.Session()
    session.headers["User-Agent"] = "Mozilla/5.0"

    def read_form(response) -> tuple:
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        form = soup.select_one("form[name=RW]")
        if not form:
            raise ValueError("The council's bin day page has no address search")
        return soup, urljoin(FORM_URL, form["action"])

    def call(action: str, function: str, fields: dict) -> dict:
        response = session.post(
            action.replace("binday.eb", "externalapi"),
            data={
                **fields,
                "operation": "executeFunction",
                "function": function,
                "autorefresh": "true",
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()
        if not result.get("success"):
            raise ValueError(f"The council's bin day page failed at {function}")
        return result

    # The form opens on the collections page and moves to the address search from there
    soup, action = read_form(session.get(FORM_URL, timeout=REQUEST_TIMEOUT))
    call(
        action,
        "gotoPage",
        {"fullsubmit": "false", "param": json.dumps({"parameter": "location"})},
    )
    soup, action = read_form(
        session.post(
            action,
            data={**form_fields(soup), "ebReshow": "true"},
            timeout=REQUEST_TIMEOUT,
        )
    )
    box = soup.select_one("form[name=RW] input[type=text]")
    button = soup.select_one("form[name=RW] input[type=button][value=Search]")
    if not box or not button:
        raise ValueError("The council's bin day page has no postcode box")

    result = call(
        action,
        "searchPostcode",
        {
            **form_fields(soup),
            box["name"]: postcode,
            "fullsubmit": "true",
            # Without this the page ignores what was typed in the box
            "PAGE:E": "true",
            # Without the button it fails instead of saying a postcode is unknown
            "srcControl": button["name"].replace(":", "-").replace("CTRL", "CTID"),
        },
    )
    controls = (result.get("controlRefresh") or {}).get("updatedControls") or []
    found = BeautifulSoup(
        "".join(control.get("html") or "" for control in controls), "html.parser"
    )
    return [
        (option["value"], option.get_text(" ", strip=True))
        for option in found.select("select option")
        if option.get("value")
    ]


def address_labels(address: str, listed: set) -> list:
    """The ways a home in the council's list can be written.

    The council puts a house name before the number, as in "Hunters Knoll, 5 Franklyn
    Close, Abingdon", and the name of the building between a flat and the number.
    """
    labels = [address]
    parts = address.split(", ")
    for i, part in enumerate(parts[1:], 1):
        if part[0].isdigit():
            house = ", ".join(parts[i:])
            if FLAT.search(parts[0]):
                labels.append(f"{parts[0]}, {house}")
            elif house not in listed:
                labels.append(house)
            break
    return labels


def find_uprn(addresses: list, house: str) -> str:
    """The UPRN of the one home that fits the house number or name, or ValueError."""
    listed = {address for _, address in addresses}
    matches = {
        uprn: address
        for uprn, address in addresses
        if matching_addresses(address_labels(address, listed), house)
    }
    if len(matches) == 1:
        return next(iter(matches))
    if matches:
        raise ValueError(
            f"'{house}' matches {len(matches)} addresses, so give more of the address: "
            + "; ".join(list(matches.values())[:10])
        )
    raise ValueError(
        f"No matching address found for '{house}'. The council lists: "
        + "; ".join(address for _, address in addresses[:10])
    )


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        if not uprn:
            postcode = str(kwargs.get("postcode") or "").strip()
            house = str(kwargs.get("paon") or kwargs.get("house_number") or "").strip()
            if not postcode or not house:
                raise ValueError(
                    "Provide a UPRN, or a postcode and house number or name."
                )
            addresses = search_postcode(postcode)
            if not addresses:
                raise ValueError(f"No addresses found for postcode: {postcode}")
            uprn = find_uprn(addresses, house)

        data = get_bins(uprn, BIN_NAMES)
        if not data["bins"]:
            raise ValueError(f"The council has no upcoming bin days for UPRN {uprn}")
        return data
