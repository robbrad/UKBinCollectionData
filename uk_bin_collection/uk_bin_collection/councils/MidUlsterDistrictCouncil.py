import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://midulsterbincalendar.azurewebsites.net/api"


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def find_uprn(self, postcode, paon):
        """Resolve a UPRN from postcode + house number via the council's address API."""
        response = requests.get(
            f"{API_URL}/addresses/{postcode.replace(' ', '').upper()}", timeout=30
        )
        response.raise_for_status()
        addresses = response.json().get("addresses") or []
        if not addresses:
            raise ValueError(f"No addresses found for postcode {postcode}")
        options = [(a["uprn"], a.get("addressText", "")) for a in addresses]
        return select_unique_address(options, paon, label=lambda option: option[1])[0]

    def parse_data(self, page: str, **kwargs) -> dict:
        # UPRN if given, otherwise resolve it from postcode + house number
        user_uprn = kwargs.get("uprn")
        if not user_uprn:
            user_postcode = kwargs.get("postcode")
            user_paon = kwargs.get("paon")
            check_postcode(user_postcode)
            check_paon(user_paon)
            user_uprn = self.find_uprn(user_postcode, user_paon)
        check_uprn(user_uprn)

        response = requests.get(f"{API_URL}/collectiondates/{user_uprn}", timeout=30)
        response.raise_for_status()
        calendar = response.json()

        # lastWeek is in the past; thisWeek can be too, once its collection day has gone
        today = datetime.now().date()
        data = {"bins": []}
        for week in ("thisWeek", "nextWeek"):
            collection = calendar.get(week)
            if not collection:
                continue
            date = datetime.fromisoformat(collection["date"]).date()
            if date < today:
                continue
            for bin_info in collection.get("bins") or []:
                data["bins"].append(
                    {
                        "type": bin_info["name"],
                        "collectionDate": date.strftime(date_format),
                    }
                )

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
