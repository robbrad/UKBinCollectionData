import re
import time

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

HOST = "https://my.eastsuffolk.gov.uk"
FORM_PAGE = f"{HOST}/service/Bin_collection_dates_finder"
ADDRESS_LOOKUP = "60647bd7e6892"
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
    # One name has a stray dash before the bracket: "Container recycling -(blue lid)"
    return " ".join(bin_type.split()).rstrip(" -").title()


def address_labels(row: dict) -> list:
    """The ways a home in the council's address list can be written.

    The council puts a flat or a house name before the number, for example
    "Flat 3 Landguard Court 28 Tacon Road". People leave out the name of the
    building, or give only the number of a house that also has a name.
    """
    labels = [row["display"]]
    flat = (row.get("alt_flat") or "").strip()
    if flat:
        house = f"{row.get('alt_house') or ''} {row.get('alt_street') or ''}".strip()
        labels.append(house)
        unit = re.match(r"(?:flat|apartment|unit)\s+\w+(?=\s)", flat, re.IGNORECASE)
        if unit:
            labels.append(f"{unit.group()} {house}")
    return labels


def find_uprn(rows: list, house: str) -> str:
    """The UPRN of the one home that fits the house number or name, or ValueError."""
    if not str(house or "").strip():
        raise ValueError("A house number or name is needed to choose an address.")

    # "12" is number 12 itself if the council lists it, not a flat inside it
    matches = matching_addresses(rows, house, lambda row: row["display"])
    if not matches:
        matches = [
            row for row in rows if matching_addresses(address_labels(row), house)
        ]

    uprns = {row["uprn"] for row in matches}
    if len(uprns) == 1:
        return uprns.pop()
    if matches:
        raise ValueError(
            f"'{house}' matches {len(uprns)} addresses, so give more of the address: "
            + "; ".join(row["display"] for row in matches[:10])
        )
    raise ValueError(
        f"No matching address found for '{house}'. The council lists: "
        + "; ".join(row["display"] for row in rows[:10])
    )


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        if not user_uprn and not (user_postcode and user_paon):
            raise ValueError("Provide a UPRN, or a postcode and house number or name.")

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

        def lookup(lookup_id, details, section="Details"):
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
                        section: {k: {"value": v} for k, v in details.items()}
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

        if not user_uprn:
            rows = lookup(
                ADDRESS_LOOKUP, {"alt_postcode_search": user_postcode}, "Section 1"
            )
            if not rows:
                raise ValueError(f"No addresses found for postcode: {user_postcode}")
            user_uprn = find_uprn(rows, user_paon)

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
