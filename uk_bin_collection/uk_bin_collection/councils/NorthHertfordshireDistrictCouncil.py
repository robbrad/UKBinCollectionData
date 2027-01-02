import json
import re

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

SITE = "https://waste.nc.north-herts.gov.uk"
SEARCH_PAGE = f"{SITE}/w/webpage/find-bin-collection-day-input-address"
AJAX = {"X-Requested-With": "XMLHttpRequest"}
NEXT_COLLECTION = re.compile(
    r"Next collection\s+(?:on\s+)?"
    r"([A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+\d{4})"
)


def load_content(session: requests.Session, url: str) -> tuple:
    """(soup, token) of a page: the portal sends an empty page, then its content as JSON."""
    response = session.get(url, timeout=30)
    response.raise_for_status()
    token = re.search(r"var CSRF = '([0-9a-f]+)'", response.text)
    if not token:
        raise ValueError("The council's bin day page has changed or is unavailable.")
    content = session.post(
        response.url,
        data={"_update_page_content_request": 1, "form_check_ajax": token.group(1)},
        headers=AJAX,
        timeout=30,
    )
    content.raise_for_status()
    return BeautifulSoup(content.json()["data"], "html.parser"), token.group(1)


def find_addresses(session, form, token: str, postcode: str) -> list:
    """(id, address) pairs that the address box suggests for a postcode."""
    box = form.find(attrs={"data-instance_name": re.compile("type_ahead")})
    params = json.loads(box["data-params"])
    query = form["data-submit_destination"].split("?", 1)[1]
    response = session.post(
        f"{SITE}/w/ajax?{query}&ajax_action=html_get_type_ahead_results",
        data={
            "levels": params["levels"],
            "search_string": postcode,
            "display_limit": params["display_limit"],
            "form_check_ajax": token,
        },
        headers=AJAX,
        timeout=30,
    )
    response.raise_for_status()
    results = BeautifulSoup(response.text, "html.parser")
    return [
        (item["data-id"], item.get_text(" ", strip=True))
        for item in results.select("li[data-id]")
    ]


def match_address(addresses: list, paon: str) -> tuple:
    """
    The one (id, address) pair for a house number or name, or an error. A building's name
    can come before its number, as in "The Bull 28 High Street". That address only counts
    when the street is given too, and never when it is a flat in the building.
    """
    if re.match(r"\d+[A-Za-z]?,?\s+[A-Za-z]{2}", paon.strip()) and not matching_addresses(
        addresses, paon, lambda a: a[1]
    ):
        named = [
            (address, found.group(1))
            for address in addresses
            if (found := re.match(r"\D+\s(\d.*)", address[1]))
            and not re.search(r"\b(flat|apartment|unit|room|studio)\b", address[1], re.I)
        ]
        if matching_addresses(named, paon, lambda n: n[1]):
            return select_unique_address(named, paon, lambda n: n[1])[0]
    return select_unique_address(addresses, paon, lambda a: a[1])


def choose_address(session, form, token: str, address_id: str) -> str:
    """Submit the form for one address and return the link to its bin days."""
    fields = {
        field["name"]: field.get("value", "")
        for field in form.find_all("input", attrs={"name": True})
    }
    fields[form.find("input", class_="relation_path_value")["name"]] = address_id
    fields.update({"_update_page_content_request": 1, "form_check_ajax": token})
    response = session.post(
        SITE + form["data-submit_destination"],
        data=fields,
        headers=AJAX,
        timeout=30,
    )
    response.raise_for_status()
    link = response.json().get("redirect_url")
    if not link:
        raise ValueError("The council's form did not accept the address.")
    return SITE + link


class CouncilClass(AbstractGetBinDataClass):
    """
    The council uses a Netcall Liberty Create portal: search for a postcode, choose an
    address, and the portal redirects to a page with the next date of each bin. These
    are the calls its pages make. No UPRN shortcut exists, as every link is signed for
    the session.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(postcode)
        check_paon(paon)
        # The search only finds postcodes written with a space
        postcode = re.sub(r"\s+", "", postcode).upper()
        postcode = f"{postcode[:-3]} {postcode[-3:]}"

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        soup, token = load_content(session, SEARCH_PAGE)
        form = soup.find("form", attrs={"data-submit_destination": True})
        if not form:
            raise ValueError("The council's bin day page shows no address search.")

        addresses = find_addresses(session, form, token, postcode)
        address_id, _ = match_address(addresses, str(paon))
        soup, _ = load_content(session, choose_address(session, form, token, address_id))

        # Each bin is a table that starts with its name. The page holds them twice, once
        # for small screens.
        collections = set()
        for record in soup.select(".listing_template_record"):
            name = record.find("strong")
            found = NEXT_COLLECTION.search(record.get_text(" ", strip=True))
            if not name or not found:
                continue
            date = datetime.strptime(
                remove_ordinal_indicator_from_date_string(found.group(1)),
                "%A %d %B %Y",
            )
            bin_type = name.get_text(" ", strip=True).replace(" and ", " & ")
            collections.add((date, bin_type))
        if not collections:
            raise ValueError("The council's page shows no collection dates.")

        return {
            "bins": [
                {"type": bin_type, "collectionDate": date.strftime(date_format)}
                for date, bin_type in sorted(collections)
            ]
        }
