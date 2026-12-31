from uk_bin_collection.uk_bin_collection.common import check_uprn
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.south_and_vale import get_bins

# The names existing sensors were created with
BIN_NAMES = {
    "Recycling": "Recycling",
    "Non-recyclable refuse waste": "Rubbish",
}


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        check_uprn(uprn)
        return get_bins(uprn, BIN_NAMES)
