from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


# import the wonderful Beautiful Soup and the URL grabber
class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:

        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)
        bindata = {"bins": []}

        BASE_URL = "https://elmbridge-self.achieveservice.com"
        INITIAL_URL = f"{BASE_URL}/service/Your_bin_collection_days"
        AUTH_URL = f"{BASE_URL}/authapi/isauthenticated"
        API_URL = f"{BASE_URL}/apibroker/runLookup"

        self._session = AchieveFormsSession()
        # The session loads the form's page itself, for the token that runLookup needs
        params: dict[str, str | int] = {
            "uri": INITIAL_URL,
            "hostname": "elmbridge-self.achieveservice.com",
            "withCredentials": "true",
        }
        r = self._session.get(AUTH_URL, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        session_key = data["auth-session"]

        params: dict[str, int | str] = {
            "id": "663b557cdaece",
            "repeat_against": "",
            "noRetry": "false",
            "getOnlyTokens": "undefined",
            "log_id": "",
            "app_name": "AF-Renderer::Self",
            "_": int(datetime.now().timestamp() * 1000),
            "sid": session_key,
        }
        payload = {
            "formValues": {
                "Section 1": {
                    "UPRN": {"value": user_uprn},
                }
            }
        }
        r = self._session.post(
            API_URL, params=params, json=payload, timeout=30
        )
        r.raise_for_status()

        data = r.json()
        rows_data = data["integration"]["transformed"]["rows_data"]
        if not rows_data:
            raise ValueError("No collections found for this UPRN.")
        collections = list(rows_data.values())

        for collection in collections:
            date = collection["Date"]
            # Service1, Service2 and so on: one for each bin that is due that day
            for field, service in collection.items():
                if not field.startswith("Service"):
                    continue
                if not service:
                    continue
                service = service.removesuffix(" Collection Service")

                dict_data = {
                    "type": service,
                    "collectionDate": datetime.strptime(
                        date, "%d/%m/%Y %H:%M:%S"
                    ).strftime("%d/%m/%Y"),
                }
                bindata["bins"].append(dict_data)

        if not bindata["bins"]:
            raise ValueError("No collections found for this UPRN.")

        return bindata
