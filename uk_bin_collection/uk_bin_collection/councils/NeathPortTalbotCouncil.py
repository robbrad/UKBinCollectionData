import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FINDER_URL = (
    "https://www.npt.gov.uk/bins-and-recycling/equipment-and-collections/bin-day-finder/"
)


def submit(session, soup: BeautifulSoup, field_id: str, value: str, button: str):
    """Send the form that holds a field, with that field filled in."""
    field = soup.find(id=field_id)
    form = field.find_parent("form") if field else None
    if not form:
        raise ValueError("The council's bin day finder has changed or is unavailable.")
    data = {
        hidden["name"]: hidden.get("value", "")
        for hidden in form.find_all("input", attrs={"name": True, "type": "hidden"})
    }
    data.update({field["name"]: value, "action": button})
    response = session.post(
        urljoin(FINDER_URL, form.get("action")), data=data, timeout=30
    )
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def choose_address(addresses: list, paon: str) -> tuple:
    """The one (uprn, address) pair for a house number or name, or an error."""
    if not matching_addresses(addresses, paon, lambda a: a[1]):
        # A name can come before the number: "FLAT, 1, BRIDGE STREET"
        numbered = matching_addresses(
            [a for a in addresses if re.search(r",\s*\d", a[1])],
            paon,
            lambda a: re.search(r",\s*(\d.*)", a[1])[1],
        )
        if len(numbered) == 1:
            return numbered[0]
    return select_unique_address(addresses, paon, lambda a: a[1])


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        paon = kwargs.get("paon") or kwargs.get("house_number")
        postcode = kwargs.get("postcode")
        check_paon(paon)
        check_postcode(postcode)

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        response = session.get(FINDER_URL, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        soup = submit(session, soup, "PostCode", postcode, "Find address")
        addresses = [
            (option["value"], option.get_text(" ", strip=True))
            for option in soup.select("#Address option[value]")
            if option["value"]
        ]
        if not addresses:
            raise ValueError(f"The council lists no addresses for {postcode}.")
        uprn, _ = choose_address(addresses, paon)
        soup = submit(session, soup, "Address", uprn, "Find bin day")

        # A heading per day, such as "Monday, 4 January (Tomorrow)", then a block with
        # a card per bin
        data = {"bins": []}
        for heading in soup.select("#contentInner h2"):
            found = re.match(
                r"\w+day, (\d{1,2}) ([A-Z][a-z]+)",
                " ".join(heading.get_text(" ", strip=True).split()),
            )
            if not found:
                continue
            date = get_nearest_occurrence_from_day_month(
                datetime.strptime(
                    f"{found.group(1)} {found.group(2)} {datetime.now().year}",
                    "%d %B %Y",
                )
            )
            for card in heading.find_next_sibling("div").select("div.bin-card-body"):
                name = card.find("a").get_text(strip=True)
                container = card.find("span").get_text(strip=True)
                data["bins"].append(
                    {
                        "type": f"{name} ({container})",
                        "collectionDate": date.strftime(date_format),
                    }
                )
        if not data["bins"]:
            raise ValueError("The council's page shows no collection dates.")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
