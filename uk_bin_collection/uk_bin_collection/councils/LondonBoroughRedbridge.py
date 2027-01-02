import re
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import check_uprn, date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

URL = "https://my.redbridge.gov.uk/RecycleRefuse"

# Bin type, the class of its section and the prefix of the classes inside it
SECTIONS = (
    ("Refuse", "refuse-container", "refuse"),
    ("Recycling", "recycle-container", "recycling"),
    ("Garden Waste", "garden-container", "garden"),
)


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = str(kwargs.get("uprn") or "").strip()
        check_uprn(uprn)
        if not uprn.isdigit():
            raise ValueError(f"Invalid UPRN: {uprn}")

        # The site remembers the chosen address in this cookie and shows its dates
        response = requests.get(
            URL,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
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
