import time
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import check_postcode, date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "contact.lincoln.gov.uk"
FORM_URL = f"https://{HOST}/service/Bin_Calendar"
ADDRESS_LOOKUP_ID = "69b7cf48e09e0"
COLLECTIONS_LOOKUP_ID = "69372c3785443"
LOOKAHEAD_DAYS = 42
REQUEST_TIMEOUT = 30


def parse_collections(entries: str) -> list[dict]:
    """The bins in the form's table, where each name row is followed by a date row.

    Names such as "Black (Refuse)" become "Black Bin".
    """
    bins = []
    name = None
    for row in BeautifulSoup(entries, "html.parser").find_all("tr"):
        text = row.get_text(" ", strip=True)
        if text.startswith("Collection On:"):
            day = datetime.strptime(
                text.removeprefix("Collection On:").strip(), "%A %d %B %Y"
            )
            bins.append({"type": name, "collectionDate": day.strftime(date_format)})
        elif text:
            name = f"{text.split(' (')[0]} Bin"
    return bins


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")

        session = AchieveFormsSession(FORM_URL)
        response = session.get(
            f"https://{HOST}/authapi/isauthenticated",
            params={"uri": FORM_URL, "hostname": HOST, "withCredentials": "true"},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def run_lookup(lookup_id: str, values: dict) -> dict:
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
                raise ValueError(f"Lincoln lookup failed: {body.get('error')}")
            # An empty result is a list, others a dict of rows
            return dict(transformed["rows_data"] or {})

        if uprn:
            # Setups made for the old form hold 12 digits
            uprn = str(uprn).lstrip("0")
        else:
            check_postcode(postcode)
            addresses = run_lookup(ADDRESS_LOOKUP_ID, {"street_search": postcode})
            if not addresses:
                raise ValueError(f"No addresses were found for {postcode}")
            paon = kwargs.get("paon")
            uprn = (
                self._match_by_paon(addresses, paon) if paon else next(iter(addresses))
            )

        today = datetime.now()
        rows = run_lookup(
            COLLECTIONS_LOOKUP_ID,
            {
                "uprndisplay": uprn,
                "fromdate": today.strftime("%Y-%m-%d"),
                "todate": (today + timedelta(days=LOOKAHEAD_DAYS)).strftime("%Y-%m-%d"),
            },
        )
        bins = [
            bin_
            for row in rows.values()
            for bin_ in parse_collections(row.get("entries") or "")
        ]
        if not bins:
            raise ValueError(f"Lincoln has no upcoming collections for UPRN {uprn}")
        return {"bins": bins}

    @staticmethod
    def _match_by_paon(rows_data, paon):
        """Match address by house number/name using the display field."""
        paon_norm = str(paon).strip().upper()

        for uprn, data in rows_data.items():
            display = str(data.get("display", "")).upper()
            first_line = display.split("\n")[0].strip()
            if (
                first_line.startswith(paon_norm + " ")
                or first_line.startswith(paon_norm + ",")
                or first_line == paon_norm
            ):
                return uprn

        for uprn, data in rows_data.items():
            display = str(data.get("display", "")).upper()
            if paon_norm in display:
                return uprn

        raise ValueError(
            f"Could not match house number/name '{paon}' in address results"
        )
