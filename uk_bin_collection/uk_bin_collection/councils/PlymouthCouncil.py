import time
from datetime import datetime, timedelta

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


# The form behind "Check my collection day" on https://www.plymouth.gov.uk/check-your-bin-day
PROCESS_ID = "AF-Process-084d6742-3572-41ba-ac1a-430750451f9d"
STAGE_ID = "AF-Stage-67ba684d-0a5b-48f8-9c50-1c01cc43c396"
FORM_ID = "AF-Form-2782d5d8-9470-4a9c-b5f1-5f4e83904d7f"
FORM_URL = (
    "https://plymouth-self.achieveservice.com/AchieveForms/?mode=fill&consentMessage=yes"
    f"&form_uri=sandbox-publish://{PROCESS_ID}/{STAGE_ID}/definition.json"
    f"&process=1&process_uri=sandbox-processes://{PROCESS_ID}&process_id={PROCESS_ID}"
)
SESSION_URL = "https://plymouth-self.achieveservice.com/authapi/isauthenticated"
API_URL = "https://plymouth-self.achieveservice.com/apibroker/runLookup"

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://plymouth-self.achieveservice.com/fillform/?iframe_id=fillform-frame-1&db_id=",
}

COLLECTIVE_KEY_LOOKUP_ID = "6936e38f6d376"
COLLECTIVE_JOBS_LOOKUP_ID = "698b9c49a3c13"
LOOKAHEAD_DAYS = 24
REQUEST_TIMEOUT = 30


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)
        bindata = {"bins": []}

        s = AchieveFormsSession(page_url=FORM_URL)
        r = s.get(
            SESSION_URL,
            params={
                "uri": FORM_URL,
                "hostname": "plymouth-self.achieveservice.com",
                "withCredentials": "true",
            },
            timeout=REQUEST_TIMEOUT,
        )
        r.raise_for_status()
        session_data = r.json()

        if not isinstance(session_data, dict):
            raise ValueError(
                f"Plymouth session lookup returned invalid JSON structure: {session_data}"
            )

        sid = session_data.get("auth-session")
        if not sid:
            raise ValueError(
                f"Plymouth session lookup returned no auth-session: {session_data}"
            )

        def run_lookup(lookup_id: str, data: dict) -> dict:
            params = {
                "id": lookup_id,
                "repeat_against": "",
                "noRetry": "false",
                "getOnlyTokens": "undefined",
                "log_id": "",
                "app_name": "AF-Renderer::Self",
                "_": str(int(time.time() * 1000)),
                "sid": sid,
            }
            r = s.post(
                API_URL,
                json=data,
                headers=HEADERS,
                params=params,
                timeout=REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            response_data = r.json()

            if not isinstance(response_data, dict):
                raise ValueError(
                    f"Plymouth lookup {lookup_id} returned invalid JSON structure: {response_data}"
                )

            integration = response_data.get("integration")
            if integration is None:
                integration = {}
            elif not isinstance(integration, dict):
                raise ValueError(
                    f"Plymouth lookup {lookup_id} returned invalid integration structure: {response_data}"
                )

            transformed = integration.get("transformed")
            if transformed is None:
                raise ValueError(
                    f"Plymouth lookup {lookup_id} returned no transformed data: {response_data}"
                )
            if not isinstance(transformed, dict):
                raise ValueError(
                    f"Plymouth lookup {lookup_id} returned invalid transformed structure: {response_data}"
                )

            rows_data = transformed.get("rows_data")
            if not isinstance(rows_data, dict):
                raise ValueError(
                    f"Plymouth lookup {lookup_id} returned invalid rows_data: {response_data}"
                )

            return rows_data

        start_date = datetime.now().strftime("%Y-%m-%dT00:00:00")
        end_date = (datetime.now() + timedelta(days=LOOKAHEAD_DAYS)).strftime(
            "%Y-%m-%dT00:00:00"
        )

        def form_data(values: dict) -> dict:
            return {
                "stopOnFailure": True,
                "usePHPIntegrations": True,
                "stage_id": STAGE_ID,
                "stage_name": "Check bin day",
                "formId": FORM_ID,
                "formValues": {
                    "Section 1": {
                        name: {"name": name, "value": value}
                        for name, value in values.items()
                    }
                },
                "isPublished": True,
                "formName": "Check your collection days",
                "processId": PROCESS_ID,
            }

        key_rows = run_lookup(COLLECTIVE_KEY_LOOKUP_ID, form_data({}))
        collective_key = next(
            (
                row["collectiveKey"]
                for row in key_rows.values()
                if isinstance(row, dict) and row.get("collectiveKey")
            ),
            None,
        )
        if not collective_key:
            raise ValueError("Plymouth collective key lookup returned no collectiveKey")

        collective_rows = run_lookup(
            COLLECTIVE_JOBS_LOOKUP_ID,
            form_data(
                {
                    "collectiveKey": collective_key,
                    "collectiveUPRN": str(user_uprn),
                    "collectiveGetJobStartDate": start_date,
                    "collectiveGetJobEndDate": end_date,
                }
            ),
        )

        seen = set()

        for row in collective_rows.values():
            waste_type = row.get("collectiveWasteType", "").lower()
            collection_date = row.get("collectiveCollectionDate", "").strip()

            if not collection_date or waste_type == "no jobs found":
                continue

            if "garden" in waste_type:
                bin_type = "Garden Waste Bin"
            elif "food waste" in waste_type or "food" in waste_type:
                bin_type = "Food Waste Bin"
            elif "recycling" in waste_type or "recycl" in waste_type:
                bin_type = "Green Recycling Bin"
            elif "residual" in waste_type or "general" in waste_type:
                bin_type = "Brown Domestic Bin"
            else:
                raise ValueError(
                    f"Unexpected Plymouth collectiveWasteType '{waste_type}' in row: {row}"
                )

            key = (bin_type, collection_date)
            if key not in seen:
                seen.add(key)
                bindata["bins"].append(
                    {"type": bin_type, "collectionDate": collection_date}
                )

        if not bindata["bins"]:
            raise ValueError("Plymouth returned no collection dates for this UPRN")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], "%d/%m/%Y")
        )

        return bindata
