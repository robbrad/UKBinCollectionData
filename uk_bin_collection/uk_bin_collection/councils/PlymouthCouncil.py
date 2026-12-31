import time
from datetime import datetime, timedelta

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import check_uprn, date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "plymouth-self.achieveservice.com"
PROCESS = "AF-Process-084d6742-3572-41ba-ac1a-430750451f9d"
FORM_URL = (
    f"https://{HOST}/AchieveForms/?mode=fill&consentMessage=yes"
    f"&form_uri=sandbox-publish://{PROCESS}/"
    "AF-Stage-67ba684d-0a5b-48f8-9c50-1c01cc43c396/definition.json"
    f"&process=1&process_uri=sandbox-processes://{PROCESS}&process_id={PROCESS}"
)
KEY_LOOKUP_ID = "6936e38f6d376"
COLLECTIONS_LOOKUP_ID = "698b9c49a3c13"
LOOKAHEAD_DAYS = 24
REQUEST_TIMEOUT = 30

# Words in the council's waste types, e.g. "Empty Recycling 240L"
BIN_NAMES = {
    "garden": "Garden Waste Bin",
    "food": "Food Waste Bin",
    "recycl": "Green Recycling Bin",
    "residual": "Brown Domestic Bin",
    "general": "Brown Domestic Bin",
}


def bin_name(waste_type: str) -> str:
    for word, name in BIN_NAMES.items():
        if word in waste_type.lower():
            return name
    raise ValueError(f"Unexpected Plymouth waste type '{waste_type}'")


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        check_uprn(uprn)

        session = AchieveFormsSession(FORM_URL)
        response = session.get(
            f"https://{HOST}/authapi/isauthenticated",
            params={"uri": FORM_URL, "hostname": HOST, "withCredentials": "true"},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def run_lookup(lookup_id: str, values: dict) -> list[dict]:
            response = session.post(
                f"https://{HOST}/apibroker/runLookup",
                params={
                    "id": lookup_id,
                    "repeat_against": "",
                    "noRetry": "false",
                    "getOnlyTokens": "undefined",
                    "log_id": "",
                    "app_name": "AF-Renderer::Self",
                    "_": str(int(time.time() * 1000)),
                    "sid": sid,
                },
                json={
                    "formValues": {
                        "Section 1": {k: {"value": v} for k, v in values.items()}
                    }
                },
                headers={"X-Requested-With": "XMLHttpRequest"},
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            body = response.json()
            transformed = body.get("integration", {}).get("transformed")
            if not transformed:
                raise ValueError(f"Plymouth lookup failed: {body.get('error')}")
            # An empty result is a list, others a dict of rows
            return list(dict(transformed["rows_data"] or {}).values())

        today = datetime.now()
        key_rows = run_lookup(KEY_LOOKUP_ID, {"request_type": "GARDEN"})
        if not key_rows:
            raise ValueError("Plymouth gave no key for its bin day lookup")
        rows = run_lookup(
            COLLECTIONS_LOOKUP_ID,
            {
                "collectiveKey": key_rows[0]["collectiveKey"],
                "collectiveUPRN": uprn,
                "collectiveGetJobStartDate": today.strftime("%Y-%m-%dT00:00:00"),
                "collectiveGetJobEndDate": (
                    today + timedelta(days=LOOKAHEAD_DAYS)
                ).strftime("%Y-%m-%dT00:00:00"),
            },
        )

        collections = {
            (
                datetime.strptime(row["collectiveCollectionDate"], date_format),
                bin_name(row["collectiveWasteType"]),
            )
            for row in rows
            if row.get("collectiveCollectionDate")
        }
        if not collections:
            raise ValueError(f"Plymouth has no upcoming collections for UPRN {uprn}")
        return {
            "bins": [
                {"type": name, "collectionDate": day.strftime(date_format)}
                for day, name in sorted(collections)
            ]
        }
