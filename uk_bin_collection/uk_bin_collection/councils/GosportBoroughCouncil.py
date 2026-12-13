import re
from datetime import datetime

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from uk_bin_collection.uk_bin_collection.common import (
    check_postcode,
    create_webdriver,
    date_format,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

FORM_URL = "https://www.gosport.gov.uk/refuserecyclingdays"
FORM_PREFIX = "QUERYWARDSCOLLECTIONSWS_PAGE1"
WAIT_SECONDS = 30

_COLLECTION_LINE = re.compile(
    r"The (?P<service>.+?) Waste Collection Service is scheduled to be collected "
    r"on (?P<date>\d{2}/\d{2}/\d{4})"
)


def select_address(options: list[tuple[str, str]], house_number: str) -> str:
    """Return the value of the one dropdown option whose address starts with house_number.

    options are (value, label) pairs; labels look like
    " 1 BERYTON ROAD, GOSPORT, HAMPSHIRE, PO12 4RU, 37019526". The match is
    start-anchored and whole-word ("1" never matches "10"); zero or several
    matches raise, listing the candidates.
    """
    wanted = re.compile(rf"^{re.escape(house_number.strip())}(?![\w])", re.IGNORECASE)
    matches = [(v, label) for v, label in options if v and wanted.match(label.strip())]
    if len(matches) != 1:
        candidates = "; ".join(label.strip() for _, label in options if _)
        raise ValueError(
            f"Expected exactly one address starting with '{house_number}', found "
            f"{len(matches)}. Candidates: {candidates}"
        )
    return matches[0][0]


def parse_collections(text: str) -> dict:
    """Turn the results page text into the standard {"bins": [...]} shape."""
    bins = []
    for match in _COLLECTION_LINE.finditer(text):
        collection_date = datetime.strptime(match.group("date"), "%d/%m/%Y")
        bins.append(
            {
                "type": match.group("service").upper(),
                "collectionDate": collection_date.strftime(date_format),
            }
        )
    if not bins:
        raise ValueError("No collection dates found on Gosport's results page.")
    return {"bins": bins}


class CouncilClass(AbstractGetBinDataClass):
    """
    Gosport Borough Council.

    The Supatrak API this scraper used (api.supatrak.com) is gone - the domain
    is parked. The council's own form (a GOSS iCM page) fills the address
    dropdown with JavaScript, so it is driven in a browser: enter the postcode,
    pick the address starting with the house number (selecting it submits the
    form), then read the results page.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = kwargs.get("postcode")
        house_number = (kwargs.get("paon") or kwargs.get("number") or "").strip()
        if not postcode:
            raise ValueError("Postcode is required for Gosport Borough Council")
        check_postcode(postcode)
        if not house_number:
            raise ValueError(
                "House number is required for Gosport Borough Council (-n / --number)"
            )

        driver = create_webdriver(
            kwargs.get("web_driver"), kwargs.get("headless"), None, __name__
        )
        try:
            driver.get(FORM_URL)
            wait = WebDriverWait(driver, WAIT_SECONDS)
            for reject in driver.find_elements(By.CSS_SELECTOR, ".btn--cookie-reject"):
                if reject.is_displayed():
                    reject.click()
            wait.until(
                EC.element_to_be_clickable((By.ID, f"{FORM_PREFIX}_POSTCODE"))
            ).send_keys(postcode)
            driver.find_element(By.ID, f"{FORM_PREFIX}_GETADDRESSES_NEXT").click()

            wait.until(
                lambda d: len(
                    d.find_elements(By.CSS_SELECTOR, f"#{FORM_PREFIX}_PROPERTY option")
                )
                > 1
            )
            options = driver.execute_script(
                "return [...document.querySelectorAll("
                f"'#{FORM_PREFIX}_PROPERTY option')].map(o => [o.value, o.textContent]);"
            )
            value = select_address([tuple(o) for o in options], house_number)

            # The dropdown is replaced by a "chosen" widget, so set it directly;
            # the change event submits the form.
            driver.execute_script(
                f"const s = document.getElementById('{FORM_PREFIX}_PROPERTY');"
                "s.value = arguments[0];"
                "s.dispatchEvent(new Event('change', {bubbles: true}));",
                value,
            )
            wait.until(
                lambda d: "Upcoming collections"
                in d.find_element(By.TAG_NAME, "main").text
            )
            return parse_collections(driver.find_element(By.TAG_NAME, "main").text)
        finally:
            driver.quit()
