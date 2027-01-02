import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

# The services behind the council's "Where I Live" site
ADDRESS_API_URL = (
    "https://search.xmap.cloud/e2e10a98-3496-11ef-8b0a-02b3df2ca4e2/llpg/v2"
)
COLLECTION_API_URL = "https://api.hub.xmap.cloud/reigatebanstead/waste/collection/{}"


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def find_uprn(self, postcode, paon):
        """Resolve a UPRN from postcode + house number via the council's address search."""
        response = requests.get(ADDRESS_API_URL, params={"query": postcode}, timeout=30)
        response.raise_for_status()
        # It is a text search, so keep only addresses in the postcode itself
        wanted = postcode.replace(" ", "").upper()
        options = [
            (a["uprn"], a.get("postal_address") or "")
            for a in (response.json().get("data") or {}).get("lpi") or []
            if (a.get("postcode") or "").replace(" ", "").upper() == wanted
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
        # The API does not know UPRNs padded with zeros
        user_uprn = str(user_uprn).strip().lstrip("0")

        response = requests.get(COLLECTION_API_URL.format(user_uprn), timeout=30)
        response.raise_for_status()

        today = datetime.now().date()
        data = {"bins": []}
        for row in response.json().get("data") or []:
            day = row.get("waste_next_collection_day")
            if not day:
                continue
            # No year is given: take the one in which the date falls on that weekday
            for year in (today.year, today.year + 1):
                try:
                    date = datetime.strptime(f"{day} {year}", "%A %d %B %Y").date()
                except ValueError:
                    continue  # 29 February
                if date >= today and date.strftime("%A") == day.split()[0]:
                    data["bins"].append(
                        {
                            "type": row["waste_next_collection_type"],
                            "collectionDate": date.strftime(date_format),
                        }
                    )
                    break

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
