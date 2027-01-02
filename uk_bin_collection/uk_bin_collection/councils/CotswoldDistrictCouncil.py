import json
import re
from urllib.parse import unquote

import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.salesforce_property_flow import build_bins

# The council's own address for this site does not send its intermediate certificate, so
# this is the same site at its Salesforce address
SITE_URL = "https://publica.my.site.com/cdcservice/s"
PAGE = "waste-collection-enquiry"
FLOW = "WebFormAlloyWasteCollectionEnquiry"
CLIENT_CODE = "CDC"


def plain(address: str) -> str:
    """Upper case, without the punctuation that differs between address lists."""
    address = re.sub(r"['’.]", "", address.upper())
    return " ".join(re.sub(r"[,\-]", " ", address).split())


def find_properties(properties: list, wanted: str) -> list:
    """Return the properties that `wanted` names.

    A number also finds "Beech Cottage, 27 High Street" and "Flat 1, 27 High Street".
    Flats in one building can have different bins, so all of them are returned.
    """

    def text(item: dict) -> str:
        return item["fields"]["Name"]["value"]

    def label(item: dict) -> str:
        return plain(text(item))

    direct = matching_addresses(properties, plain(wanted), label)
    if direct or not re.search(r"\d", wanted):
        return direct
    units = []
    for item in properties:
        parts = text(item).split(",")
        for i in range(1, len(parts)):
            if matching_addresses([plain(",".join(parts[i:]))], plain(wanted)):
                units.append(item)
                break
    return units


def select_property(properties: list, wanted: str, postcode: str) -> dict:
    """Return the one property in the postcode that `wanted` names, or raise.

    `wanted` is a house number or name, or a longer address. The council may leave out
    or add a village or town, so parts at the end are dropped until something matches,
    but never one with a number in it: that would turn "Flat 2, 14 High Street" into
    any Flat 2.
    """
    in_postcode = [
        p
        for p in properties
        if plain(p["fields"]["Name"]["value"]).endswith(plain(postcode))
    ]
    parts = [part for part in wanted.split(",") if part.strip()]
    found = find_properties(in_postcode, ",".join(parts))
    while not found and len(parts) > 1 and not re.search(r"\d", parts[-1]):
        parts.pop()
        found = find_properties(in_postcode, ",".join(parts))
    if len(found) != 1:
        names = "; ".join(p["fields"]["Name"]["value"] for p in found or in_postcode)
        raise ValueError(
            f"{len(found)} addresses match '{wanted}' in {postcode}. Found: {names}"
        )
    return found[0]


class CouncilClass(AbstractGetBinDataClass):
    """Cotswold: the Salesforce flow behind the waste collection enquiry page."""

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        check_paon(user_paon)
        # The address may come with its postcode
        space = r"\s*"
        wanted = re.sub(
            rf"[,\s]*{space.join(user_postcode.replace(' ', ''))}\s*$",
            "",
            str(user_paon),
            flags=re.IGNORECASE,
        )

        session = requests.Session()
        session.headers["User-Agent"] = get_scraper_user_agent()

        # Calls must name the release the site runs on, which the page gives
        response = session.get(f"{SITE_URL}/{PAGE}", timeout=30)
        response.raise_for_status()
        source = unquote(response.text)
        framework = re.search(r'"fwuid":"([^"]+)"', source)
        app = re.search(
            r'"APPLICATION@markup://siteforce:communityApp":"([^"]+)"', source
        )
        if not framework or not app:
            raise ValueError("The waste collection enquiry page has changed")
        context = {
            "mode": "PROD",
            "fwuid": framework.group(1),
            "app": "siteforce:communityApp",
            "loaded": {"APPLICATION@markup://siteforce:communityApp": app.group(1)},
            "dn": [],
            "globals": {},
            "uad": True,
        }

        def call(controller: str, method: str, params: dict) -> dict:
            action = {
                "id": "1;a",
                "descriptor": f"aura://{controller}/ACTION${method}",
                "callingDescriptor": "UNKNOWN",
                "params": params,
            }
            reply = session.post(
                f"{SITE_URL}/sfsites/aura",
                data={
                    "message": json.dumps({"actions": [action]}),
                    "aura.context": json.dumps(context),
                    "aura.pageURI": f"/s/{PAGE}",
                    "aura.token": "null",
                },
                timeout=30,
            )
            reply.raise_for_status()
            result = reply.json()["actions"][0]
            if result["state"] != "SUCCESS":
                raise ValueError(f"{method} failed: {result['error']}")
            return result["returnValue"]

        def start_flow(**variables: str) -> dict:
            arguments = [
                {"name": name, "type": "String", "value": value}
                for name, value in variables.items()
            ]
            return call(
                "FlowRuntimeConnectController",
                "startFlow",
                {"flowDevName": FLOW, "arguments": json.dumps(arguments)},
            )["response"]

        def next_screen(screen: dict, action: str, fields: dict) -> dict:
            request = {
                "action": action,
                "serializedState": screen["serializedEncodedState"],
                "fields": [
                    {"field": name, "value": value, "isVisible": True}
                    for name, value in fields.items()
                ],
            }
            return call(
                "FlowRuntimeConnectController", "navigateFlow", {"request": request}
            )["response"]

        # A number finds more than a street does: the lists spell some streets differently
        first_part = wanted.split(",")[0].strip()
        number = re.match(r"\d+[A-Za-z]?\b", first_part)
        found = call(
            "LookupController",
            "lookup",
            {
                "objectApiName": "Case",
                "fieldApiName": "Property__c",
                "targetApiName": "Property__c",
                "searchType": "TypeAhead",
                "q": f"{number.group(0) if number else first_part}, {user_postcode}",
                "pageParam": 1,
                "pageSize": 100,
                "body": {"sourceRecord": {"apiName": "Case", "fields": {"Id": None}}},
            },
        )
        address = select_property(
            found["lookupResults"]["Property__c"]["records"], wanted, user_postcode
        )

        # Choosing the address gives its UPRN, and the flow restarts with that
        screen = next_screen(
            start_flow(vClientCode=CLIENT_CODE),
            "NEXT",
            {
                "Property.recordId": address["id"],
                "Property.recordIds": [address["id"]],
                "Property.recordName": address["fields"]["Name"]["value"],
            },
        )
        uprn = next(
            (
                variable["value"]["UPRNString__c"]
                for variable in screen["outputVariables"] or []
                if variable["name"] == "vProperty" and variable["value"]
            ),
            None,
        )
        if not uprn:
            raise ValueError("The form did not accept the address")

        screen = start_flow(vClientCode=CLIENT_CODE, vUPRN=uprn)
        for _ in range(5):
            if screen["interviewStatus"] != "NEEDS_COMMIT":
                break
            screen = next_screen(screen, "CONTINUE_AFTER_COMMIT", {})

        rows = [
            (row.get("col1"), row.get("col2"))
            for field in screen["fields"] or []
            for entry in field["inputs"] or []
            if entry["name"] == "dataJson" and entry["value"]
            for row in json.loads(entry["value"])
        ]
        # Rows are a container and a day such as "Today" or "Mon, 4 January"
        return build_bins([(name, day) for name, day in rows if name and day])
