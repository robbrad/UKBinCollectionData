from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup, Tag

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FIND_ADDRESS_URL = "https://area.southnorfolkandbroadland.gov.uk/FindAddress"
REQUEST_TIMEOUT = 30
# The site answers 403 to the default requests user agent. It also shows a Cloudflare bot
# check to a Selenium browser once the postcode is submitted, so don't go back to one.
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
}


def check_response(response: requests.Response) -> None:
    if response.status_code == 403:
        raise ValueError(
            "Broadland's website refused the request (its Cloudflare bot check). "
            "It may work again later."
        )
    response.raise_for_status()


def submit_form(
    session: requests.Session, page_url: str, field: Tag, value: str
) -> requests.Response:
    """Submits the form that `field` belongs to, with its hidden values and `value`."""
    form = field.find_parent("form")
    data = {
        hidden["name"]: hidden.get("value", "")
        for hidden in form.select("input[type=hidden][name]")
    }
    data[field["name"]] = value
    response = session.post(
        urljoin(page_url, form.get("action") or page_url),
        data=data,
        timeout=REQUEST_TIMEOUT,
    )
    check_response(response)
    return response


def find_field(response: requests.Response, field_id: str) -> Tag | None:
    return BeautifulSoup(response.text, "html.parser").find(id=field_id)


def match_address(options: list[Tag], paon: str) -> str:
    """The value of the address that is `paon` in full, or that starts with it."""
    wanted = paon.lower().strip()
    for option in options:
        address = option.text.lower().strip()
        if address == wanted or address.startswith(f"{wanted} "):
            return option["value"]
    raise ValueError(
        f"Could not find a matching address for '{paon}'. "
        f"Available options: {[option.text.strip() for option in options]}"
    )


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon")
        check_paon(paon)

        session = requests.Session()
        session.headers.update(HEADERS)

        response = session.get(FIND_ADDRESS_URL, timeout=REQUEST_TIMEOUT)
        check_response(response)
        postcode_field = find_field(response, "Postcode")
        if postcode_field is None:
            raise ValueError("Broadland's address search has changed: no postcode box")

        response = submit_form(session, response.url, postcode_field, postcode)
        address_field = find_field(response, "UprnAddress")
        if address_field is None:
            raise ValueError(f"Broadland found no addresses for postcode {postcode}")

        # The first option is a count ("40 addresses found") with an empty value
        options = address_field.select('option[value]:not([value=""])')
        address = match_address(options, str(paon))
        response = submit_form(session, response.url, address_field, address)
        return {"bins": self.read_collections(response.text)}

    @staticmethod
    def read_collections(html: str) -> list[dict]:
        heading = BeautifulSoup(html, "html.parser").find(
            "h4", string=re.compile("Your next collections")
        )
        if heading is None:
            raise ValueError("Broadland did not show any collections for this address")

        bins = []
        for block in heading.find_next_siblings("div", class_="my-2"):
            name = block.find("strong")
            if name is None:
                continue
            # A service the address does not have is listed without a date
            date = re.search(r"\d{1,2} [A-Z][a-z]+ \d{4}", block.get_text(" "))
            if date is None:
                continue
            bins.append(
                {
                    "type": name.text.replace("(if applicable)", "").strip(),
                    "collectionDate": datetime.strptime(
                        date.group(), "%d %B %Y"
                    ).strftime(date_format),
                }
            )
        bins.sort(key=lambda b: datetime.strptime(b["collectionDate"], date_format))
        return bins
