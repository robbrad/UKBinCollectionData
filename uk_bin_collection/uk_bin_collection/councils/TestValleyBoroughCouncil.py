from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import (
    PORTAL_API_URL,
    fetch_collections,
)

# Test Valley's collection-day site is an iTouchVision iPortal deployment.
TEST_VALLEY_UUID = "13353F039C4B1454827EE05536414091A8C058F4"


class CouncilClass(AbstractGetBinDataClass):
    """Test Valley Borough Council, via iTouchVision's collection-day API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        return fetch_collections(
            TEST_VALLEY_UUID,
            base_url=PORTAL_API_URL,
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
        )
