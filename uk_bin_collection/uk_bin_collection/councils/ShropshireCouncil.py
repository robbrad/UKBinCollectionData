import json
import re
import time
from datetime import datetime

from selenium.common.exceptions import WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from uk_bin_collection.uk_bin_collection.common import (
    check_postcode,
    create_webdriver,
    date_format,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://bins.shropshire.gov.uk"
SEARCH_URL = f"{BASE_URL}/recycling-rubbish/property-search"
PROPERTY_URL_PATTERN = re.compile(r"/property-search/(\d+)/your-collection-days")
LEGACY_URL_PATTERN = re.compile(r"/property/\d+")
PAGE_TIMEOUT_SECONDS = 30

# The site is a Next.js app that talks to its own /api/* endpoints and refuses
# requests that did not come from its own page. So we let the page make the calls
# and record the responses: this runs before any page script on every navigation.
RECORD_API_RESPONSES_SCRIPT = """
window.__binApi = [];
const originalFetch = window.fetch;
window.fetch = async function (url, init) {
  const response = await originalFetch.apply(this, arguments);
  try {
    if (String(url).startsWith('/api/')) {
      const body = await response.clone().text();
      window.__binApi.push({url: String(url), status: response.status, body: body});
    }
  } catch (e) {}
  return response;
};
"""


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


def _wait_for_api_response(driver, endpoint: str, after: int = 0) -> dict:
    """Wait for the page to call /api/<endpoint> and return its parsed JSON body."""
    deadline = time.monotonic() + PAGE_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        recorded = driver.execute_script("return window.__binApi || [];")
        for entry in recorded[after:]:
            if entry["url"] == f"/api/{endpoint}":
                if entry["status"] != 200:
                    raise ValueError(
                        f"The council's {endpoint} call returned HTTP {entry['status']}."
                    )
                return json.loads(entry["body"])
        time.sleep(0.5)
    raise ValueError(f"Timed out waiting for the council's {endpoint} response.")


def _search_properties(driver, postcode: str) -> list[dict]:
    """Type the postcode into the council's own search box and return its results."""
    driver.get(SEARCH_URL)
    deadline = time.monotonic() + PAGE_TIMEOUT_SECONDS
    box = None
    while box is None and time.monotonic() < deadline:
        found = driver.find_elements(By.ID, "propertySearchAddress")
        if found:
            box = found[0]
        else:
            time.sleep(0.5)
    if box is None:
        raise ValueError("The council's property search box did not load.")
    box.send_keys(postcode)
    box.send_keys(Keys.ENTER)
    return _wait_for_api_response(driver, "getPropertySearch").get("data", [])


class CouncilClass(AbstractGetBinDataClass):
    """
    Shropshire's bin site is a client-rendered Next.js app. The property id it uses
    is not the UPRN, and its API only answers requests made by its own page, so a
    real browser drives it. Input is postcode plus house number (or UPRN), or the
    your-collection-days URL copied from the council site.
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

        driver = create_webdriver(
            kwargs.get("web_driver"),
            kwargs.get("headless") is not False,
            None,
            __name__,
        )
        try:
            driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": RECORD_API_RESPONSES_SCRIPT},
            )
            if postcode:
                properties = _search_properties(driver, postcode)
                chosen = choose_property(properties, uprn, house_number, postcode)
                listed = driver.find_elements(
                    By.CSS_SELECTOR, ".property-address-box p"
                )
                names = [entry["name"] for entry in properties]
                if len(listed) != len(names):
                    raise ValueError(
                        "The council's address list did not match its data."
                    )
                listed[properties.index(chosen)].click()
            else:
                driver.get(url)
            payload = _wait_for_api_response(driver, "getCollectionDays")
        except WebDriverException as error:
            raise ValueError(
                f"Could not use the council's website: {error.msg}"
            ) from error
        finally:
            driver.quit()

        return parse_collection_days(payload)
