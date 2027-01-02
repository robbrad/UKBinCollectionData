from datetime import datetime

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import (
    check_uprn,
    date_format,
    remove_ordinal_indicator_from_date_string,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://maps.monmouthshire.gov.uk/getdata.aspx"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
    )
}


def parse_collection_date(text: str) -> datetime:
    """
    Read a date such as "Monday 4th January". The page gives no year, so take
    the one closest to today in which the date falls on that weekday.
    """
    weekday, day_and_month = remove_ordinal_indicator_from_date_string(
        " ".join(text.split())
    ).split(" ", 1)
    today = datetime.now()
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            candidate = datetime.strptime(f"{day_and_month} {year}", "%d %B %Y")
        except ValueError:
            continue  # 29 February outside a leap year
        if candidate.strftime("%A").lower() == weekday.lower():
            candidates.append(candidate)
    if not candidates:
        raise ValueError(f"Could not read the collection date '{text}'")
    return min(candidates, key=lambda candidate: abs(candidate - today))


class CouncilClass(AbstractGetBinDataClass):
    """
    Monmouthshire's "My House" page is Astun iShare. Its data service returns
    the "Waste Collections" panel on its own, without the rest of the page.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        response = requests.get(
            API_URL,
            params={
                "RequestType": "LocalInfo",
                "ms": "Monmouthshire/MyHouse",
                "group": "Waste Collections",
                "format": "JSON",
                "uid": user_uprn,
            },
            headers=HEADERS,
            timeout=30,
        )
        response.raise_for_status()
        if response.text.startswith("ERROR"):
            raise ValueError(f"No data for UPRN {user_uprn}: {response.text[:200]}")

        collections = []
        for entry in response.json():
            for result in entry["Results"].values():
                # Each bin is a piece of the page's HTML
                panel = BeautifulSoup(result.get("_") or "", "html.parser")
                heading = panel.find("h4")
                date_tag = panel.find("p")
                if (
                    not heading
                    or not date_tag
                    or "Your next collection date is"
                    not in " ".join(date_tag.text.split())
                ):
                    continue
                collections.append(
                    (
                        parse_collection_date(date_tag.find("strong").text),
                        " ".join(heading.text.split()),
                    )
                )
        if not collections:
            raise ValueError(f"No collection dates found for UPRN {user_uprn}")

        collections.sort(key=lambda c: c[0])
        return {
            "bins": [
                {
                    "type": bin_type,
                    "collectionDate": collection_date.strftime(date_format),
                }
                for collection_date, bin_type in collections
            ]
        }
