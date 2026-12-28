import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

CALENDAR_URL = (
    "https://www.stratford.gov.uk/waste-recycling/when-we-collect.cfm/part/calendar"
)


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
            raise ValueError(
                "Stratford-on-Avon needs a UPRN. Find yours at "
                "https://www.findmyaddress.co.uk/search"
            )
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
        table = BeautifulSoup(response.text, "html.parser").find(
            "table", class_="table"
        )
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
