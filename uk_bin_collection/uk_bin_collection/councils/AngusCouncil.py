from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://myangus.angus.gov.uk"
PAGE_URL = f"{BASE_URL}/service/Bin_collection_dates_V3"
ADDRESS_LOOKUP = "65a5507c8d3e6"
COLLECTIONS_LOOKUP = "66587d491feab"


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        if not user_postcode:
            raise ValueError("No postcode provided.")
        check_postcode(user_postcode)
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)
        user_uprn = str(user_uprn).strip().lstrip("0")

        session = AchieveFormsSession(page_url=PAGE_URL)
        response = session.get(
            f"{BASE_URL}/authapi/isauthenticated",
            params={
                "uri": PAGE_URL,
                "hostname": "myangus.angus.gov.uk",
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
                    "noRetry": "false",
                    "getOnlyTokens": "undefined",
                    "log_id": "",
                    "app_name": "AF-Renderer::Self",
                    "sid": sid,
                },
                json={
                    "formValues": {
                        "Section 3": {k: {"value": v} for k, v in fields.items()}
                    }
                },
                timeout=30,
            )
            response.raise_for_status()
            rows = response.json()["integration"]["transformed"]["rows_data"]
            return list(rows.values()) if isinstance(rows, dict) else []

        # For a UPRN it doesn't know, the collections lookup answers for the
        # postcode instead, so first make sure the council lists the address
        address = next(
            (
                row
                for row in lookup(ADDRESS_LOOKUP, formatted_search=user_postcode)
                if row["UPRN"].lstrip("0") == user_uprn
            ),
            None,
        )
        if not address:
            raise ValueError(f"UPRN {user_uprn} not found for {user_postcode}")

        collections = lookup(
            COLLECTIONS_LOOKUP,
            serviceUPRN=address["UPRN"],
            servicePostcode=address["postcode"],
            currentDate=datetime.now().strftime("%Y-%m-%d"),
        )

        bin_data = {"bins": []}
        for collection in collections:
            if not collection["binTypeList"] or not collection["binDate"]:
                continue
            bin_data["bins"].append(
                {
                    "type": collection["binTypeList"],
                    "collectionDate": datetime.strptime(
                        collection["binDate"], "%Y-%m-%d"
                    ).strftime(date_format),
                }
            )

        if not bin_data["bins"]:
            raise ValueError("No bin data found.")

        bin_data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return bin_data
