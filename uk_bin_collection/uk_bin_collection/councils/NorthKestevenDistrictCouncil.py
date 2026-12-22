import logging
import re
import requests
from bs4 import BeautifulSoup
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

_LOGGER = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36"
)
COUNCIL_URL = "https://www.n-kesteven.org.uk/bins"
DATE_INPUT_FORMAT = "%A, %d %B %Y"
ANY_DATE_PATTERN = re.compile(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}")


def parse_details(page: str) -> list:
    """Return the nearest two collections for every bin in the full details page.

    The details page lists each subscribed bin in a ``div.bins-next`` block, with
    its upcoming dates in the matching ``div.future-bin-dates`` block. The
    display page's "Next collection" list only includes bins due in the current
    collection round, so it cannot be used to discover all of a property's bins.
    """
    soup = BeautifulSoup(page, features="html.parser")
    bin_dates_div = soup.find("div", {"class": "bin-dates"})
    if not bin_dates_div:
        return []

    bins = []
    for block in bin_dates_div.find_all("div", {"class": "bins-next"}):
        heading = block.find("h3")
        if not heading:
            continue

        # The council adds a description in brackets, e.g. "Black (Domestic)".
        # Keep the plain bin name so existing sensors keep their entity IDs.
        bin_type = heading.get_text(strip=True).split(" (", 1)[0].strip()
        if not bin_type:
            continue

        collection_dates = []

        colour = next(
            (
                css_class[4:-5]
                for css_class in block.get("class", [])
                if css_class.startswith("bin-") and css_class.endswith("-next")
            ),
            None,
        )
        future_div = (
            bin_dates_div.find("div", {"id": f"{colour}-view"})
            if colour
            else block.find_next_sibling("div", {"class": "future-bin-dates"})
        )
        if future_div:
            for item in future_div.find_all("li"):
                try:
                    collection_date = datetime.strptime(
                        item.get_text(strip=True), DATE_INPUT_FORMAT
                    )
                except ValueError:
                    continue
                if collection_date not in collection_dates:
                    collection_dates.append(collection_date)

        if not collection_dates:
            # Some bins may not expose a future dates block; fall back to the
            # "Next Collection" line, which uses relative wording such as
            # "Today - Monday, 21 December 2026" or "8 days from now on ...".
            next_collection = block.find("strong")
            if next_collection:
                match = ANY_DATE_PATTERN.search(
                    next_collection.get_text(" ", strip=True)
                )
                if match:
                    try:
                        collection_dates.append(
                            datetime.strptime(match.group(0), "%d %B %Y")
                        )
                    except ValueError:
                        pass

        for collection_date in collection_dates[:2]:
            bins.append(
                {
                    "type": bin_type,
                    "collectionDate": collection_date.strftime(date_format),
                }
            )

    bins.sort(key=lambda item: datetime.strptime(item["collectionDate"], date_format))
    return bins


def parse_summary(page: str) -> list:
    """Return the "Next collection" bins from the display page (legacy fallback)."""
    soup = BeautifulSoup(page, features="html.parser")
    bin_dates_div = soup.find("div", {"class": "bin-dates"})
    if not bin_dates_div:
        return []

    bins = []
    for li in bin_dates_div.find_all("li", {"class": "text-large"}):
        bin_type_span = li.find("span", {"class": "font-weight-bold"})
        if not bin_type_span:
            continue

        bin_type = bin_type_span.get_text(strip=True)

        date_strong = li.find("strong")
        if not date_strong:
            continue

        date_text = date_strong.get_text(strip=True)

        try:
            collection_date = datetime.strptime(date_text, DATE_INPUT_FORMAT)

            full_text = li.get_text(strip=True)
            match = re.search(rf"{re.escape(bin_type)}\s+(.*?)\s+bin on", full_text)
            if match:
                bin_description = match.group(1).strip()
                if bin_description:
                    bin_type = f"{bin_type} {bin_description}"

            bins.append(
                {
                    "type": bin_type,
                    "collectionDate": collection_date.strftime(date_format),
                }
            )
        except ValueError:
            continue

    bins.sort(key=lambda item: datetime.strptime(item["collectionDate"], date_format))
    return bins


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        check_uprn(uprn)

        headers = {"User-Agent": USER_AGENT}

        try:
            details_url = f"{COUNCIL_URL}/details?uprn={uprn}"
            details_headers = {
                **headers,
                "Referer": f"{COUNCIL_URL}/display?uprn={uprn}",
            }
            response = requests.get(details_url, headers=details_headers, timeout=30)
            response.raise_for_status()
            bins = parse_details(response.text)
        except requests.RequestException as exc:
            # The exception text includes the request URL, and so the UPRN.
            _LOGGER.warning(
                "Could not fetch bin details, using the display page: %s",
                type(exc).__name__,
            )
            bins = []

        if bins:
            return {"bins": bins}

        display_url = f"{COUNCIL_URL}/display?uprn={uprn}"
        response = requests.get(display_url, headers=headers, timeout=30)
        response.raise_for_status()
        return {"bins": parse_summary(response.text)}
