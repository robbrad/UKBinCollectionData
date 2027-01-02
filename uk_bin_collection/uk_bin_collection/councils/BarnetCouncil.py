import re

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FORM_URL = "https://myforms.barnet.gov.uk/homepage/11/find-your-bin-collection-day"


def choose_address(addresses: list, paon: str) -> tuple:
    """The one (uprn, address) pair for a house number or name, or an error.

    A named building has its number after the name, and its flats carry both: "Eva Court,
    14a Church Hill Road" and "Flat 1 Eva Court, 14a Church Hill Road". There "14a" means
    the building itself, if the council lists it.
    """
    if not matching_addresses(addresses, paon, lambda a: a[1]):
        named = [a for a in addresses if re.search(r", \d", a[1])]
        named = matching_addresses(named, paon, lambda a: a[1].split(", ", 1)[1])
        for address in named:
            building = address[1].split(", ", 1)[0]
            if all(a[1].split(", ", 1)[0].endswith(building) for a in named):
                return address
    return select_unique_address(addresses, paon, lambda a: a[1])


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(postcode)
        check_paon(paon)

        # Both steps of the council's form are plain GET requests in one session
        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        response = session.get(
            FORM_URL, params={"postcode": postcode, "submit": "Find"}, timeout=30
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        addresses = [
            (option["value"], " ".join(option.get_text().split()))
            for option in soup.select("#bin_collection_address option[value]")
            if option["value"]
        ]
        if not addresses:
            raise ValueError(f"The council lists no addresses for {postcode}.")
        uprn, _ = choose_address(addresses, str(paon).strip())

        response = session.get(
            FORM_URL, params={"address": uprn, "submit": "Find"}, timeout=30
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        data = {"bins": []}
        for item in soup.select("li.bin-collection"):
            heading = item.select_one(".bin-collection__heading")
            date_text = item.select_one(".bin-collection__date")
            if not heading or not date_text:
                continue
            # "Monday, 4th January": the page gives no year
            found = re.search(r"(\d{1,2})\w{2} ([A-Z][a-z]+)", date_text.get_text())
            if not found:
                continue
            date = get_nearest_occurrence_from_day_month(
                datetime.strptime(
                    f"{found.group(1)} {found.group(2)} {datetime.now().year}",
                    "%d %B %Y",
                )
            )
            data["bins"].append(
                {
                    "type": heading.get_text(strip=True),
                    "collectionDate": date.strftime(date_format),
                }
            )
        if not data["bins"]:
            raise ValueError("The council's page shows no collection dates.")
        return data
