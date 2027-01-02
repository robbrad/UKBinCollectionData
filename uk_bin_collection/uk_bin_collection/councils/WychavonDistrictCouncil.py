import re
import time

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://selfservice.wychavon.gov.uk"
ADDRESS_URL = f"{BASE_URL}/sw2AddressLookupWS/jaxrs/PostCode"
SEARCH_URL = f"{BASE_URL}/wdcroundlookup/HandleSearchScreen"


class CouncilClass(AbstractGetBinDataClass):
    """Wychavon: the address lookup and search form behind the round lookup page."""

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        check_uprn(user_uprn)
        check_postcode(user_postcode)
        user_uprn = str(user_uprn).strip()

        session = requests.Session()
        session.headers["User-Agent"] = get_scraper_user_agent()

        response = session.get(
            ADDRESS_URL,
            params={
                "simple": "T",
                "pcode": user_postcode.strip().upper(),
                "authority": "WDC",
                "historical": "",
            },
            timeout=30,
        )
        response.raise_for_status()
        # A postcode without addresses gives one entry holding only a message
        address = next(
            (
                item["Address_Short"]
                for item in response.json()["jArray"]
                if str(item.get("UPRN", "")).strip() == user_uprn
            ),
            None,
        )
        if address is None:
            raise ValueError(f"UPRN {user_uprn} was not found in {user_postcode}")

        time.sleep(1)
        response = session.post(
            SEARCH_URL,
            data={
                "nmalAddrtxt": user_postcode,
                "alAddrsel": user_uprn,
                "btnSubmit": "Next",
                "txtPage": "std",
                "txtSearchPerformedFlag": "false",
                "futuredate": "",
                "errstatus": "",
                "address": address,
            },
            timeout=30,
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, features="html.parser")

        bins = []
        for row in soup.select("table tbody tr"):
            bin_type = row.select_one("td:nth-of-type(2)").contents[0].strip()
            for day in row.select("td:nth-of-type(3) strong"):
                # Services the address does not have say "Not applicable"
                found = re.search(r"\d{2}/\d{2}/\d{4}", day.get_text())
                if found:
                    bins.append({"type": bin_type, "collectionDate": found.group(0)})

        if not bins:
            raise ValueError("No collection dates found for this address")
        return {"bins": bins}
