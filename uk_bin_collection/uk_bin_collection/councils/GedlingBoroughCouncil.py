import json

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

SITE = "https://waste.digital.gedling.gov.uk"
CHECKER_URL = f"{SITE}/w/webpage/bin-collections"
AJAX = {"X-Requested-With": "XMLHttpRequest"}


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


def find_address_form(soup: BeautifulSoup) -> tuple:
    """(form, name of its address field): the field's settings hold its name."""
    for form in soup.find_all("form", attrs={"data-submit_destination": True}):
        for widget in form.find_all(attrs={"data-params": True}):
            template = json.loads(widget["data-params"]).get("template_data")
            if isinstance(template, dict) and "postcode_search" in template:
                return form, template["mats"]["input_attributes"]["name"]
    raise ValueError("The council's bin day page shows no address search.")


def find_addresses(session, form, field: str, token: str, postcode: str) -> list:
    """(id, address) pairs that the council holds for a postcode."""
    # The name is payload[page][group][cell][formtable][row][fragment]
    parts = re.findall(r"\[([^\]]+)\]", field)
    response = session.post(
        f"{SITE}{form['data-submit_destination']}&widget_action=fragment_action",
        data={
            "code_action": "search",
            "code_params": json.dumps({"search_item": postcode}),
            "fragment_action": "handle_event",
            "fragment_id": parts[-1],
            "fragment_collection_class": "formtable",
            "action_cell_id": parts[2],
            "action_page_id": parts[0],
            "form_check_ajax": token,
        },
        headers=AJAX,
        timeout=30,
    )
    response.raise_for_status()
    found = response.json().get("response") or {}
    # "text" is the number of addresses. With none, "options" holds only a message.
    if not int(found.get("text") or 0):
        raise ValueError(f"No addresses found for postcode {postcode}")
    return [
        (str(option["id"]), option["summary_address"]) for option in found["options"]
    ]


def choose_address(session, form, field: str, token: str, address_id: str) -> str:
    """Submit the form for one address and return the link to its bin days."""
    button = form.select_one("input[name][type=submit]")
    if not button:
        raise ValueError("The council's address form has changed.")
    fields = {
        item["name"]: item.get("value", "")
        for item in form.select("input[name][type=hidden]")
    }
    fields[field] = address_id
    fields[button["name"]] = button.get("value", "")
    fields["submit_fragment_id"] = re.findall(r"\[([^\]]+)\]", button["name"])[-1]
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
    address, and the portal redirects to a page with the next collections. These are the
    calls its pages make.
    """

    def parse_collections(self, soup: BeautifulSoup) -> dict:
        """Read the "Next collections" table: a service name and a date per row."""
        today = datetime.now().date()
        data = {"bins": []}
        for row in soup.select("table tbody tr"):
            # The page's script writes the names, but each cell also holds its value
            values = [
                cell["data-current_value"].strip()
                for cell in row.find_all(attrs={"data-current_value": True})
            ]
            if len(values) != 2:
                continue
            bin_type, date_text = values
            if not bin_type:
                raise ValueError("The council's page has a collection without a name.")
            date = datetime.strptime(date_text, "%d/%m/%Y").date()
            if date < today:
                continue
            data["bins"].append(
                {"type": bin_type, "collectionDate": date.strftime(date_format)}
            )
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        check_paon(user_paon)
        # The search only finds postcodes written with a space
        postcode = re.sub(r"\s+", "", user_postcode).upper()
        postcode = f"{postcode[:-3]} {postcode[-3:]}"

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        soup, token = load_content(session, CHECKER_URL)
        form, field = find_address_form(soup)
        addresses = find_addresses(session, form, field, token, postcode)
        address_id, address = select_unique_address(
            addresses, user_paon, lambda a: a[1]
        )
        link = choose_address(session, form, field, token, address_id)
        soup, _ = load_content(session, link)

        data = self.parse_collections(soup)
        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for {address}")
        return data
