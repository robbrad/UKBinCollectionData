from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://gloucester-self.achieveservice.com"
PAGE_URL = f"{BASE_URL}/service/Bins___Check_your_bin_day"

ADDRESS_LOOKUP = "57fb9bf5aa4b8"
CONTAINERS_LOOKUP = "63f72ddc8ca25"
COMMUNAL_REFUSE_LOOKUP = "645df93e1b901"
NEXT_DATE_LOOKUP = "63cfcf4756b5d"

# Container id field: the lookup for its rounds, and the fields that hold them
ROUND_LOOKUPS = {
    "RefuseId": ("63f731d2b50d7", ("Refuse1", "Refuse2")),
    "RefuseSackId": ("640b19496f299", ("Refuse_Sack1", "Refuse_Sack2")),
    "GardenId": ("63f8a15776b5d", ("Garden1", "Garden2")),
    "RecyclingId": ("63f89f73018c0", ("Recycling1", "Recycling2")),
    "FoodId": ("63f8a11714712", ("Food1", "Food2")),
}


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        check_uprn(user_uprn)
        check_postcode(user_postcode)
        user_uprn = str(user_uprn).strip().lstrip("0")

        session = AchieveFormsSession(page_url=PAGE_URL)
        response = session.get(
            f"{BASE_URL}/authapi/isauthenticated",
            params={
                "uri": PAGE_URL,
                "hostname": "gloucester-self.achieveservice.com",
                "withCredentials": "true",
            },
            timeout=30,
        )
        response.raise_for_status()
        sid = response.json()["auth-session"]

        def lookup(lookup_id, **fields):
            response = session.post(
                f"{BASE_URL}/apibroker/runLookup",
                params={
                    "id": lookup_id,
                    "repeat_against": "",
                    "noRetry": "false",
                    "getOnlyTokens": "undefined",
                    "log_id": "",
                    "app_name": "AF-Renderer::Self",
                    "sid": sid,
                },
                json={
                    "formValues": {
                        "Your waste collections": {
                            k: {"value": v} for k, v in fields.items()
                        }
                    }
                },
                timeout=30,
            )
            response.raise_for_status()
            rows = response.json()["integration"]["transformed"]["rows_data"]
            return list(rows.values()) if isinstance(rows, dict) else []

        offered = {
            row["uprn"].lstrip("0")
            for row in lookup(ADDRESS_LOOKUP, find_postcode=user_postcode)
            if row.get("uprn")
        }
        if user_uprn not in offered:
            raise ValueError(
                f"UPRN {user_uprn} was not offered for postcode {user_postcode}. "
                f"Gloucester returned {len(offered)} address(es); check the UPRN "
                f"belongs to this postcode."
            )

        containers = (lookup(CONTAINERS_LOOKUP, binUprn=user_uprn) or [{}])[0]
        round_dates = {}

        def next_date(id_field):
            """The first collection of a container, which can be on two rounds."""
            container_id = containers.get(id_field)
            if not container_id:
                return None
            lookup_id, round_fields = ROUND_LOOKUPS[id_field]
            rounds = (lookup(lookup_id, **{id_field: container_id}) or [{}])[0]
            dates = []
            for field in round_fields:
                round_id = rounds.get(field)
                if not round_id:
                    continue
                # The date belongs to the round, whatever container it is for
                if round_id not in round_dates:
                    rows = lookup(NEXT_DATE_LOOKUP, Recycling1=round_id)
                    value = rows[0].get("NextRecycling1DateISO") if rows else None
                    round_dates[round_id] = (
                        datetime.strptime(value, "%Y-%m-%d") if value else None
                    )
                if round_dates[round_id]:
                    dates.append(round_dates[round_id])
            return min(dates, default=None)

        collections = []
        refuse = next_date("RefuseId")
        if refuse:
            if lookup(COMMUNAL_REFUSE_LOOKUP, binUprn=user_uprn):
                collections.append(("Communal household waste", refuse))
            elif containers.get("binBlackCommunal") != "true":
                collections.append(("Household waste (black bin)", refuse))

        collections.append(
            ("Household waste (refuse sack)", next_date("RefuseSackId"))
        )
        collections.append(("Garden waste (green bin)", next_date("GardenId")))

        recycling = next_date("RecyclingId")
        if containers.get("binRecycleCommunal") == "true":
            collections.append(
                (
                    "Communal recycling: glass, tins, cans, plastic, paper and cardboard",
                    recycling,
                )
            )
            collections.append(("Communal recycling: food", next_date("FoodId")))
        else:
            collections.append(
                (
                    "Household recycling (green box, brown food bin and blue sack)",
                    recycling,
                )
            )

        bin_data = {
            "bins": [
                {"type": name, "collectionDate": date.strftime(date_format)}
                for name, date in sorted(
                    (c for c in collections if c[1]), key=lambda c: c[1]
                )
            ]
        }
        if not bin_data["bins"]:
            raise ValueError(
                f"Gloucester has no collection details for UPRN {user_uprn}"
            )
        return bin_data
