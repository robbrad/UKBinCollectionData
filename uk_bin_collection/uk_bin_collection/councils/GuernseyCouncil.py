import re
from datetime import date, datetime
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import (
    date_format,
    remove_ordinal_indicator_from_date_string,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://guernsey.isl-fusion.com"
REQUEST_TIMEOUT = 30


def format_postcode(postcode: str) -> str:
    """The postcode in capitals with its space, which the address search needs."""
    compact = re.sub(r"\s+", "", postcode or "").upper()
    if not re.fullmatch(r"GY\d{1,2}\d[A-Z]{2}", compact):
        raise ValueError(f"'{postcode}' is not a Guernsey postcode, such as GY1 1BB.")
    return f"{compact[:-3]} {compact[-3:]}"


def parse_day(title: str, today: date) -> date:
    """The date in a calendar cell, e.g. "Friday 1st January 2027".

    The calendar leaves out the year when it is the current one.
    """
    text = remove_ordinal_indicator_from_date_string(title)
    if not re.search(r"\d{4}$", text):
        text = f"{text} {today.year}"
    return datetime.strptime(text, "%A %d %B %Y").date()


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = format_postcode(kwargs.get("postcode"))
        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"

        response = session.get(
            f"{BASE_URL}/address/{quote(postcode)}", timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()
        links = BeautifulSoup(response.json()["html"], "html.parser").select(
            "a[href^='/view/']"
        )
        if not links:
            raise ValueError(f"No addresses were found for {postcode}.")
        link = select_unique_address(
            links,
            kwargs.get("paon"),
            label=lambda option: option.get_text(" ", strip=True),
        )

        # The page shows the calendar for the month from today
        response = session.get(urljoin(BASE_URL, link["href"]), timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        today = datetime.now().date()
        collections = set()
        for cell in BeautifulSoup(response.text, "html.parser").select(
            "td:has(abbr[title]):has(img[title])"
        ):
            day = parse_day(cell.find("abbr")["title"], today)
            if day >= today:
                collections.update(
                    (day, image["title"]) for image in cell.select("img[title]")
                )

        return {
            "bins": [
                {"type": bin_type, "collectionDate": day.strftime(date_format)}
                for day, bin_type in sorted(collections)
            ]
        }
