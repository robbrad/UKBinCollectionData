import json

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

PAGE_URL = "https://www.westlothian.gov.uk/article/31528/Bin-Collection-Calendar-Dates"
POSTCODE_URL = "https://www.westlothian.gov.uk/apiserver/postcode"


def address_label(address: dict) -> str:
    lines = [address.get(f"line{n}") for n in range(1, 6)]
    return ", ".join(line for line in lines if line)


class CouncilClass(AbstractGetBinDataClass):
    """
    West Lothian's bin calendar is a GOSS iCM form: a postcode search gives the
    addresses, and sending the form with one of them leads to the page with the dates.
    """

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

        response = session.get(PAGE_URL, timeout=30)
        response.raise_for_status()
        form = BeautifulSoup(response.text, "html.parser").find(
            "form", id="WLBINCOLLECTION_FORM"
        )
        if not form:
            raise ValueError("West Lothian's bin calendar form is not on the page")
        fields = {i["name"]: i.get("value", "") for i in form.select("input[name]")}

        response = session.get(
            POSTCODE_URL,
            params={
                "jsonrpc": json.dumps(
                    {
                        "id": 1,
                        "method": "postcodeSearch",
                        "params": {"provider": "EndPoint", "postcode": user_postcode},
                    }
                ),
                # Without a callback the service answers 404
                "callback": "addresses",
            },
            timeout=30,
        )
        response.raise_for_status()
        body = response.text.strip().removeprefix("addresses(").rstrip(";)")
        addresses = json.loads(body).get("result") or []
        address = select_unique_address(addresses, user_paon, address_label)

        fields.update(
            {
                "WLBINCOLLECTION_VARIABLES": "e30=",  # {} in base64
                "WLBINCOLLECTION_PAGE1_ADDRESSSTRING": address_label(address).replace(
                    ", ", "\n"
                ),
                "WLBINCOLLECTION_PAGE1_UPRN": address["udprn"],
                "WLBINCOLLECTION_PAGE1_ADDRESSLOOKUPPOSTCODE": user_postcode,
                "WLBINCOLLECTION_PAGE1_ADDRESSLOOKUPADDRESS": str(
                    addresses.index(address)
                ),
                "WLBINCOLLECTION_FORMACTION_NEXT": "WLBINCOLLECTION_PAGE1_NAVBUTTONS",
            }
        )
        response = session.post(form["action"], data=fields, timeout=30)
        response.raise_for_status()

        data = {"bins": []}
        soup = BeautifulSoup(response.text, "html.parser")
        for collection in soup.find_all("div", class_="bin-collect"):
            date_text = collection.find("span", class_="bin-collect__date").get_text(
                strip=True
            )
            data["bins"].append(
                {
                    "type": collection.find("h3").get_text(strip=True),
                    "collectionDate": datetime.strptime(
                        remove_ordinal_indicator_from_date_string(date_text),
                        "%A, %B %d %Y",
                    ).strftime(date_format),
                }
            )
        if not data["bins"]:
            raise ValueError("West Lothian listed no bin collections for this address")

        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
