import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://selfservice-torbay.servicebuilder.co.uk"
# The form behind "Find your bin collection dates" on the council's bin collections page
FORM_URL = f"{BASE_URL}/renderform?t=62&k=09B72FF904A21A4B01A72AB6CCF28DC95105031C"


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        check_uprn(user_uprn)
        check_postcode(user_postcode)

        session = requests.Session()
        session.headers["User-Agent"] = (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
        )

        response = session.get(FORM_URL, timeout=30)
        response.raise_for_status()
        form = BeautifulSoup(response.text, "html.parser").select_one("form#edit-item")
        postcode_input = form.select_one("input.address-lookup-text") if form else None
        if not postcode_input:
            raise ValueError("Torbay's address search is not on the page")
        fields = {i["name"]: i.get("value", "") for i in form.select("input[name]")}

        response = session.post(
            f"{BASE_URL}/core/addresslookup",
            data={"query": user_postcode, "searchNlpg": "False", "classification": ""},
            timeout=30,
        )
        response.raise_for_status()
        address_key = f"U{user_uprn}"
        if address_key not in [address["Key"] for address in response.json()]:
            raise ValueError(
                f"No address with UPRN {user_uprn} in the list for {user_postcode}"
            )

        # The chosen address goes in the hidden field next to the postcode box
        fields[postcode_input["name"]] = user_postcode
        fields[postcode_input["name"].removesuffix("-text")] = address_key
        fields["Trigger"] = "submit"
        response = session.post(f"{BASE_URL}/renderform/Form", data=fields, timeout=30)
        response.raise_for_status()

        data = {"bins": []}
        soup = BeautifulSoup(response.text, "html.parser")
        for row in soup.select("#resiCollectionDetails .row.fs-4"):
            _, date_text, service = [
                col.get_text(strip=True) for col in row.select("div.col")
            ]
            data["bins"].append(
                {
                    "type": service.replace(" Collection Service", ""),
                    "collectionDate": datetime.strptime(
                        date_text, "%A %d %B %Y"
                    ).strftime(date_format),
                }
            )

        if not data["bins"]:
            raise ValueError("Torbay listed no bin collections for this address")
        return data
