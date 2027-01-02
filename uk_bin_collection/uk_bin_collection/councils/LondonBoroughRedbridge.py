import re
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import (
    check_paon,
    check_uprn,
    date_format,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

URL = "https://my.redbridge.gov.uk/RecycleRefuse"
SEARCH_URL = "https://my.redbridge.gov.uk/Shared/SearchAddress"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# Bin type, the class of its section and the prefix of the classes inside it
SECTIONS = (
    ("Refuse", "refuse-container", "refuse"),
    ("Recycling", "recycle-container", "recycling"),
    ("Food Waste", "food-container", "food"),
    ("Garden Waste", "garden-container", "garden"),
)


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def _find_uprn(self, postcode: str, paon: str) -> str:
        """Looks the address up in the council's own list"""
        response = requests.get(
            SEARCH_URL,
            params={
                "searchText": postcode,
                "commercialOnly": "False",
                "searchUkWide": "False",
            },
            headers={**HEADERS, "X-Requested-With": "XMLHttpRequest"},
            timeout=30,
        )
        response.raise_for_status()
        wanted = re.sub(r"\s+", "", postcode).upper()
        soup = BeautifulSoup(response.text, features="html.parser")
        addresses = [
            (link["data-uprn"], link.get("data-address") or "")
            for link in soup.select("a[data-uprn]")
            if re.sub(r"\s+", "", link.get("data-postcode") or "").upper() == wanted
        ]
        if not addresses:
            raise ValueError(f"No addresses found for postcode {postcode}")
        return select_unique_address(addresses, paon, label=lambda a: a[1])[0]

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = str(kwargs.get("uprn") or "").strip()
        postcode = str(kwargs.get("postcode") or "").strip()
        if not uprn and postcode:
            paon = kwargs.get("paon") or kwargs.get("house_number")
            check_paon(paon)
            uprn = self._find_uprn(postcode, paon)
        check_uprn(uprn)
        if not uprn.isdigit():
            raise ValueError(f"Invalid UPRN: {uprn}")

        # The site remembers the chosen address in this cookie and shows its dates
        response = requests.get(
            URL,
            headers=HEADERS,
            cookies={"RedbridgeIV3LivePref": f"uprn={uprn}"},
            timeout=30,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, features="html.parser")

        data = {"bins": []}
        for bin_type, section_class, prefix in SECTIONS:
            section = soup.find(class_=section_class)
            if not section:
                continue
            for entry in section.find_all(class_="garden-collection-postdate"):
                day = entry.find(class_=f"{prefix}-garden-collection-day-numeric")
                month = entry.find(class_=f"{prefix}-collection-month")
                if not day or not month:
                    continue
                text = re.sub(r"\s+", " ", f"{day.get_text()} {month.get_text()}")
                collection_date = datetime.strptime(text.strip(), "%d %B %Y")
                data["bins"].append(
                    {
                        "type": bin_type,
                        "collectionDate": collection_date.strftime(date_format),
                    }
                )

        if not data["bins"]:
            raise ValueError(f"No collection dates found for UPRN {uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
