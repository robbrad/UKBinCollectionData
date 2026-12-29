import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FINDER_URL = "https://waste.bristol.gov.uk/collection-day-finder"
# The lookup answers in about a second, or hangs for up to 45 seconds and sometimes then
# fails (about one in six, for any address). Asking again works, so give up early and
# retry. The start page is not retried, which keeps the longest run, one page and four
# lookups, inside the 60 seconds Home Assistant allows a scraper.
REQUEST_TIMEOUT = 10
RETRIES = Retry(
    total=3,
    status_forcelist=[500, 502, 503, 504],
    allowed_methods=["POST"],  # it only looks an address up, so repeating it is safe
    raise_on_status=False,
)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
}

# The finder that replaced the council's old service in December 2026 describes the same
# bins in new words. The old names are kept, because Home Assistant sensors are named after
# them. Bins whose size the finder shows are "<size>L <name>", as they were before.
NAMES_WITHOUT_A_SIZE = {
    "Black recycling box": "45L Black Recycling Box",
    "Green recycling box": "55L Green Recycling Box",
    "Blue recycling bag": "90L Blue Bag",
    "Red recycling bag": "90L Red Bag",
    "Brown food waste bin": "23L Food Waste Bin",
    "Green garden waste bin": "240L Garden Waste Bin",
}
NAMES_WITH_A_SIZE = {
    "Black wheelie bin": "General Waste",
    "General waste bin": "General Waste",
    "Food waste bin": "Food Waste Bin",
    "Cardboard recycling bin": "Recycling Card",
    "Mixed glass recycling bin": "Recycling Mixed Glass",
    "Paper recycling bin": "Recycling Paper",
    "Cans, foil and plastic recycling bin": "Recycling Plastic/Cans",
}
# Shown for garden waste during its winter break
NO_DATE = "Not available"


def bin_name(finder_name: str) -> str:
    """The name the old service used, or the finder's own if the bin is not a known one."""
    sized = re.fullmatch(r"(.+?) \((\d+) litres\)", finder_name)
    if sized and sized[1] in NAMES_WITH_A_SIZE:
        return f"{sized[2]}L {NAMES_WITH_A_SIZE[sized[1]]}"
    return NAMES_WITHOUT_A_SIZE.get(finder_name, finder_name)


def collection_date(text: str) -> str:
    """Reads "Monday 4 January", which the finder shows without a year."""
    # Parsed in a leap year so that 29 February is accepted
    day = datetime.strptime(f"{text} 2000", "%A %d %B %Y")
    return get_nearest_occurrence_from_day_month(day).strftime(date_format)


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        check_uprn(uprn)

        session = requests.Session()
        session.headers.update(HEADERS)
        session.mount(FINDER_URL, HTTPAdapter(max_retries=RETRIES))

        response = session.get(FINDER_URL, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        token = BeautifulSoup(response.text, "html.parser").find(
            "input", attrs={"name": "_csrf"}
        )
        if token is None:
            raise ValueError("Bristol's collection day finder has changed: no token")

        response = session.post(
            f"{FINDER_URL}/your-collections",
            data={
                "_csrf": token["value"],
                "gazId": f"UPRN{str(uprn).strip().zfill(12)}",
                # Has to be sent, but the finder goes by the UPRN alone
                "postcode": "",
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        # Without collections to show, the finder goes back to its first step or to a
        # "can't find that page" page, both with a 200 status
        if soup.find(id="yourSelectedAddressCopy") is None:
            raise ValueError(
                f"Bristol's collection day finder has no collections for UPRN {uprn}"
            )

        bins = []
        for container in soup.select("#containers > div"):
            name = container.select_one("[id$=ContainerName]")
            next_date = container.select_one("[id$=NextCollectionDate]")
            if name is None or next_date is None or next_date.text.strip() == NO_DATE:
                continue
            bins.append(
                {
                    "type": bin_name(name.get_text(" ", strip=True)),
                    "collectionDate": collection_date(next_date.text.strip()),
                }
            )
        bins.sort(key=lambda b: datetime.strptime(b["collectionDate"], date_format))
        return {"bins": bins}
