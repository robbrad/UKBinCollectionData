from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import (
    ITouchVisionClient,
    bins_from_collections,
)

BLAENAU_GWENT_UUID = "238D5F9796C12643D190E3505931401A8C003F0D"


class CouncilClass(AbstractGetBinDataClass):
    """Blaenau Gwent County Borough Council, via iTouchVision's collection-day API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        client = ITouchVisionClient(BLAENAU_GWENT_UUID)
        uprn = client.resolve_uprn(
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
        )
        # Only the next date of each bin, as before, not the one that follows it
        collections = [
            {"binType": item.get("binType"), "collectionDay": item.get("collectionDay")}
            for item in client.collection_day(uprn)
        ]
        return {"bins": bins_from_collections(collections)}
