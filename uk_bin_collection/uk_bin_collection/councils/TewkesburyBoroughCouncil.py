import json
import requests
from datetime import datetime
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


# Tewkesbury's actual bin/caddy colours (confirmed via council waste pages):
#   refuse -> green wheelie bin, recycling -> blue wheelie bin,
#   garden -> brown wheelie bin (subscription), food -> green caddy.
# Used directly for the current (key-based) API format.
TYPE_MAP = {
    "refuse": "Green Bin",
    "recycling": "Blue Bin",
    "garden": "Brown Bin",
    "food": "Green Caddy",
}

# The legacy API returns free-text collectionType strings, so those are
# matched by keyword rather than looked up directly.
LEGACY_KEYWORDS = {
    "refuse": "Green Bin",
    "general": "Green Bin",
    "recycling": "Blue Bin",
    "garden": "Brown Bin",
    "food": "Green Caddy",
}


def _colourise(bin_type: str) -> str:
    lowered = bin_type.lower()
    for keyword, colour_name in LEGACY_KEYWORDS.items():
        if keyword in lowered:
            return colour_name
    raise ValueError(f"Tewkesbury returned an unrecognised bin type: {bin_type}")


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        url = f"https://api-2.tewkesbury.gov.uk/incab/rounds/{user_uprn}/next-collection"
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        json_data = response.json()

        data = {"bins": []}

        # Legacy format: {"status":"OK","body":[{"collectionType":"...","NextCollection":"YYYY-MM-DD"}]}
        if isinstance(json_data, dict) and json_data.get("status") == "OK" and "body" in json_data:
            for entry in json_data["body"]:
                bin_type = entry.get("collectionType")
                date_str = entry.get("NextCollection")
                if bin_type and date_str:
                    bin_colour = _colourise(bin_type)
                    try:
                        collection_date = datetime.strptime(date_str, "%Y-%m-%d")
                    except ValueError:
                        continue
                    data["bins"].append({
                        "type": bin_colour,
                        "collectionDate": collection_date.strftime(date_format)
                    })
        # Current format: {"food":{"nextCollectionDate":"...Z"},"garden":{...},"recycling":{...},"refuse":{...}}
        elif isinstance(json_data, dict):
            for key, display_name in TYPE_MAP.items():
                entry = json_data.get(key)
                if not isinstance(entry, dict):
                    continue
                date_str = entry.get("nextCollectionDate")
                if not date_str:
                    continue
                try:
                    # "2026-04-23T01:00:00.000Z"
                    collection_date = datetime.strptime(date_str[:10], "%Y-%m-%d")
                    data["bins"].append({
                        "type": display_name,
                        "collectionDate": collection_date.strftime(date_format)
                    })
                except ValueError:
                    continue

        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )

        print(json.dumps(data, indent=2))
        return data
