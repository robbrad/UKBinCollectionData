import re

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

CALENDAR_URL = (
    "https://www.stratford.gov.uk/waste-recycling/when-we-collect.cfm/part/calendar"
)
ADDRESS_URL = "https://api.stratford.gov.uk/v1/addresses/postcode/"


def find_uprn(session: requests.Session, postcode: str, paon: str) -> str:
    """The UPRN of a house, from the address search on the council's bin calendar page."""
    response = session.get(
        ADDRESS_URL + postcode.replace(" ", ""),
        params={"national": "false", "includeNonPostal": "false"},
        headers={
            "Origin": "https://www.stratford.gov.uk",
            "Referer": "https://www.stratford.gov.uk/",
        },
        timeout=30,
    )
    response.raise_for_status()
    addresses = [
        (str(a["uprn"]), [line.strip() for line in a["fullAddress"].splitlines()])
        for a in response.json().get("data") or []
    ]
    if not addresses:
        raise ValueError(f"The council lists no addresses for {postcode}")

    whole = [(uprn, " ".join(lines)) for uprn, lines in addresses]
    if not matching_addresses(whole, paon, lambda a: a[1]):
        # A named house has its number on the second line: "Rose Cottage", "8 High Street".
        # A flat has its building's number there, which is not the flat's own.
        named = [
            (uprn, " ".join(lines[1:]))
            for uprn, lines in addresses
            if not re.search(r"\b(flat|apartment|unit|office)\b", lines[0], re.I)
        ]
        if matching_addresses(named, paon, lambda a: a[1]):
            whole = named
    return select_unique_address(whole, paon, lambda a: a[1])[0]


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"

        user_uprn = kwargs.get("uprn")
        if not user_uprn:
            postcode = kwargs.get("postcode")
            paon = kwargs.get("paon") or kwargs.get("house_number")
            check_postcode(postcode)
            check_paon(paon)
            user_uprn = find_uprn(session, postcode, str(paon).strip())
        check_uprn(user_uprn)

        response = session.post(
            CALENDAR_URL,
            data={
                "frmAddress1": "",
                "frmAddress2": "",
                "frmAddress3": "",
                "frmAddress4": "",
                "frmPostcode": "",
                "frmUPRN": str(user_uprn),
            },
            timeout=30,
        )
        response.raise_for_status()
        table = BeautifulSoup(response.text, "html.parser").find("table", class_="table")
        if not table:
            raise ValueError(f"No bin calendar found for UPRN {user_uprn}")

        bin_types = [
            header.get_text(strip=True)
            for header in table.select("thead th.text-center strong")
        ]
        today = datetime.now().date()
        data = {"bins": []}
        for row in table.select("tbody tr"):
            date_cell = row.find("td")
            try:
                date = datetime.strptime(
                    date_cell.get_text(strip=True), "%A, %d/%m/%Y"
                ).date()
            except (ValueError, AttributeError):
                continue
            if date < today:
                continue
            # A cell has a title only when that bin is collected on the day
            cells = row.select("td.text-center")
            if len(cells) != len(bin_types):
                raise ValueError("Stratford's bin calendar has changed its layout")
            for bin_type, cell in zip(bin_types, cells):
                if cell.get("title", "").strip() not in ("", "Not Collected"):
                    data["bins"].append(
                        {
                            "type": bin_type,
                            "collectionDate": date.strftime(date_format),
                        }
                    )

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
