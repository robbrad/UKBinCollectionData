import time

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "https://my.threerivers.gov.uk"
PROCESS = "AF-Process-52df96e3-992a-4b39-bba3-06cfaabcb42b"
FORM_PAGE = (
    f"{HOST}/en/AchieveForms/?mode=fill&consentMessage=yes"
    f"&form_uri=sandbox-publish://{PROCESS}/AF-Stage-01ee28aa-1584-442c-8d1f-119b6e27114a/definition.json"
    f"&process=1&process_uri=sandbox-processes://{PROCESS}&process_id={PROCESS}&noLoginPrompt=1"
)
TOKEN_LOOKUP = "58986058d4be0"
COLLECTIONS_LOOKUP = "58ac332f9e831"


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        session = AchieveFormsSession(page_url=FORM_PAGE)
        response = session.get(
            f"{HOST}/authapi/isauthenticated",
            params={
                "uri": FORM_PAGE,
                "hostname": "my.threerivers.gov.uk",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def lookup(lookup_id, form_values):
            response = session.post(
                f"{HOST}/apibroker/runLookup",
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
                json={"formValues": form_values},
                headers={"X-Requested-With": "XMLHttpRequest"},
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            transformed = (result.get("integration") or {}).get("transformed") or {}
            if result.get("status") != "done" or transformed.get("error"):
                raise ValueError(f"Three Rivers lookup {lookup_id} failed")
            return list((transformed.get("rows_data") or {}).values())

        # The form asks for the next two weeks
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        two_weeks = today + timedelta(days=14)
        address = {
            "UPRN": {"value": str(user_uprn)},
            "todaysdate": {"value": today.isoformat()},
            "twoweeksaftertoday": {"value": two_weeks.strftime("%Y-%m-%d")},
            "twoweeks": {"value": two_weeks.isoformat()},
        }

        rows = lookup(TOKEN_LOOKUP, {"Your address details": address})
        if not rows or not rows[0].get("token"):
            raise ValueError("Three Rivers gave no token for the collection dates")
        rows = lookup(
            COLLECTIONS_LOOKUP,
            {
                "Your address details": address,
                "Your collection dates": {"token": {"value": rows[0]["token"]}},
            },
        )
        if not rows:
            raise ValueError("Three Rivers listed no bin collections for this address")

        return {
            "bins": [
                {
                    "type": row["JobName"].strip(),
                    "collectionDate": datetime.strptime(
                        row["Date"], "%d-%m-%Y"
                    ).strftime(date_format),
                }
                for row in rows
            ]
        }
