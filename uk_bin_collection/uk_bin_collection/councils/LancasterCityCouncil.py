import re

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


# Specific recycling streams must precede the generic "Recycling" prefix.
BIN_TYPES = (
    "Domestic Waste",
    "Garden Waste",
    "Recycling Red",
    "Recycling Yellow",
    "Recycling",
    "Food Waste",
)

SUFFIXES = (
    " Collection Service",
    " Collection - refer to calendar for stream",
)


FLAT = re.compile(r"\b(flat|apartment|apt|unit|maisonette|annexe?|floor|studio|room)\b", re.I)


def find_address(addresses: list, paon: str) -> tuple:
    """
    Pick the (text, link) of a house from addresses like "11, QUEEN STREET, LANCASTER"
    or "13, FLAT 1, QUEEN STREET, LANCASTER". A house with a name has its number second.
    """
    matches = matching_addresses(addresses, paon, label=lambda a: a[0])
    if not matches and paon[:1].isdigit():
        # The number of a house with a name comes after the name
        matches = matching_addresses(
            [a for a in addresses if not a[0][:1].isdigit()],
            paon,
            label=lambda a: a[0].partition(",")[2].strip(),
        )
    if len(matches) > 1 and not FLAT.search(paon):
        # A bare house number is the house itself, not the flat above it
        matches = [a for a in matches if not FLAT.search(a[0])] or matches
    if len(matches) == 1:
        return matches[0]
    raise ValueError(
        f"{len(matches)} addresses match '{paon}', one needed. Addresses found: "
        + "; ".join(a[0] for a in (matches or addresses)[:10])
    )


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_paon = str(kwargs.get("paon") or kwargs.get("house_number") or "").strip()
        user_postcode = kwargs.get("postcode")
        check_paon(user_paon)
        check_postcode(user_postcode)

        root_url = "https://lcc-wrp.whitespacews.com/"
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
            }
        )

        # The search box takes only the number or the name, not the street
        number = re.match(r"\d+\w*", user_paon)
        search = number.group() if number else user_paon.split(",")[0]

        # The portal starts a new session for an address search that has no "Track" ID
        # yet, so there is no need to load its home page first (1 to 2 seconds).
        response = session.post(
            f"{root_url}mop.php",
            params={"serviceID": "A", "seq": "2"},
            data={
                "address_name_number": search,
                "address_street": "",
                "street_town": "",
                "address_postcode": user_postcode,
            },
            timeout=30,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, features="html.parser")

        # The search finds "1" in "11" and "Flat 1" too, so pick the exact house
        addresses = [
            (link.get_text(" ", strip=True), link["href"])
            for link in soup.select("#property_list a[href*='seq=3']")
        ]
        _, href = find_address(addresses, user_paon)

        response = session.get(requests.compat.urljoin(root_url, href), timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, features="html.parser")

        bindata = {"bins": []}
        # Every collection is its own list: an icon, the date and the bin
        for row in soup.select("#scheduled-collections ul.displayinlineblock"):
            items = [li.get_text(strip=True) for li in row.find_all("li")]
            bin_type = next((t for t in BIN_TYPES if items[2].startswith(t)), None)
            if bin_type is None:
                bin_type = items[2]
                for suffix in SUFFIXES:
                    bin_type = bin_type.removesuffix(suffix)
            bindata["bins"].append(
                {
                    "type": bin_type,
                    "collectionDate": datetime.strptime(
                        items[1], date_format
                    ).strftime(date_format),
                }
            )

        if not bindata["bins"]:
            raise ValueError("No collections found for this address.")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return bindata
