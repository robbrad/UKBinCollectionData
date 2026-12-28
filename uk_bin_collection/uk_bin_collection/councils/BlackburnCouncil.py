from datetime import date, datetime

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

SCHEDULE_URL = "https://blackburn.gov.uk/waste-collection-schedule"
REQUEST_TIMEOUT_SECONDS = 30


def parse_collection_schedule(html: str, uprn: str, today: date) -> dict:
    """Parse the council's per-UPRN collection calendar page.

    Raises ValueError if the page holds no calendar (for example a
    non-domestic property) so a caller never sees a silent empty result.
    """
    soup = BeautifulSoup(html, "html.parser")
    days = soup.select("li.waste-collection__day")
    if not days:
        raise ValueError(
            f"No collection schedule found for UPRN {uprn}. Check it is a "
            "domestic property."
        )

    bins = []
    for day in days:
        time_tag = day.select_one("time[datetime]")
        type_tag = day.select_one(".waste-collection__day--type")
        if time_tag is None or type_tag is None:
            raise ValueError("Unexpected collection calendar markup")
        collection_date = datetime.strptime(time_tag["datetime"], "%Y-%m-%d")
        if collection_date.date() < today:
            continue
        bins.append(
            {
                "type": type_tag.get_text(strip=True),
                "collectionDate": collection_date.strftime(date_format),
            }
        )

    if not bins:
        raise ValueError(f"No upcoming collections found for UPRN {uprn}")
    bins.sort(key=lambda x: datetime.strptime(x["collectionDate"], date_format))
    return {"bins": bins}


def find_uprn(postcode: str, paon: str) -> str:
    """Resolve a UPRN from postcode and house number via the council's address list."""
    response = requests.get(
        f"{SCHEDULE_URL}/find",
        params={"postcode": postcode},
        headers={"User-Agent": get_scraper_user_agent()},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    options = [
        (option["value"], option.get_text(strip=True))
        for option in soup.select("select[name=uprn] option")
        if option.get("value")
    ]
    if not options:
        raise ValueError(f"No addresses found for postcode {postcode}")
    return select_unique_address(options, paon, label=lambda option: option[1])[0]


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        if not uprn:
            postcode = kwargs.get("postcode")
            paon = kwargs.get("paon") or kwargs.get("house_number")
            check_postcode(postcode)
            check_paon(paon)
            uprn = find_uprn(postcode, paon)
        check_uprn(uprn)

        response = requests.get(
            f"{SCHEDULE_URL}/view/{uprn}",
            headers={"User-Agent": get_scraper_user_agent()},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return parse_collection_schedule(response.text, uprn, date.today())
