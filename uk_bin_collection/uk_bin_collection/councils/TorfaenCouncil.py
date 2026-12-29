from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import (
    PORTAL_API_URL,
    fetch_collections,
)

# Torfaen's collection-day site is an iTouchVision iPortal deployment.
TORFAEN_UUID = "EDDECF9K2FVE8F52D66B1E048340100007FJ6D5C"


class CouncilClass(AbstractGetBinDataClass):
    """Torfaen County Borough Council, via iTouchVision's collection-day API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        return fetch_collections(
            TORFAEN_UUID,
            base_url=PORTAL_API_URL,
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
        )
