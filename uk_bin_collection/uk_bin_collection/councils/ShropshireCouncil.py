import re
from datetime import datetime

import requests

from uk_bin_collection.uk_bin_collection.common import (
    check_postcode,
    date_format,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://bins.shropshire.gov.uk"
API_URL = f"{BASE_URL}/api"
PROPERTY_URL_PATTERN = re.compile(r"/property-search/(\d+)/your-collection-days")
LEGACY_URL_PATTERN = re.compile(r"/property/\d+")
# The site's own front end sends this council id with every call.
COUNCIL_ID = "32"
REQUEST_TIMEOUT_SECONDS = 30


def property_id_from_url(url: str) -> str | None:
    """Return the council's property id from a your-collection-days URL, or None."""
    match = PROPERTY_URL_PATTERN.search(url or "")
    return match.group(1) if match else None


def choose_property(
    properties: list[dict],
    uprn: str | None,
    house_number: str | None,
    postcode: str = "",
) -> dict:
    """
    Pick the one property the user means from the council's search results.

    A UPRN is matched exactly. Otherwise the house number or name must match the
    start of the address as a whole word, and exactly one property may match.

    :raises ValueError: if the search found nothing, or nothing or several match
    """
    if not properties:
        # Some real postcodes return nothing from the council's search. Say so, rather
        # than an empty "addresses found" list that reads like a wrong house name.
        raise ValueError(
            f"Shropshire's property search found no properties for postcode "
            f"{postcode}. Check it on https://bins.shropshire.gov.uk/ ; if the council's "
            "own search finds nothing either, its records do not cover that postcode."
        )
    if uprn:
        for candidate in properties:
            if str(candidate.get("uprn")) == str(uprn).strip():
                return candidate
        raise ValueError(
            f"No property with UPRN {uprn} was found for that postcode. "
            "Check the postcode, or remove the UPRN and give a house number."
        )
    indexed = [
        (position, candidate["name"]) for position, candidate in enumerate(properties)
    ]
    position, _ = select_unique_address(
        indexed, house_number, label=lambda pair: pair[1]
    )
    return properties[position]


def parse_collection_days(payload: dict) -> dict:
    """
    Turn a getCollectionDays response into {"bins": [{"type", "collectionDate"}]}.

    Only upcoming collections are kept (the council also lists completed ones).

    :raises ValueError: if the response has no services or no upcoming dates
    """
    services = payload.get("activeServices")
    if not services:
        raise ValueError(
            "The council returned no bin services for this property: "
            f"{payload.get('message', 'no message')}"
        )

    bins = []
    for service in services:
        for schedule in service.get("serviceSchedules", []):
            if schedule.get("completedDate"):
                continue
            scheduled = schedule.get("currentScheduledDate") or schedule.get(
                "originalScheduledDate"
            )
            if not scheduled:
                continue
            collection_date = datetime.strptime(scheduled[:10], "%Y-%m-%d")
            bins.append(
                {
                    "type": service["serviceName"],
                    "collectionDate": collection_date.strftime(date_format),
                }
            )

    if not bins:
        raise ValueError(
            "The council listed no upcoming collections for this property."
        )
    return {"bins": bins}


def _call_api(endpoint: str, body: dict) -> dict:
    """POST to the site's own JSON API and return the parsed body, or raise ValueError."""
    try:
        response = requests.post(
            f"{API_URL}/{endpoint}",
            json=body,
            headers={"Accept": "application/json"},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise ValueError(f"The council's {endpoint} call failed: {error}") from error
    return response.json()


class CouncilClass(AbstractGetBinDataClass):
    """
    Shropshire's bin site is a client-rendered Next.js app over a small JSON API. The
    property id it uses is not the UPRN, so a postcode search finds it first. Input is
    postcode plus house number (or UPRN), or the your-collection-days URL copied from
    the council site. No browser is needed: the API answers plain HTTP requests.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        url = kwargs.get("url") or ""
        postcode = kwargs.get("postcode")
        house_number = kwargs.get("paon")
        uprn = kwargs.get("uprn")

        if postcode:
            check_postcode(postcode)
            if not uprn and not house_number:
                raise ValueError(
                    "Give a house number or a UPRN along with the postcode."
                )
        elif not property_id_from_url(url):
            if LEGACY_URL_PATTERN.search(url):
                raise ValueError(
                    "Shropshire's old bins.shropshire.gov.uk/property/<UPRN> links no "
                    "longer work. Reconfigure with your postcode and house number (and "
                    "UPRN if you like), or with the new "
                    "https://bins.shropshire.gov.uk/recycling-rubbish/property-search/<id>/"
                    "your-collection-days link from the council site."
                )
            raise ValueError(
                "Give a postcode and house number, or the your-collection-days link "
                "from the council site."
            )

        if postcode:
            properties = _call_api(
                "getPropertySearch", {"councilId": COUNCIL_ID, "searchQuery": postcode}
            ).get("data", [])
            property_id = choose_property(properties, uprn, house_number, postcode)[
                "id"
            ]
        else:
            property_id = property_id_from_url(url)

        payload = _call_api(
            "getCollectionDays",
            {
                "pointId": property_id,
                "pointType": "PointAddress",
                "councilId": COUNCIL_ID,
            },
        )
        return parse_collection_days(payload)
