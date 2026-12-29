from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import (
    PORTAL_API_URL,
    fetch_collections,
)

# Epsom and Ewell's collection-day site is an iTouchVision iPortal deployment.
EPSOM_AND_EWELL_UUID = "8E7DCC4BD90D8405D154BE053147018A8C0B5F09"


class CouncilClass(AbstractGetBinDataClass):
    """Epsom and Ewell Borough Council, via iTouchVision's collection-day API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        return fetch_collections(
            EPSOM_AND_EWELL_UUID,
            base_url=PORTAL_API_URL,
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
        )
