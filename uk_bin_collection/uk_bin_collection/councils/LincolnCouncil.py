import time

from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://contact.lincoln.gov.uk"
FORM_URL = f"{BASE_URL}/service/Bin_Calendar"
ADDRESS_LOOKUP = "69b7cf48e09e0"
COLLECTIONS_LOOKUP = "69372c3785443"
DAYS_AHEAD = 28


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")

        session = AchieveFormsSession(page_url=FORM_URL)
        response = session.get(
            f"{BASE_URL}/authapi/isauthenticated",
            params={
                "uri": FORM_URL,
                "hostname": "contact.lincoln.gov.uk",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        if user_uprn:
            # The council's own list has UPRNs without leading zeros
            uprn = str(user_uprn).strip().lstrip("0")
        else:
            check_postcode(user_postcode)
            check_paon(user_paon)
            rows = self._run_lookup(
                session, sid, ADDRESS_LOOKUP, {"street_search": user_postcode}
            )
            if not rows:
                raise ValueError(f"No addresses found for postcode {user_postcode}")
            address = select_unique_address(
                list(rows.values()), user_paon, label=lambda row: row["display"]
            )
            uprn = address["name"]

        today = datetime.now().date()
        rows = self._run_lookup(
            session,
            sid,
            COLLECTIONS_LOOKUP,
            {
                "uprndisplay": uprn,
                "fromdate": today.isoformat(),
                "todate": (today + timedelta(days=DAYS_AHEAD)).isoformat(),
            },
        )

        # One table: a row with the bin's name, then a row with its collection date
        bins = []
        for row in rows.values() if rows else []:
            bin_type = None
            for cell in BeautifulSoup(row["entries"] or "", "html.parser").find_all("td"):
                text = cell.get_text(" ", strip=True)
                if text.startswith("Collection On:"):
                    collection_date = datetime.strptime(
                        text.removeprefix("Collection On:").strip(), "%A %d %B %Y"
                    )
                    bins.append(
                        {
                            "type": bin_type,
                            "collectionDate": collection_date.strftime(date_format),
                        }
                    )
                elif text:
                    bin_type = text

        if not bins:
            raise ValueError(f"No collection dates found for UPRN {uprn}")

        bins.sort(key=lambda b: datetime.strptime(b["collectionDate"], date_format))
        return {"bins": bins}

    @staticmethod
    def _run_lookup(session, sid, lookup_id, values):
        """Rows of one of the form's lookups; an empty list when there are none."""
        response = session.post(
            f"{BASE_URL}/apibroker/runLookup",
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
                    "Section 1": {key: {"value": value} for key, value in values.items()}
                }
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["integration"]["transformed"]["rows_data"]
