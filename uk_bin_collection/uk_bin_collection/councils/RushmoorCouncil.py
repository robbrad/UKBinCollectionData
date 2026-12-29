from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

REQUEST_TIMEOUT = 30
# Each bin's name, and the fields that hold its date and a note such as "Christmas and New
# Year"
BINS = [
    (
        "Green general waste bin",
        "RefuseCollectionBinDate",
        "RefuseBinExceptionMessage",
    ),
    ("Blue recycling bin", "RecyclingCollectionDate", "RecyclingExceptionMessage"),
    (
        "Brown garden waste bin",
        "GardenWasteCollectionDate",
        "GardenWasteExceptionMessage",
    ),
    ("Black food waste bin", "FoodWasteCollectionDate", "FoodWasteExceptionMessage"),
]


def read_collections(listed: dict) -> list[tuple[str, datetime]]:
    """The bins that have a date in the council's next or previous collection."""
    collections = []
    for name, date_field, note_field in BINS:
        if listed.get(date_field) is None:
            continue
        note = listed.get(note_field)
        bin_date = datetime.strptime(listed[date_field], "%Y-%m-%dT%H:%M:%S")
        collections.append((f"{name} ({note})" if note else name, bin_date))
    return collections


# import the wonderful Beautiful Soup and the URL grabber
class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:

        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        headers = {
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        }

        params = {
            "selectedAddress": user_uprn,
        }

        response = requests.get(
            "https://www.rushmoor.gov.uk/Umbraco/Api/BinLookUpWorkAround/Get?",
            params=params,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )

        # The API now returns raw JSON instead of HTML-wrapped JSON.
        # Try parsing as raw JSON first, fall back to HTML extraction.
        try:
            json_result = response.json()
        except (json.JSONDecodeError, ValueError):
            # Fall back to HTML-wrapped JSON (legacy format)
            soup = BeautifulSoup(response.text, features="lxml")
            soup.prettify()
            result = soup.find("p").contents[0]
            json_result = json.loads(result)

        data = {"bins": []}
        collections = read_collections(json_result["NextCollection"])

        # A collection moved to a later day by a holiday is listed as the previous one from
        # its usual day on, before it has happened. The same one can be listed as both.
        today = datetime.now().date()
        for collection in read_collections(json_result.get("PreviousCollection") or {}):
            if collection[1].date() >= today and collection not in collections:
                collections.append(collection)

        # If there's no collections, raise an error
        if len(collections) < 1:
            raise ValueError("No collections found")

        # Order the collection by date, then return them
        ordered_data = sorted(collections, key=lambda x: x[1])
        for bin in ordered_data:
            dict_data = {
                "type": bin[0],
                "collectionDate": bin[1].strftime(date_format),
            }
            data["bins"].append(dict_data)

        return data
