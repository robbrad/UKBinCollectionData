from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

CHECKER_URL = "https://waste.digital.gedling.gov.uk/w/webpage/bin-collections"
ADDRESS_SELECT = "//select[option[contains(., 'found')]]"


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_collections(self, html):
        """Read the "Next collections" table: a service name and a date per row."""
        today = datetime.now().date()
        data = {"bins": []}
        for row in BeautifulSoup(html, "html.parser").select("table tbody tr"):
            text = row.get_text(" ", strip=True)
            match = re.search(r"^(.*?)\s*\w{3}, (\d{2} \w{3} \d{4})", text)
            if not match:
                continue
            date = datetime.strptime(match.group(2), "%d %b %Y").date()
            if date < today:
                continue
            data["bins"].append(
                {"type": match.group(1), "collectionDate": date.strftime(date_format)}
            )
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        check_paon(user_paon)

        driver = create_webdriver(
            kwargs.get("web_driver"), kwargs.get("headless"), None, __name__
        )
        try:
            wait = WebDriverWait(driver, 20)
            driver.get(CHECKER_URL)
            wait.until(
                EC.element_to_be_clickable((By.ID, "address_search_postcode"))
            ).send_keys(user_postcode)
            driver.find_element(By.CSS_SELECTOR, "button.search-button").click()

            # The first option becomes "<n> addresses found" once the search is done
            dropdown = Select(
                wait.until(
                    EC.presence_of_element_located((By.XPATH, ADDRESS_SELECT)),
                    message=f"No addresses found for postcode {user_postcode}",
                )
            )
            addresses = [
                option.text for option in dropdown.options if option.get_attribute("value")
            ]
            address = select_unique_address(addresses, user_paon)
            dropdown.select_by_visible_text(address)

            driver.find_element(
                By.CSS_SELECTOR, "input[type=submit][value='View collection days']"
            ).click()
            wait.until(EC.url_contains("bin-collections-4-weeks"))
            wait.until(
                lambda d: "Information correct as of"
                in d.find_element(By.TAG_NAME, "body").text
            )
            data = self.parse_collections(driver.page_source)
        finally:
            driver.quit()

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for {address}")
        return data
