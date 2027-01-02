import json
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

START_URL = (
    "https://service.croydon.gov.uk/wasteservices/w/webpage/bin-day-enter-address"
)


def select_address(items: list, wanted: str) -> dict:
    """Pick the address starting with `wanted`, or a flat of the building it names.

    The council lists a building split into flats only as "Flat 1, 25 High Street" and
    so on. Its flats share their collections, so for "25" any of them will do, but only
    if all the matches are in one building.
    """

    def text(item: dict) -> str:
        return item["dropdown_display_field"]

    if not matching_addresses(items, wanted, text):
        flats = {}
        for item in items:
            _, _, building = text(item).partition(",")
            # The last two parts are the town and the postcode
            parts = building.split(",")[:-2]
            if any(matching_addresses([part], wanted) for part in parts):
                flats.setdefault(" ".join(building.split()), item)
        if len(flats) == 1:
            return next(iter(flats.values()))
    return select_unique_address(items, wanted, text)


class CouncilClass(AbstractGetBinDataClass):
    """Croydon: the calls its Netcall Liberty Create bin day form makes."""

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        check_paon(user_paon)

        session = requests.Session()
        session.headers["User-Agent"] = get_scraper_user_agent()

        response = session.get(START_URL, timeout=30)
        response.raise_for_status()
        token = re.search(r"var CSRF = '([0-9a-f]+)'", response.text)
        if not token:
            raise ValueError("The bin day page did not give a form token")
        # Without this header the site answers with the empty page shell
        session.headers["X-Requested-With"] = "XMLHttpRequest"

        def send(url: str, fields: dict) -> dict:
            reply = session.post(
                url, data={**fields, "form_check_ajax": token.group(1)}, timeout=30
            )
            reply.raise_for_status()
            return reply.json()

        load_page = {"_dummy": "1", "_update_page_content_request": "1"}
        content = send(START_URL, load_page)["data"]
        form = BeautifulSoup(content, "html.parser").select_one(
            "form:has(.relation_selector_wrapper)"
        )
        if not form:
            raise ValueError("The address form was not found on the bin day page")
        form_url = urljoin(START_URL, form["data-ajax_url"])
        address_field = form.select_one(".relation_selector_wrapper")[
            "data-fragment_id"
        ]
        # Names look like payload[page][group][cell][formtable][key][field]
        next_button = form.select_one("input[type=submit][value=Next]")["name"]
        prefix, next_field = next_button.rstrip("]").rsplit("[", 1)
        checkboxes = {
            box["name"]: box["value"] for box in form.select("input[type=checkbox]")
        }

        found = send(
            f"{form_url}&widget_action=fragment_action",
            {
                "code_action": "search",
                "code_params": json.dumps(
                    {"search_item": user_postcode, "is_ss": True}
                ),
                "fragment_action": "handle_event",
                "fragment_id": address_field,
                "fragment_collection_class": "formtable",
                "fragment_collection_editable_values": json.dumps(
                    {
                        name.rstrip("]").rsplit("[", 1)[1]: value
                        for name, value in checkboxes.items()
                    }
                ),
                "action_cell_id": re.findall(r"\[(\w+)\]", prefix)[2],
                "action_page_id": form.select_one("input[name=submitted_page_id]")[
                    "value"
                ],
            },
        )
        address = select_address(found["response"]["items"], user_paon)

        hidden = {
            field["name"]: field["value"]
            for field in form.select("input[type=hidden]")
        }
        result = send(
            form_url,
            {
                **hidden,
                **checkboxes,
                f"{prefix}[{address_field}]": address["id"],
                next_button: "Next",
                "submit_fragment_id": next_field,
                "_update_page_content_request": "1",
            },
        )
        if not result.get("redirect_url"):
            raise ValueError("The bin day form did not accept the address")

        content = send(urljoin(START_URL, result["redirect_url"]), load_page)["data"]
        soup = BeautifulSoup(content, "html.parser")

        bins = []
        for section in soup.select("div.listing_template_record"):
            bin_type = section.find("h2")
            next_date = section.find("span", {"class": "value-as-text"})
            if not bin_type or not next_date:
                continue
            # e.g. "Sunday 1 June 2025"
            day = re.fullmatch(
                r"\w+ (\d{1,2} \w+ \d{4})", next_date.get_text(strip=True)
            )
            if day:
                bins.append(
                    {
                        "type": bin_type.get_text(strip=True),
                        "collectionDate": datetime.strptime(
                            day.group(1), "%d %B %Y"
                        ).strftime(date_format),
                    }
                )

        if not bins:
            raise ValueError("No collection dates found for this address")
        bins.sort(key=lambda x: datetime.strptime(x["collectionDate"], date_format))
        return {"bins": bins}
