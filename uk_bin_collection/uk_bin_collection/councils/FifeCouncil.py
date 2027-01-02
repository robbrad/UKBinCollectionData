from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

API_URL = "https://fife.form.uk.empro.verintcloudservices.com/api"
COMMON_PARAMS = {"loadform": "true", "access": "citizen", "locale": "en"}


class CouncilClass(AbstractGetBinDataClass):
    """
    Fife Council's bin calendar, a Verint form. This makes the same calls as the
    form: sign in as a guest, search the postcode, load the property for its UPRN,
    and ask for that UPRN's collections.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        check_paon(user_paon)

        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
                "Referer": "https://fife.portal.uk.empro.verintcloudservices.com/",
            }
        )

        def call(method, path, **options):
            response = session.request(
                method, f"{API_URL}/{path}", timeout=30, **options
            )
            response.raise_for_status()
            # Every answer carries the key for the next call
            if "authorization" in response.headers:
                session.headers["Authorization"] = response.headers["authorization"]
            return response.json()

        call(
            "GET",
            "citizen",
            params={"archived": "Y", "preview": "false", "locale": "en"},
        )

        found = call(
            "POST",
            "widget",
            params={
                "action": "propertysearch",
                "actionedby": "ps_3SHSN93",
                **COMMON_PARAMS,
            },
            json={"name": "bin_calendar", "data": {"postcode": user_postcode}},
        )
        address = select_unique_address(
            found.get("data") or [], user_paon, label=lambda option: option["label"]
        )

        details = call(
            "POST",
            "getobjectdata",
            params={"objecttype": "property", "objectid": address["value"]},
        )
        uprn = details["profileData"]["property-UPRN"]

        result = call(
            "POST",
            "custom",
            params={
                "action": "powersuite_bin_calendar_collections",
                "actionedby": "bin_calendar",
                **COMMON_PARAMS,
            },
            json={"name": "bin_calendar", "data": {"uprn": uprn}},
        )
        collections = (result.get("data") or {}).get("tab_collections") or []
        if not collections:
            raise ValueError(f"No collections found for {address['label']}")

        bindata = {"bins": []}
        for collection in collections:
            # Example: "Wednesday, November 12, 2025"
            collection_date = datetime.strptime(collection["date"], "%A, %B %d, %Y")
            bindata["bins"].append(
                {
                    "type": collection["colour"],
                    "collectionDate": collection_date.strftime(date_format),
                }
            )

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return bindata
