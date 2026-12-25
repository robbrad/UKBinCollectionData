import time

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "https://my.midlothian.gov.uk"
FORM_URL = f"{HOST}/service/Bin_Collection_Dates"

# The lookups the form runs, in order
ADDRESS_LOOKUP = "68f7a2ca3325e"
COLLECTIONS_LOOKUP = "69948bdca6012"

DAYS_AHEAD = 60

BIN_TYPES = {
    "Residual Collection Service": "General waste",
    "Recycling Collection Service": "Recycling",
    "Food Collection Service": "Food waste",
    "Garden Collection Service": "Garden waste",
    "Glass Collection Service": "Glass",
    "Card Collection Service": "Cardboard",
}

# The lookup gives the usual dates only. These are the festive changes published at
# https://www.midlothian.gov.uk/info/1054/bins_and_recycling/372/festive_waste_and_recycling
# On these dates a bin goes out on the date given here. A bin that is not listed is not
# collected, or the council does not say, so it is left out.
FESTIVE_CHANGES = {
    "25/12/2026": {"General waste": "27/12/2026", "Food waste": "27/12/2026"},
    "28/12/2026": {"General waste": "28/12/2026", "Cardboard": "28/12/2026"},
    "01/01/2027": {"Cardboard": "03/01/2027", "Food waste": "03/01/2027"},
    "04/01/2027": {"General waste": "04/01/2027", "Cardboard": "04/01/2027"},
}


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def run_lookup(self, session, sid, lookup_id, values):
        """Run one of the form's lookups and return its rows."""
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
                    "Section 1": {k: {"value": v} for k, v in values.items()}
                }
            },
            headers={"X-Requested-With": "XMLHttpRequest"},
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()
        if result.get("status") != "done":
            raise ValueError(
                f"Midlothian lookup failed: {result.get('error') or result}"
            )
        return result["integration"]["transformed"]["rows_data"] or {}

    def parse_data(self, page: str, **kwargs) -> dict:
        # UPRN if given, otherwise resolve it from postcode + house number
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        if not user_uprn:
            check_postcode(user_postcode)
            check_paon(user_paon)

        session = AchieveFormsSession(FORM_URL)
        response = session.get(
            f"{HOST}/authapi/isauthenticated",
            params={
                "uri": FORM_URL,
                "hostname": HOST.split("//")[1],
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        if not user_uprn:
            addresses = self.run_lookup(
                session, sid, ADDRESS_LOOKUP, {"postcode": user_postcode}
            )
            if not addresses:
                raise ValueError(f"No addresses found for postcode {user_postcode}")
            user_uprn = select_unique_address(
                list(addresses.items()), user_paon, label=lambda a: a[1]["display"]
            )[0]
        check_uprn(user_uprn)

        # A collection moved off a holiday is still to come after its usual day, so ask
        # from the usual day until the new one has passed
        today = datetime.now()
        from_date = today
        for usual, changes in FESTIVE_CHANGES.items():
            usual_date = datetime.strptime(usual, date_format)
            last = max(datetime.strptime(d, date_format) for d in changes.values())
            if usual_date.date() <= today.date() <= last.date():
                from_date = usual_date
        rows = self.run_lookup(
            session,
            sid,
            COLLECTIONS_LOOKUP,
            {
                "uprn": str(user_uprn),
                "UPRN": str(user_uprn),
                "fromDate": from_date.strftime("%Y-%m-%d"),
                "toDate": (today + timedelta(days=DAYS_AHEAD)).strftime("%Y-%m-%d"),
            },
        )

        data = {"bins": []}
        for row in rows.values():
            bin_type = BIN_TYPES.get(row["Service"], row["Service"])
            date = row["Date"].split()[0]
            if date in FESTIVE_CHANGES:
                date = FESTIVE_CHANGES[date].get(bin_type)
            if not date or datetime.strptime(date, date_format).date() < today.date():
                continue
            data["bins"].append({"type": bin_type, "collectionDate": date})

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
