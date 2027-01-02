import re
import time
from concurrent.futures import ThreadPoolExecutor

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


def find_uprn(addresses: list, paon: str) -> str:
    """The UPRN of the one address that matches a house number or name."""

    def display(address):
        return address["display"]

    def from_number(address):
        # "Shadows 7 Saxon Way, Cullompton" is also known as "7 Saxon Way"
        street = re.escape(address.get("street") or "")
        numbered = re.search(rf"(?<!\S)\d\S*\s+{street},.*", display(address), re.I)
        return numbered.group(0) if street and numbered else display(address)

    label = display if matching_addresses(addresses, paon, display) else from_number
    return select_unique_address(addresses, paon, label=label)["uprn"]


# import the wonderful Beautiful Soup and the URL grabber
class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:

        user_uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon") or kwargs.get("house_number")
        if not user_uprn:
            check_postcode(postcode)
            check_paon(paon)
        bindata = {"bins": []}

        SESSION_URL = "https://my.middevon.gov.uk/authapi/isauthenticated?uri=https%253A%252F%252Fmy.middevon.gov.uk%252Fen%252FAchieveForms%252F%253Fform_uri%253Dsandbox-publish%253A%252F%252FAF-Process-2289dd06-9a12-4202-ba09-857fe756f6bd%252FAF-Stage-eb382015-001c-415d-beda-84f796dbb167%252Fdefinition.json%2526redirectlink%253D%25252Fen%2526cancelRedirectLink%253D%25252Fen%2526consentMessage%253Dyes&hostname=my.middevon.gov.uk&withCredentials=true"

        API_URL = "https://my.middevon.gov.uk/apibroker/runLookup"

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://my.middevon.gov.uk/fillform/?iframe_id=fillform-frame-1&db_id=",
        }

        ADDRESS_LOOKUP_ID = "64c24c3e7f5bb"

        ids = [
            "6423144f50ec0",
            "641c7ae9b4c96",
            "645e13a01dba1",
            "642315aacb919",
            "64231699483cf",
            "642421bab7478",
            "6424229605d13",
            "645e14020c9cc",
        ]

        # One session serves every lookup: starting one takes longer than the lookup itself
        s = AchieveFormsSession()
        r = s.get(SESSION_URL, timeout=30)
        r.raise_for_status()
        sid = r.json()["auth-session"]

        def run_lookup(lookup_id, field, value):
            params = {
                "id": lookup_id,
                "repeat_against": "",
                "noRetry": "false",
                "getOnlyTokens": "undefined",
                "log_id": "",
                "app_name": "AF-Renderer::Self",
                # unix_timestamp
                "_": str(int(time.time() * 1000)),
                "sid": sid,
            }
            payload = {"formValues": {"Your Address": {field: {"value": value}}}}
            r = s.post(
                API_URL, json=payload, headers=headers, params=params, timeout=30
            )
            r.raise_for_status()
            data = r.json()
            if data.get("status") == "error":
                raise ValueError(
                    "Mid Devon's lookup is not working at the moment: "
                    f"{data.get('error', {}).get('message', 'unknown error')}"
                )
            return data["integration"]["transformed"]["rows_data"]

        if not user_uprn:
            addresses = run_lookup(ADDRESS_LOOKUP_ID, "postcode_search", postcode)
            if not addresses:
                raise ValueError(f"No addresses were found for {postcode}")
            user_uprn = find_uprn(list(addresses.values()), paon)
        user_uprn = str(user_uprn).zfill(12)

        def collections(lookup_id):
            return run_lookup(lookup_id, "listAddress", user_uprn)

        # The first lookup also fetches the form's token, which the others then share
        results = [collections(ids[0])]
        with ThreadPoolExecutor(max_workers=2) as executor:
            results.extend(executor.map(collections, ids[1:]))

        for rows_data in results:
            if isinstance(rows_data, dict):
                date = datetime.strptime(rows_data["0"]["display"], "%d-%b-%y")
                bin_types = (rows_data["0"]["CollectionItems"]).split(" and ")

                for bin_type in bin_types:
                    dict_data = {
                        "type": bin_type,
                        "collectionDate": date.strftime(date_format),
                    }
                    bindata["bins"].append(dict_data)

        if not bindata["bins"]:
            raise ValueError("No collections found for this UPRN.")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x.get("collectionDate"), "%d/%m/%Y")
        )

        return bindata
