from datetime import datetime

from uk_bin_collection.uk_bin_collection.common import date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.itouchvision import ITouchVisionClient

TEST_VALLEY_UUID = "13353F039C4B1454827EE05536414091A8C058F4"


class CouncilClass(AbstractGetBinDataClass):
    """
    Test Valley Borough Council, via iTouchVision.

    Uses the call behind the page's printable schedule. The kmbd/collectionDay call
    gives only two dates per bin, which leaves gaps in the weekly food waste rounds.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        client = ITouchVisionClient(TEST_VALLEY_UUID)
        uprn = client.resolve_uprn(
            postcode=kwargs.get("postcode"),
            paon=kwargs.get("paon") or kwargs.get("house_number"),
            uprn=kwargs.get("uprn"),
        )
        details = client.client_details()
        schedule = client._call(
            "gdsv5/service/getkmbdcalendar",
            {
                "P_UPRN": uprn,
                "P_CLIENT_ID": details["P_CLIENT_ID"],
                "P_ACCESS_KEY": details["P_ACCESS_KEY"],
                "P_COUNCIL_ID": details["P_COUNCIL_ID"],
                "P_TIME_ZONE": "GMT",
                "LANG_CODE": "EN",
            },
        )

        collections = {
            (datetime.strptime(item["DATE"], "%Y-%m-%d"), item["BIN_TYPE"].strip())
            for item in schedule.get("COLLECTION") or []
            if item.get("DATE") and (item.get("BIN_TYPE") or "").strip()
        }
        if not collections:
            raise ValueError("No collection data found")

        return {
            "bins": [
                {"type": bin_type, "collectionDate": date.strftime(date_format)}
                for date, bin_type in sorted(collections)
            ]
        }
