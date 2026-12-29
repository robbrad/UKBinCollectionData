from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import (
    PORTAL_API_URL,
    fetch_collections,
)

# Newport's iTouchVision deployment predates the UUID lookup: its client and
# council ids are fixed and the parser only needs a UPRN (or postcode + number).
NEWPORT_CLIENT_ID = 130
NEWPORT_COUNCIL_ID = 260


class CouncilClass(AbstractGetBinDataClass):
    """Newport City Council, via iTouchVision's collection-day API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        return fetch_collections(
            base_url=PORTAL_API_URL,
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
            client_id=NEWPORT_CLIENT_ID,
            council_id=NEWPORT_COUNCIL_ID,
        )
