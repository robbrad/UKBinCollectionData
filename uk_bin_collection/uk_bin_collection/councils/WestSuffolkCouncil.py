import random
import time

import requests
from dateutil.parser import parse as date_parse

from uk_bin_collection.uk_bin_collection.common import (
    check_uprn,
    date_format,
    get_nearest_occurrence_from_day_month,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://maps.westsuffolk.gov.uk/getdata.aspx"
# West Suffolk's IIS returns 404 to requests without a User-Agent
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
    )
}
# The service sometimes fails when two people look up their address at the same
# moment, and works when asked again
ATTEMPTS = 3


def plain(name: str) -> str:
    """The service writes spaces as underscores: "Black__Bins" is "Black Bins"."""
    return " ".join(name.replace("_", " ").split())


class CouncilClass(AbstractGetBinDataClass):
    """
    "My West Suffolk" is Astun iShare. Its data service returns the "Waste and
    recycling" panel on its own, without the rest of the page.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        for attempt in range(ATTEMPTS):
            if attempt:
                time.sleep(random.uniform(0.5, 1.5))
            response = requests.get(
                API_URL,
                params={
                    "RequestType": "LocalInfo",
                    "ms": "mapsources/MyHouse",
                    "group": "Waste and recycling",
                    "format": "JSON",
                    "uid": user_uprn,
                },
                headers=HEADERS,
                timeout=30,
            )
            response.raise_for_status()
            if "Error in the application" not in response.text[:500]:
                break
        if response.text.startswith("ERROR"):
            raise ValueError(f"No data for UPRN {user_uprn}: {response.text[:200]}")

        data = {"bins": []}
        for entry in response.json():
            for heading, result in entry["Results"].items():
                # Has also been called "Bin collection days current"
                if not plain(heading).startswith("Bin collection days"):
                    continue
                for bin_name, collection_date in result.items():
                    if not collection_date or not collection_date.strip():
                        continue
                    next_collection = get_nearest_occurrence_from_day_month(
                        date_parse(collection_date)
                    )
                    data["bins"].append(
                        {
                            "type": plain(bin_name),
                            "collectionDate": next_collection.strftime(date_format),
                        }
                    )
        if not data["bins"]:
            raise ValueError(f"No collection dates found for UPRN {user_uprn}")
        return data
