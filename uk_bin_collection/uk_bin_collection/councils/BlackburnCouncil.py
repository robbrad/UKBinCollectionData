import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

SCHEDULE_URL = "https://blackburn.gov.uk/waste-collection-schedule"


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def find_uprn(self, postcode, paon):
        """Resolve a UPRN from postcode + house number via the council's address list."""
        response = requests.get(
            f"{SCHEDULE_URL}/find", params={"postcode": postcode}, timeout=30
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        options = [
            (option["value"], option.get_text(strip=True))
            for option in soup.select("select[name=uprn] option")
            if option.get("value")
        ]
        if not options:
            raise ValueError(f"No addresses found for postcode {postcode}")
        return select_unique_address(options, paon, label=lambda option: option[1])[0]

    def parse_data(self, page: str, **kwargs) -> dict:
        # UPRN if given, otherwise resolve it from postcode + house number
        user_uprn = kwargs.get("uprn")
        if not user_uprn:
            user_postcode = kwargs.get("postcode")
            user_paon = kwargs.get("paon") or kwargs.get("house_number")
            check_postcode(user_postcode)
            check_paon(user_paon)
            user_uprn = self.find_uprn(user_postcode, user_paon)
        check_uprn(user_uprn)

        response = requests.get(f"{SCHEDULE_URL}/view/{user_uprn}", timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        today = datetime.now().date()
        data = {"bins": []}
        for day in soup.select("li.waste-collection__day"):
            date = datetime.fromisoformat(day.find("time")["datetime"]).date()
            if date < today:
                continue
            bin_type = day.select_one(".waste-collection__day--type")
            data["bins"].append(
                {
                    "type": bin_type.get_text(" ", strip=True),
                    "collectionDate": date.strftime(date_format),
                }
            )

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
