import time

from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "https://portal.walthamforest.gov.uk"
PROCESS = "AF-Process-d62ccdd2-3de9-48eb-a229-8e20cbdd6393"
FORM_URL = (
    f"{HOST}/AchieveForms/?mode=fill&consentMessage=yes"
    f"&form_uri=sandbox-publish://{PROCESS}/AF-Stage-8bf39bf9-5391-4c24-857f-0dc2025c67f4/definition.json"
    f"&process=1&process_uri=sandbox-processes://{PROCESS}&process_id={PROCESS}"
)

# The lookups the form runs, in order
ADDRESS_LOOKUP = "5694fd42a5541"
FLAG_LOOKUP = "5e53b07539c56"
COLLECTIONS_LOOKUP = "5e208cda0d0a0"
RESULT_LOOKUP = "5d8270c0db201"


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
                f"Waltham Forest lookup failed: {result.get('error') or result}"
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
                session,
                sid,
                ADDRESS_LOOKUP,
                {"postcode_search": user_postcode, "postcodeFound": "1"},
            )
            if not addresses:
                raise ValueError(f"No addresses found for postcode {user_postcode}")
            user_uprn = select_unique_address(
                list(addresses.items()), user_paon, label=lambda a: a[1]["display"]
            )[0]
        check_uprn(user_uprn)
        address = {"inputUPRN": str(user_uprn), "calcUPRN": str(user_uprn)}

        # High street properties with several sack collections a day have no bin dates
        flags = self.run_lookup(session, sid, FLAG_LOOKUP, address)
        if "FLASH Property" in str(flags):
            raise ValueError(
                "Waltham Forest collects sacks from this address on fixed days and "
                "does not publish bin dates for it"
            )

        rows = list(self.run_lookup(session, sid, COLLECTIONS_LOOKUP, address).values())
        if not rows:
            raise ValueError(f"No collections found for UPRN {user_uprn}")

        # The council turns these rows into the dates it shows. Bins that were
        # withdrawn have "NaN" for a date and are left out of its answer.
        arrays = {
            "serviceNameArray": "ServiceName",
            "nextCollectionDateArray": "NextCollectionDate",
            "serviceItemIDArray": "ServiceItemID",
            "siteServiceValidFromArray": "SiteServiceValidFrom",
            "siteServiceValidToArray": "SiteServiceValidTo",
        }
        values = {**address, "siteCollectionsSuccessFlag": "true"}
        for name, key in arrays.items():
            values[name] = values[name + "1"] = ",".join(row[key] for row in rows)
        result = self.run_lookup(session, sid, RESULT_LOOKUP, values)
        soup = BeautifulSoup(
            "".join(row.get("binCollectionHTML") or "" for row in result.values()),
            features="html.parser",
        )

        today = datetime.now().date()
        data = {"bins": []}
        for heading in soup.find_all("h5"):
            text = heading.find_next("p")
            match = re.search(
                r"(\d{1,2}) ([A-Za-z]+)", text.get_text(" ") if text else ""
            )
            if not match:
                continue
            # No year is given: take the nearest, so a date just gone stays past
            # instead of turning into one next year
            undated = datetime.strptime(
                f"{match.group(1)} {match.group(2)} 2000", "%d %B %Y"
            )
            date = get_nearest_occurrence_from_day_month(undated).date()
            if date < today:
                continue
            entry = {
                "type": heading.get_text(strip=True),
                "collectionDate": date.strftime(date_format),
            }
            if entry not in data["bins"]:
                data["bins"].append(entry)

        if not data["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        data["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return data
