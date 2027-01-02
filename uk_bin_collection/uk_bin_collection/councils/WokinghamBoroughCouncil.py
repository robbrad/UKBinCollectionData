import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

PAGE_URL = "https://www.wokingham.gov.uk/rubbish-and-recycling/waste-collection/find-your-bin-collection-day"


def read_page(response):
    """The page, and the values its form needs for the next step."""
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    form = soup.select_one("form.waste-collection-api-form")
    if not form:
        raise ValueError("Wokingham's bin collection form is not on the page")
    fields = {i["name"]: i.get("value", "") for i in form.select("input[name]")}
    return soup, fields


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        user_postcode = kwargs.get("postcode")
        check_paon(user_paon)
        check_postcode(user_postcode)

        session = requests.Session()
        session.headers["User-Agent"] = (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
        )

        _, fields = read_page(session.get(PAGE_URL, timeout=30))
        fields.update({"postcode_search": user_postcode, "op": "Find Address"})
        soup, fields = read_page(session.post(PAGE_URL, data=fields, timeout=30))

        addresses = [
            (option["value"], option.get_text(strip=True))
            for option in soup.select("select[name=address_options] option[value]")
            if option["value"]
        ]
        address_id, _ = select_unique_address(addresses, user_paon, lambda a: a[1])
        fields.update({"address_options": address_id, "op": "Show collection dates"})
        soup, _ = read_page(session.post(PAGE_URL, data=fields, timeout=30))

        data = {"bins": []}
        for card in soup.select("div.card--waste"):
            date_span = card.select_one("span.card__date")
            # "Tuesday 12/01/2027", or "Today 12/01/2027" on the day itself
            date_text = date_span.get_text(strip=True) if date_span else ""
            if has_numbers(date_text):
                data["bins"].append(
                    {
                        "type": card.find("h3").get_text(strip=True),
                        "collectionDate": datetime.strptime(
                            date_text.split()[-1], "%d/%m/%Y"
                        ).strftime(date_format),
                    }
                )
        if not data["bins"]:
            raise ValueError("Wokingham listed no bin collections for this address")
        return data
