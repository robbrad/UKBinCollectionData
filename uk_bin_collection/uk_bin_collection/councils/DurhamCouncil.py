import xml.etree.ElementTree as ET
from datetime import datetime

import requests

from uk_bin_collection.uk_bin_collection.common import (
    date_format,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://www.durham.gov.uk/apiserver/ajaxlibrary/"

# The council's own page tells the bins apart by the start of the job name
BIN_TYPES = {
    "Empty Bin Ref": "rubbish",
    "Empty Bin Rec": "recycling",
    "Empty Bin Org": "gardenwaste",
    "Empty Bin Foo": "foodwaste",
}


def _call(method: str, params: dict) -> ET.Element:
    """Call the JSON-RPC service behind the bin collections page. Its results are XML."""
    response = requests.post(
        API_URL,
        json={
            "jsonrpc": "2.0",
            "method": f"durham.Localities.{method}",
            "params": params,
            "id": "1",
            "name": "V2 AJAX End Point Library Worker",
        },
        timeout=30,
    )
    response.raise_for_status()
    body = response.json()
    if not body.get("result"):
        raise ValueError(
            f"Durham's {method} service gave no result: {body.get('error')}"
        )
    return ET.fromstring(body["result"].encode("utf-8"))


def _find_uprn(postcode: str, house: str | None) -> str:
    addresses = [
        (row.findtext("uprn"), row.findtext("formatted_address") or "")
        for row in _call("PostcodeLookup", {"postcode": postcode}).iter("searchResults")
    ]
    if not addresses:
        raise ValueError(f"No addresses found for postcode: {postcode}")
    return select_unique_address(addresses, house or "", label=lambda address: address[1])[0]


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")
        house = kwargs.get("paon") or kwargs.get("house_number")

        if not uprn:
            if not postcode:
                raise ValueError("Provide a UPRN, or a postcode and house number.")
            uprn = _find_uprn(postcode, house)

        # The calendar goes back years and can list the same job twice
        today = datetime.now().date()
        collections = set()
        for job in _call("GetBartecCalendar", {"uprn": str(uprn)}).iterfind(".//{*}Job"):
            bin_type = BIN_TYPES.get((job.findtext("{*}Name") or "")[:13])
            start = job.findtext("{*}ScheduledStart")
            if not bin_type or not start:
                continue
            collection_date = datetime.fromisoformat(start).date()
            if collection_date >= today:
                collections.add((collection_date, bin_type))

        if not collections:
            raise ValueError(f"No upcoming collections found for UPRN {uprn}")

        return {
            "bins": [
                {"type": bin_type, "collectionDate": day.strftime(date_format)}
                for day, bin_type in sorted(collections)
            ]
        }
