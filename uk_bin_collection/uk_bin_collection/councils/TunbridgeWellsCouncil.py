import re
import time

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "https://mytwbc.tunbridgewells.gov.uk"
PROCESS = "AF-Process-e01af4d4-eb0f-4cfe-a5ac-c47b63f017ed"
STAGE = "AF-Stage-88caf66c-378f-4082-ad1d-07b7a850af38"
FORM_PAGE = (
    f"{HOST}/AchieveForms/?mode=fill&consentMessage=yes"
    f"&form_uri=sandbox-publish://{PROCESS}/{STAGE}/definition.json&process=1"
    f"&process_uri=sandbox-processes://{PROCESS}&process_id={PROCESS}"
)
ADDRESS_LOOKUP = "11c66af5fbe94"
COLLECTIONS_LOOKUP = "6314720683f30"
CONTAINERS_LOOKUP = "5def8ebe012ae"
BLOCK_LOOKUP = "5d6cf412d8198"
BLOCK_CONTAINERS_LOOKUP = "6323216cc0689"
# The containers the form itself counts as a food bin
FOOD_CONTAINERS = ("FOOD-23", "DW-FOOD23", "REC-FOOD23", "FD-140")


def find_uprn(rows: list, house: str) -> str:
    """The UPRN of the one home that fits the house number or name, or ValueError."""
    wanted = " ".join(str(house or "").replace(",", " ").split()).lower()
    if not wanted:
        raise ValueError("A house number or name is needed to choose an address.")

    def part(row, key):
        return " ".join((row.get(key) or "").split())

    def labels(row):
        # A flat or house name comes before the number: "Victoria House 59 High Street"
        flat, home = part(row, "flat"), f"{part(row, 'house')} {part(row, 'street')}"
        unit = re.match(r"(?:flat|apartment|unit)\s+\w+(?=\s)", flat, re.IGNORECASE)
        return [home] + ([f"{unit.group()} {home}"] if unit else [])

    # "12" is number 12 itself if the council lists it, not a flat inside it
    matches = [
        row
        for row in rows
        if part(row, "house").lower() == wanted and not part(row, "flat")
    ]
    if not matches:
        matches = matching_addresses(rows, house, lambda row: row["display"])
    if not matches:
        matches = [row for row in rows if matching_addresses(labels(row), house)]

    uprns = {row["uprn"] for row in matches}
    if len(uprns) == 1:
        return uprns.pop()
    if matches:
        raise ValueError(
            f"'{house}' matches {len(uprns)} addresses, so give more of the address: "
            + "; ".join(row["display"] for row in matches[:10])
        )
    raise ValueError(
        f"No matching address found for '{house}'. The council lists: "
        + "; ".join(row["display"] for row in rows[:10])
    )


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        if not user_uprn and not (user_postcode and user_paon):
            raise ValueError("Provide a UPRN, or a postcode and house number or name.")

        session = AchieveFormsSession()
        response = session.get(
            f"{HOST}/authapi/isauthenticated",
            params={
                "uri": FORM_PAGE,
                "hostname": "mytwbc.tunbridgewells.gov.uk",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def lookup(lookup_id, **details):
            response = session.post(
                f"{HOST}/apibroker/runLookup",
                params={
                    "id": lookup_id,
                    "repeat_against": "",
                    "noRetry": "false",
                    "getOnlyTokens": "undefined",
                    "log_id": "",
                    "app_name": "AF-Renderer::Self",
                    "_": str(int(time.time() * 1000)),
                    "sid": sid,
                },
                json={
                    "formValues": {
                        "Property": {k: {"value": v} for k, v in details.items()}
                    }
                },
                headers={"X-Requested-With": "XMLHttpRequest"},
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            transformed = (result.get("integration") or {}).get("transformed") or {}
            if result.get("status") != "done" or transformed.get("error"):
                raise ValueError(f"Tunbridge Wells lookup {lookup_id} failed")
            # An empty answer is a list, anything else a dictionary of rows
            return list((transformed.get("rows_data") or {}).values())

        if not user_uprn:
            rows = lookup(ADDRESS_LOOKUP, postcode_search=user_postcode)
            if not rows:
                raise ValueError(f"No addresses found for postcode: {user_postcode}")
            user_uprn = find_uprn(rows, user_paon)
        user_uprn = str(user_uprn)

        collections = {
            (
                datetime.strptime(row["nextDateUnformatted"], "%d/%m/%Y"),
                row["collectionType"],
            )
            for row in lookup(COLLECTIONS_LOOKUP, siteReference=user_uprn)
        }
        if not collections:
            raise ValueError(
                "Tunbridge Wells listed no bin collections for this address"
            )

        def has_food_bin(rows):
            return any(row.get("itemName") in FOOD_CONTAINERS for row in rows)

        food = has_food_bin(lookup(CONTAINERS_LOOKUP, propertyReference=user_uprn))
        if not food:
            # Flats share the containers of their block
            block = lookup(BLOCK_LOOKUP, propertyReference=user_uprn)
            site_id = block[0].get("siteID") if block else None
            if site_id and site_id != "0":
                food = has_food_bin(lookup(BLOCK_CONTAINERS_LOOKUP, siteID=site_id))
        if food:
            # The form has no rows for food waste: it shows it with every recycling
            # and refuse collection of a home that has a food bin
            collections |= {
                (date, "Food")
                for date, bin_type in collections
                if bin_type in ("Recycling", "Refuse")
            }

        return {
            "bins": [
                {"type": bin_type, "collectionDate": date.strftime(date_format)}
                for date, bin_type in sorted(collections)
            ]
        }
