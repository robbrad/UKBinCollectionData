import html

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://knowsleytransaction.mendixcloud.com"
ENQUIRY = "OnlineServices.OS_vmBinCollectionEnquiry"
REDIRECT_MICROFLOW = "Service_YouAreBeingRedirected.SUB_YouAreBeingRedirected"
# The dates on the council's page, which labels them "Maroon bin next collection date"
BINS = {"NextMaroon": "Maroon", "NextGrey": "Grey", "NextBlue": "Blue"}


class MendixSession:
    """
    Makes the calls of Knowsley's bin collection page, a Mendix app.

    The server keeps nothing about the enquiry, so each call sends along the
    objects it works on, as the server last described them, and their changes.
    """

    def __init__(self):
        self.session = requests.Session()
        self.objects = {}
        self.changes = {}

    def get(self, path, **params):
        response = self.session.get(f"{BASE_URL}/{path}", params=params, timeout=30)
        response.raise_for_status()
        return response.text

    def call(self, guids=(), **body):
        response = self.session.post(
            f"{BASE_URL}/xas/",
            json={
                **body,
                "changes": {g: self.changes[g] for g in guids if g in self.changes},
                "objects": [self.objects[g] for g in guids],
            },
            timeout=30,
        )
        response.raise_for_status()
        result = response.json()
        for item in result.get("objects", []):
            self.objects[item["guid"]] = item
        for guid, values in result.get("changes", {}).items():
            self.changes.setdefault(guid, {}).update(values)
        return result

    def run_button(self, page, caption, parameter, guid, guids):
        """Press a button. Its id changes with every release of the app, so look it up."""
        button = re.search(
            rf'"value":"{re.escape(caption)}".*?"operationId":"([^"]+)"', page, re.S
        )
        if not button:
            raise ValueError(f"Knowsley's page has no '{caption}' button any more")
        return self.call(
            guids,
            action="runtimeOperation",
            operationId=button[1],
            params={parameter: {"guid": guid}},
            validationGuids=[],
        )


def _opened_form(result: dict) -> dict:
    for instruction in result.get("instructions", []):
        if instruction["type"] == "open_form":
            return instruction["args"]
    raise ValueError("Knowsley's site did not open its bin collection page")


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        user_postcode = kwargs.get("postcode")
        check_paon(user_paon)
        check_postcode(user_postcode)

        app = MendixSession()
        app.get("link/youarebeingredirected", target="bincollectioninformation")
        start = app.call(
            action="get_session_data",
            params={
                "hybrid": False,
                "offline": False,
                "referrer": None,
                "profile": "",
                "timezoneoffset": 0,
                "timezoneId": "UTC",
                "preferredLanguages": ["en-GB", "en"],
                "version": 2,
            },
        )
        app.session.headers["X-Csrf-Token"] = start["csrftoken"]

        # The site opens on a "you are being redirected" page that waits five
        # seconds before it makes this call
        (redirect,) = _opened_form(start)["FormParameters"].values()
        form = _opened_form(
            app.call(
                [redirect],
                action="executeaction",
                params={
                    "actionname": REDIRECT_MICROFLOW,
                    "applyto": "selection",
                    "guids": [redirect],
                },
                context=[],
            )
        )
        (enquiry,) = form["FormParameters"].values()
        form_page = html.unescape(
            app.get(f"pages/en_US/{form['FormPath']}", **{start["cachebust"]: ""})
        )

        app.changes.setdefault(enquiry, {})["EnquiryPostcodeOrStreetName"] = {
            "value": user_postcode
        }
        found = app.run_button(
            form_page, "Search for address", "OS_MissedBinEnquiry", enquiry, [enquiry]
        )
        address = select_unique_address(
            [
                (values["FullAddress"]["value"], guid)
                for guid, values in found["changes"].items()
                if "FullAddress" in values
            ],
            user_paon,
            label=lambda option: option[0],
        )
        app.run_button(
            form_page,
            "Choose this address",
            "Generic_Address",
            address[1],
            [enquiry, address[1]],
        )

        result = app.changes[enquiry]
        if (result.get("EnquiryAddress") or {}).get("value") != address[0]:
            raise ValueError(f"Knowsley's site gave no answer for {address[0]}")

        bindata = {"bins": []}
        for field, bin_type in BINS.items():
            value = (result.get(field) or {}).get("value")
            if value:
                # Example: "Monday 11/01/2027"
                collection_date = datetime.strptime(value.strip(), "%A %d/%m/%Y")
                bindata["bins"].append(
                    {
                        "type": bin_type,
                        "collectionDate": collection_date.strftime(date_format),
                    }
                )
        if not bindata["bins"]:
            raise ValueError(f"No collection dates found for {address[0]}")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return bindata
