from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import (
    APP_API_URL,
    fetch_collections,
)

# Hyndburn's collection-day site is an iTouchVision iApp deployment.
HYNDBURN_UUID = "FEBA68993831481FD81B2E605364D00A8DC017A4"


class CouncilClass(AbstractGetBinDataClass):
    """Hyndburn Borough Council, via iTouchVision's collection-day API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        return fetch_collections(
            HYNDBURN_UUID,
            base_url=APP_API_URL,
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
        )
