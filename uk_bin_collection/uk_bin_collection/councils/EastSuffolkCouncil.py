import re
import time

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "https://my.eastsuffolk.gov.uk"
FORM_PAGE = f"{HOST}/service/Bin_collection_dates_finder"
TOKEN_LOOKUP = "59e73f8bd860c"
COLLECTIONS_LOOKUP = "68f900a32e7a4"


def clean_bin_type(raw: str) -> str:
    """Tidy a bin name from the council's table.

    The council has changed its wording more than once, so both forms are
    handled: a trailing " - standard bin" and a bracketed descriptor such as
    "(green bin)", which can also sit mid-name.
    """
    # Strip emojis by keeping only ASCII
    bin_type = raw.encode("ascii", "ignore").decode("ascii").strip()
    idx = bin_type.lower().find(" - standard bin")
    if idx != -1:
        bin_type = bin_type[:idx]
    bin_type = re.sub(r"\([^)]*\)", "", bin_type)
    return " ".join(bin_type.split()).title()


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        session = AchieveFormsSession()
        response = session.get(
            f"{HOST}/authapi/isauthenticated",
            params={
                "uri": FORM_PAGE,
                "hostname": "my.eastsuffolk.gov.uk",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def lookup(lookup_id, details):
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
                json={
                    "formValues": {
                        "Details": {k: {"value": v} for k, v in details.items()}
                    }
                },
                headers={"X-Requested-With": "XMLHttpRequest"},
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()
            transformed = (result.get("integration") or {}).get("transformed") or {}
            if result.get("status") != "done" or transformed.get("error"):
                raise ValueError(f"East Suffolk lookup {lookup_id} failed")
            return list((transformed.get("rows_data") or {}).values())

        rows = lookup(TOKEN_LOOKUP, {"bartecMode": "Live"})
        if not rows or not rows[0].get("AuthenticateResponse"):
            raise ValueError("East Suffolk gave no token for the collection dates")

        # The form asks for the next four weeks
        start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=28)
        rows = lookup(
            COLLECTIONS_LOOKUP,
            {
                "bartecMode": "Live",
                "AuthenticateResponse": rows[0]["AuthenticateResponse"],
                "finalUPRN": str(user_uprn),
                "date_from": start.strftime("%Y-%m-%d"),
                "date_from_formatted": start.isoformat(),
                "minimum_date": start.isoformat(),
                "date_to": end.strftime("%Y-%m-%d"),
                "date_to_formatted": end.isoformat(),
                "maximum_date": end.isoformat(),
            },
        )

        data = {"bins": []}
        for row in rows:
            data["bins"].append(
                {
                    "type": clean_bin_type(row["CollectionTypeDescriptive"]),
                    "collectionDate": datetime.strptime(
                        row["CollectionDateFormatted"], "%d/%m/%Y"
                    ).strftime(date_format),
                }
            )
        if not data["bins"]:
            raise ValueError("East Suffolk listed no bin collections for this address")

        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
