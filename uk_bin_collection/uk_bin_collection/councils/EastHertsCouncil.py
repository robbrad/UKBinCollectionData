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
        uprn = kwargs.get("uprn")
        check_uprn(uprn)
        bindata = {"bins": []}

        api_url = (
            "https://apps.cloud9technologies.com/eastherts/citizenmobile/"
            f"openapi/wastecollections/{uprn}"
        )

        response = requests.get(api_url, timeout=30)
        response.raise_for_status()

        json_data = response.json()
        collection_data = (
            json_data.get("WasteCollectionDates")
            if isinstance(json_data, dict)
            else None
        )
        if not isinstance(collection_data, dict):
            raise ValueError("Invalid data returned from East Herts Council API")

        for key, container in collection_data.items():
            if not key.startswith("Container") or not isinstance(container, dict):
                continue

            collection_date_str = container.get("CollectionDate")
            if not collection_date_str:
                continue

            bin_type = (container.get("ContainerDescription") or "").strip()
            bin_type = bin_type or "Unknown Bin"
            collection_date = datetime.fromisoformat(collection_date_str)

            bindata["bins"].append(
                {
                    "type": bin_type,
                    "collectionDate": collection_date.strftime(date_format),
                }
            )

        if not bindata["bins"]:
            raise ValueError(
                f"East Herts Council API returned no collections for UPRN {uprn}."
            )

        bindata["bins"].sort(
            key=lambda bin_: datetime.strptime(bin_["collectionDate"], date_format)
        )
        return bindata
