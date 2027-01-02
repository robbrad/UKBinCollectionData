import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FORM_URL = "https://forms.newforest.gov.uk/ufs/FIND_MY_BIN_BAR.eb"


def submit(session: requests.Session, soup: BeautifulSoup, values: dict) -> BeautifulSoup:
    """Send the page's form with its Submit button, as a browser without scripts would."""
    form = soup.find("form")
    button = soup.find("input", type="submit", value="Submit")
    if not form or not button:
        raise ValueError("The council's bin day form has changed or is unavailable.")
    fields = {
        field["name"]: field.get("value", "")
        for field in soup.find_all(
            "input", attrs={"name": True, "type": ["hidden", "text"]}
        )
    }
    response = session.post(
        urljoin(FORM_URL, form["action"]),
        data={**fields, **values, button["name"]: button["value"]},
        timeout=30,
    )
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


class CouncilClass(AbstractGetBinDataClass):
    """
    The council's checker is an Ebase form in three steps: postcode, address (by UPRN),
    and a table with every date of the coming weeks.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")
        check_uprn(uprn)
        check_postcode(postcode)
        # The form only finds postcodes written with a space
        postcode = re.sub(r"\s+", "", postcode).upper()
        postcode = f"{postcode[:-3]} {postcode[-3:]}"

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        response = session.get(FORM_URL, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        postcode_box = soup.find("input", type="text")
        if not postcode_box:
            raise ValueError("The council's bin day form has changed or is unavailable.")
        soup = submit(session, soup, {postcode_box["name"]: postcode})

        addresses = soup.find("select")
        if not addresses:
            raise ValueError(f"The council lists no addresses for {postcode}.")
        uprn = str(uprn).lstrip("0")
        if not addresses.find("option", value=uprn):
            raise ValueError(f"The council does not list UPRN {uprn} in {postcode}.")
        soup = submit(session, soup, {addresses["name"]: uprn})

        data = {"bins": []}
        for row in soup.find_all(class_="eb-1j4UaesZ-tableRow"):
            cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td")]
            data["bins"].append(
                {
                    "type": cells[1],
                    "collectionDate": datetime.strptime(
                        cells[0], "%A %B %d, %Y"
                    ).strftime(date_format),
                }
            )
        if not data["bins"]:
            raise ValueError("The council's page shows no collection dates.")
        return data
