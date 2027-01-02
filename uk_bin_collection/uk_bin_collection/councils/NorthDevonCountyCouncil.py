import re

from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://my.northdevon.gov.uk"
PAGE_URL = f"{BASE_URL}/service/WasteRecyclingCollectionCalendar"

ADDRESS_LOOKUP = "5849617f4ce25"
TOKEN_LOOKUP = "59e606ee95b7a"
PERIOD_LOOKUP = "6255925ca44cb"
JOBS_LOOKUP = "61091d927cd81"
CALENDAR_LOOKUP = "610943652e64f"


def find_uprn(rows: list, house: str) -> str:
    """The UPRN of the one home that fits the house number or name, or ValueError."""
    if not str(house or "").strip():
        raise ValueError("A house number or name is needed to choose an address.")

    def part(row, key):
        return " ".join((row.get(key) or "").split())

    def labels(row):
        # A flat or house name comes before the number: "Summerland House 21 High Street"
        home = f"{part(row, 'house')} {part(row, 'street')}"
        unit = re.search(
            r"\b(?:flat|apartment|unit|room)\s+\w+", part(row, "flat"), re.IGNORECASE
        )
        return [row["display"], home] + ([f"{unit.group()} {home}"] if unit else [])

    matches = [row for row in rows if matching_addresses(labels(row), house)]
    # "12" is number 12 itself if the council lists it, not a flat inside it
    whole = {
        (part(row, "house"), part(row, "street"))
        for row in matches
        if not part(row, "flat")
    }
    matches = [
        row
        for row in matches
        if not part(row, "flat")
        or (part(row, "house"), part(row, "street")) not in whole
    ]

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
    """
    Concrete classes have to implement all abstract operations of the base
    class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        if not user_uprn:
            check_paon(user_paon)

        session = AchieveFormsSession(page_url=PAGE_URL)
        response = session.get(
            f"{BASE_URL}/authapi/isauthenticated",
            params={
                "uri": PAGE_URL,
                "hostname": "my.northdevon.gov.uk",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def lookup(lookup_id, section, **fields):
            response = session.post(
                f"{BASE_URL}/apibroker/runLookup",
                params={
                    "id": lookup_id,
                    "repeat_against": "",
                    "noRetry": "false",
                    "getOnlyTokens": "undefined",
                    "log_id": "",
                    "app_name": "AF-Renderer::Self",
                    "sid": sid,
                },
                json={
                    "formValues": {
                        section: {k: {"value": v} for k, v in fields.items()}
                    },
                    "tokens": {"product": "Self"},
                },
                timeout=30,
            )
            response.raise_for_status()
            rows = response.json()["integration"]["transformed"]["rows_data"]
            return list(rows.values()) if isinstance(rows, dict) else []

        addresses = lookup(
            ADDRESS_LOOKUP,
            "Your address",
            postcode_search=user_postcode.replace(" ", ""),
        )
        if not addresses:
            raise ValueError(f"No addresses found for postcode: {user_postcode}")
        # The council writes an 11 digit UPRN with a zero in front
        user_uprn = str(user_uprn or find_uprn(addresses, user_paon)).strip()
        user_uprn = user_uprn.lstrip("0")
        if user_uprn not in [row["uprn"].lstrip("0") for row in addresses]:
            raise ValueError(f"UPRN {user_uprn} not found for {user_postcode}")

        # The page's own steps: a key for the council's waste system, the period
        # its calendar covers, the jobs in it, and the calendar made from those
        token = lookup(TOKEN_LOOKUP, "Calendar", UPRN=user_uprn)[0]["liveToken"]
        period = lookup(PERIOD_LOOKUP, "Calendar", UPRN=user_uprn)[0]
        jobs = lookup(
            JOBS_LOOKUP,
            "Calendar",
            token=token,
            uPRN=user_uprn,
            calstartDate=period["calstartDate"],
            calendDate=period["calendDate"],
        )
        if not jobs:
            raise ValueError(f"No collections found for UPRN {user_uprn}")
        calendar = lookup(
            CALENDAR_LOOKUP,
            "Calendar",
            text1=",".join(job["ServiceDetail"] for job in jobs),
            UPRN=user_uprn,
        )
        soup = BeautifulSoup(calendar[0]["Results2"], features="html.parser")

        data = {"bins": []}
        current_month_year = None
        for li in soup.select("ul.wasteDates > li"):
            classes = li.get("class", [])
            if "MonthLabel" in classes:
                # For example "April 2025"; the first list is a key without dates
                current_month_year = li.get_text(strip=True)
            elif {"BlackBin", "GreenBin", "Recycling"} & set(classes):
                day = li.find("span", class_="wasteDay").get_text(strip=True)
                if not day:
                    continue
                collection_date = datetime.strptime(
                    f"{day} {current_month_year}", "%d %B %Y"
                )
                data["bins"].append(
                    {
                        "type": li.find("span", class_="wasteType").get_text(
                            strip=True
                        ),
                        "collectionDate": collection_date.strftime(date_format),
                    }
                )

        if not data["bins"]:
            raise ValueError(f"No collections found for UPRN {user_uprn}")

        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
