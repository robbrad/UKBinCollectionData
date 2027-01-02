from datetime import datetime

import requests

from uk_bin_collection.uk_bin_collection.common import check_uprn, date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        """
        Fetch bin collection data for a property.

        Parameters:
            uprn (str): Unique Property Reference Number (passed via kwargs).

        Returns:
            dict: A "bins" list of records with "type" and "collectionDate" (DD/MM/YYYY).
        """
        user_uprn = str(kwargs.get("uprn") or "").strip()
        check_uprn(user_uprn)

        # The council's own page uses this one. The older /ajax/bins?u= takes twice as
        # long and leaves out some of the upcoming collections
        response = requests.get(
            f"https://www.harrow.gov.uk/ajax/bins/summary/{user_uprn}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 6.1; Win64; x64)"},
            timeout=30,
        )
        response.raise_for_status()

        bindata = {"bins": []}
        for collection in response.json()["results"]["collections"]["all"]:
            collection_date = datetime.strptime(
                collection["eventTime"].split("T")[0], "%Y-%m-%d"
            )
            entry = {
                "type": collection["binType"],
                "collectionDate": collection_date.strftime(date_format),
            }
            # A property with two bins of a kind has each collection twice
            if entry not in bindata["bins"]:
                bindata["bins"].append(entry)

        if not bindata["bins"]:
            raise ValueError(f"No collections found for UPRN {user_uprn}")
        return bindata
