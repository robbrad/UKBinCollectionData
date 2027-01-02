import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FORM_URL = "https://forms.ceredigion.gov.uk/ebase/ufsmain?formid=REFUSE_ROUTES"
POSTCODE_AT_END = re.compile(r"[\s,]*[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\s*$", re.IGNORECASE)


def submit(session, soup: BeautifulSoup, values: dict, button: str = None) -> BeautifulSoup:
    """Send the page's form, with one of its buttons if it has any."""
    form = soup.find("form")
    fields = {
        field["name"]: field.get("value", "")
        for field in soup.find_all(
            "input", attrs={"name": True, "type": ["hidden", "text"]}
        )
    }
    fields.update(values)
    if button:
        pressed = soup.find("input", type="submit", value=button)
        if not form or not pressed:
            raise ValueError("The council's postcode search has changed or is unavailable.")
        fields[pressed["name"]] = button
    response = session.post(
        urljoin(FORM_URL, form["action"]),
        data=fields,
        timeout=30,
    )
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def choose_address(addresses: list, wanted: str) -> tuple:
    """
    The one (value, address) pair for an address, or an error.

    Within a postcode the start of an address is enough, so what comes after the house
    may be worded differently: the later parts are dropped one by one, and last of all
    the street after a house number.
    """
    while POSTCODE_AT_END.search(wanted):
        wanted = POSTCODE_AT_END.sub("", wanted)
    parts = wanted.split(",")
    attempts = [",".join(parts[:count]) for count in range(len(parts), 0, -1)]
    number = re.match(r"\s*\d+\s?[A-Z]?\b", wanted, re.IGNORECASE)
    if number:
        attempts.append(number.group().replace(" ", ""))
    for attempt in attempts:
        if attempt.strip() and matching_addresses(addresses, attempt, lambda a: a[1]):
            return select_unique_address(addresses, attempt, lambda a: a[1])
    return select_unique_address(addresses, wanted, lambda a: a[1])


class CouncilClass(AbstractGetBinDataClass):
    """
    The council's postcode search is an Ebase form in four steps: postcode, address,
    a page that confirms the address, and the next date of each collection.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        paon = kwargs.get("paon") or kwargs.get("house_number")
        postcode = kwargs.get("postcode")
        check_paon(paon)
        check_postcode(postcode)

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        response = session.get(FORM_URL, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        postcode_box = soup.find("input", type="text")
        if not postcode_box:
            raise ValueError("The council's postcode search has changed or is unavailable.")
        soup = submit(session, soup, {postcode_box["name"]: postcode}, "Find Address")

        dropdown = soup.find("select")
        if not dropdown:
            raise ValueError(f"The council lists no addresses for {postcode}.")
        addresses = [
            (option["value"], option.get_text(" ", strip=True))
            for option in dropdown.find_all("option")
            if option.get("value")
        ]
        value, _ = choose_address(addresses, paon)
        # Choosing an address is a submit of its own, marked in the dropdown's hidden field
        soup = submit(
            session,
            soup,
            {dropdown["name"]: value, dropdown["data-ebv-changeaction"]: "X"},
        )
        soup = submit(session, soup, {}, "Next")

        # Each schedule ("Weekly", "Every 3 weeks") is a panel with its next date, followed
        # by one image block per bin
        data = {"bins": []}
        for panel in soup.find_all("div", class_="mb-3"):
            found = re.search(
                r"Next collection:\s*\w+day\s+(\d{1,2})(?:st|nd|rd|th)?\s+(\w+)",
                panel.get_text(" ", strip=True),
            )
            if not found:
                continue
            date = get_nearest_occurrence_from_day_month(
                datetime.strptime(
                    f"{found.group(1)} {found.group(2)} {datetime.now().year}",
                    "%d %B %Y",
                )
            )
            for block in panel.find_next_siblings("div", class_="waste_image"):
                label = block.find("span")
                if label:
                    data["bins"].append(
                        {
                            "type": label.get_text(strip=True),
                            "collectionDate": date.strftime(date_format),
                        }
                    )
        if not data["bins"]:
            raise ValueError("The council's page shows no collection dates.")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
