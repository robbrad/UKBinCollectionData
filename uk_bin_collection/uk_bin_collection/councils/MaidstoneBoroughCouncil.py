from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://my.maidstone.gov.uk"
PAGE_URL = f"{BASE_URL}/service/Find-your-bin-day"
ADDRESS_LOOKUP = "5a0032c96c6cf"
COLLECTIONS_LOOKUP = "654b7b6478deb"

# The panels of the council's page, in its order: field prefix and heading
SERVICES = [
    ("DomesticResidual", "General waste"),
    ("DomesticFood", "Food waste"),
    ("DomesticRecycling", "Recycling"),
    ("GardenWaste", "Garden Waste"),
    ("CommunalResidual", "General waste"),
    ("CommunalFood", "Food waste"),
    ("CommunalRecycling", "Recycling"),
]


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        user_postcode = kwargs.get("postcode")
        check_paon(user_paon)
        check_postcode(user_postcode)

        session = AchieveFormsSession(page_url=PAGE_URL)
        response = session.get(
            f"{BASE_URL}/authapi/isauthenticated",
            params={
                "uri": PAGE_URL,
                "hostname": "my.maidstone.gov.uk",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def lookup(lookup_id, **fields):
            response = session.post(
                f"{BASE_URL}/apibroker/runLookup",
                params={
                    "id": lookup_id,
                    "repeat_against": "",
                    "noRetry": "true",
                    "getOnlyTokens": "undefined",
                    "log_id": "",
                    "app_name": "AF-Renderer::Self",
                    "sid": sid,
                },
                json={
                    "formValues": {
                        "Lookup": {k: {"value": v} for k, v in fields.items()}
                    }
                },
                timeout=30,
            )
            response.raise_for_status()
            rows = response.json()["integration"]["transformed"]["rows_data"]
            return list(rows.values()) if isinstance(rows, dict) else []

        address = select_unique_address(
            lookup(ADDRESS_LOOKUP, postcode=user_postcode),
            user_paon,
            label=lambda row: row["display"],
        )
        uprn = address["name"]

        rows = lookup(
            COLLECTIONS_LOOKUP,
            postcode=user_postcode,
            AddressData=uprn,
            AddressUPRN=uprn,
            IsCollectable="Y",
        )
        if not rows or rows[0].get("Collectable") != "Y":
            raise ValueError(f"No collections found for {address['display'].strip()}")
        services = rows[0]

        data = {"bins": []}
        for prefix, heading in SERVICES:
            next_date = services.get(f"{prefix}_NextCollectionDateMM")
            if services.get(f"{prefix}_Active") != "Y" or not next_date:
                continue
            # Like the council's page, only show garden waste to subscribers
            if (
                prefix == "GardenWaste"
                and services.get("GardenWaste_LiveSubscriptions") != "Y"
            ):
                continue
            day = services.get(f"{prefix}_NextCollectionOriginalDateDay") or ""
            data["bins"].append(
                {
                    "type": f"{heading} on {day}s",
                    "collectionDate": datetime.strptime(
                        next_date, "%d/%m/%Y"
                    ).strftime(date_format),
                }
            )

        if not data["bins"]:
            raise ValueError(f"No collections found for {address['display'].strip()}")

        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
