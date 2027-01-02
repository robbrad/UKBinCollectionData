from datetime import datetime
from urllib.parse import quote

import requests

from uk_bin_collection.uk_bin_collection.common import (
    check_paon,
    check_postcode,
    date_format,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://www.ashfield.gov.uk/api/address"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    )
}


class CouncilClass(AbstractGetBinDataClass):
    """
    Uses the two JSON calls behind the council's bin collection calendar page:
    the addresses of a postcode, then the collections of one UPRN.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_paon(user_paon)
        check_postcode(user_postcode)

        session = requests.Session()
        session.headers.update(HEADERS)

        response = session.get(
            f"{API_URL}/search/{quote(user_postcode.strip())}", timeout=30
        )
        response.raise_for_status()
        addresses = [
            (result["DPA"]["UPRN"], result["DPA"]["ADDRESS"])
            for result in response.json().get("results") or []
            if "DPA" in result
        ]
        if not addresses:
            raise ValueError(f"No addresses found for postcode {user_postcode}")
        uprn, _ = select_unique_address(addresses, user_paon, lambda a: a[1])

        response = session.get(f"{API_URL}/collections/{uprn}", timeout=30)
        response.raise_for_status()

        collections = []
        for item in response.json().get("collections") or []:
            if not item.get("date"):
                continue
            # "07/01/2027 00:00:00"
            collection_date = datetime.strptime(item["date"].split()[0], "%d/%m/%Y")
            bin_type = item["service"].replace(" Collection Service", "")
            collections.append((collection_date, bin_type))
        if not collections:
            raise ValueError("No collection dates found for this address")

        collections.sort(key=lambda c: c[0])
        return {
            "bins": [
                {
                    "type": bin_type,
                    "collectionDate": collection_date.strftime(date_format),
                }
                for collection_date, bin_type in collections
            ]
        }
