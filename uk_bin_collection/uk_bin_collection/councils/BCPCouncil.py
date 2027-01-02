import re

import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

# The two services behind https://bcpportal.bcpcouncil.gov.uk/checkyourbincollection
GAZETTEER_URL = (
    "https://apim-uks-cepprod-int-01.azure-api.net/statmap/bcp_gazetteer/"
)
GAZETTEER_TOKEN = "dd87766e5332269289d6f311823e5389"
BINS_URL = "https://ad232018f343eafa9c78cb1945b326.aa.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/58253d7b7d754447acf9fe5fcf76f493/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=HlpD9s2JUFsRdnZTG5jWvRbDlm4OgRMxDVe02yzcJoA"


def without_name(address: str) -> str:
    """'SANDPIPER, 1B, HARBOUR VIEW ROAD' -> '1B, HARBOUR VIEW ROAD'"""
    return re.sub(r"^(?:[^\d,]+,\s*)+(?=\d)", "", address)


def choose_address(addresses: list, wanted: str) -> tuple:
    """
    Pick the one address the user asked for, or raise ValueError.
        :param addresses: the council's address records
        :param wanted: house number, name, or the start of the address
        :return: the address, and whether it has to be a flat
    """

    def label(item):
        return item["address"]

    wanted = str(wanted or "").strip()
    if wanted[:1].isdigit():
        # The council puts a house name or business before the number
        matches = matching_addresses(
            addresses, wanted, lambda item: without_name(label(item))
        )
        exact = matching_addresses(matches, wanted, label)
        if len(exact) == 1 and len({without_name(label(m)) for m in matches}) == 1:
            return exact[0], False
        if len(matches) == 1:
            return matches[0], False
        if matches:
            raise ValueError(
                f"'{wanted}' matches {len(matches)} addresses, so give more of the address: "
                + "; ".join(label(m) for m in matches[:10])
            )
        # Nothing matches: this raises too, listing what the council has
        return select_unique_address(addresses, wanted, label), False

    flat = re.match(r"(?:flat|apartment|apt|unit)\s+(\d+[a-z]?\b.*\w.*)$", wanted, re.I)
    if flat and not matching_addresses(addresses, wanted, label):
        # Some blocks are listed as "3, NEWTON LODGE" and not "FLAT 3, NEWTON LODGE"
        number, _, building = flat.group(1).partition(",")
        if building.strip():
            return select_unique_address(addresses, flat.group(1), label), True
    return select_unique_address(addresses, wanted, label), False


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": "Mozilla/5.0",
                "Referer": "https://bcpportal.bcpcouncil.gov.uk/",
            }
        )

        uprn = kwargs.get("uprn")
        if not uprn:
            uprn = self.find_uprn(
                session,
                kwargs.get("postcode"),
                kwargs.get("paon") or kwargs.get("house_number"),
            )

        response = session.post(BINS_URL, json={"uprn": str(uprn)}, timeout=30)
        response.raise_for_status()
        # The council's service sends an empty reply for a property it has no bins for
        rows = (response.json().get("data") if response.text.strip() else None) or []

        bindata = {"bins": []}
        for row in rows:
            for collection in row.get("scheduleDateRange") or []:
                bindata["bins"].append(
                    {
                        "type": row["wasteContainerUsageTypeDescription"],
                        "collectionDate": datetime.strptime(
                            collection, "%Y-%m-%d"
                        ).strftime(date_format),
                    }
                )
        if not bindata["bins"]:
            raise ValueError(f"No bin collection dates found for UPRN {uprn}")

        bindata["bins"].sort(
            key=lambda b: datetime.strptime(b["collectionDate"], date_format)
        )
        return bindata

    def find_uprn(self, session, postcode: str, house: str) -> str:
        """Find the property with the address search of the council's bin day page."""
        if not postcode:
            raise ValueError("Give a UPRN, or a postcode and house number or name.")
        check_paon(house)
        params = {"token": GAZETTEER_TOKEN}

        response = session.get(
            GAZETTEER_URL + "suggest",
            params={**params, "searchedTerm": postcode},
            timeout=30,
        )
        response.raise_for_status()
        compact = re.sub(r"\s", "", postcode).upper()
        addresses = [
            item
            for item in response.json().get("items") or []
            if re.sub(r"\s", "", item["address"]).upper().endswith(compact)
        ]
        if not addresses:
            raise ValueError(f"No addresses found for postcode {postcode}")

        chosen, must_be_flat = choose_address(addresses, house)

        response = session.get(
            f"{GAZETTEER_URL}{chosen['id']}", params=params, timeout=30
        )
        response.raise_for_status()
        record = response.json()
        if must_be_flat and not (
            record.get("SAO_START_NUMBER") or record.get("SAO_TEXT")
        ):
            # "Flat 2, Newton Road" must not get the house at 2 Newton Road
            raise ValueError(f"No address matching '{house}' was found")
        if not record.get("UPRN"):
            raise ValueError(f"The council has no UPRN for {chosen['address']}")
        return record["UPRN"]
