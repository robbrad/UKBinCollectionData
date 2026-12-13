import logging
from datetime import datetime
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://cag.walsall.gov.uk"
REQUEST_TIMEOUT_SECONDS = 30
_LOGGER = logging.getLogger(__name__)


def parse_bin_links(html: str) -> list[tuple[str, str]]:
    """Return (bin colour, details path) for each bin listed on the GetBins page."""
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for anchor in soup.select("td a[href*='roundname']"):
        href = anchor["href"]
        bin_type = parse_qs(urlparse(href).query).get("bintype", [""])[0]
        if not bin_type:
            continue
        links.append((bin_type.split()[0].capitalize(), href))
    return links


def parse_collection_dates(html: str) -> list[str]:
    """Return the dd/mm/YYYY collection dates from a bin's Details page."""
    soup = BeautifulSoup(html, "html.parser")
    dates = []
    for row in soup.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) >= 2:
            dates.append(
                datetime.strptime(cells[1].text.strip(), "%d/%m/%Y").strftime(
                    date_format
                )
            )
    return dates


class CouncilClass(AbstractGetBinDataClass):
    """
    Walsall's site sits behind an Azure WAF that rejects the python-requests TLS
    fingerprint with a 403 challenge page, so a Chrome-impersonating session is used.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        session = cffi_requests.Session(impersonate="chrome")
        response = session.get(
            f"{BASE_URL}/BinCollections/GetBins?uprn={user_uprn}",
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        links = parse_bin_links(response.text)
        if not links:
            raise ValueError(f"No bins listed by Walsall for UPRN {user_uprn}")

        bindata = {"bins": []}
        for bin_colour, path in links:
            details = session.get(BASE_URL + path, timeout=REQUEST_TIMEOUT_SECONDS)
            if details.status_code != 200:
                # Walsall answers 500 for a bin whose round has no dates (e.g. the
                # garden-waste round out of season); keep the bins that do have dates.
                _LOGGER.warning(
                    "Walsall %s bin details returned HTTP %s",
                    bin_colour,
                    details.status_code,
                )
                continue
            for collection_date in parse_collection_dates(details.text):
                bindata["bins"].append(
                    {
                        "type": f"{bin_colour} bin",
                        "collectionDate": collection_date,
                    }
                )

        if not bindata["bins"]:
            raise ValueError(f"No collection dates found for UPRN {user_uprn}")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x.get("collectionDate"), date_format)
        )
        return bindata
