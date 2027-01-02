import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

PAGE_URL = "https://www.sthelens.gov.uk/article/3473/Check-your-collection-dates"
FORM = "RESIDENTCOLLECTIONDATES"


def read_form(response):
    """The council's form on a page, and the values its next step needs."""
    response.raise_for_status()
    form = BeautifulSoup(response.text, "html.parser").find("form", id=f"{FORM}_FORM")
    if not form:
        raise ValueError("St Helens' collection dates form is not on the page")
    fields = {
        i["name"]: i.get("value", "") for i in form.select("input[type=hidden][name]")
    }
    fields[f"{FORM}_VARIABLES"] = "e30="  # {} in base64
    return form, fields


class CouncilClass(AbstractGetBinDataClass):
    """
    St Helens' collection dates are a GOSS iCM form in three steps: postcode, address
    and the calendar.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        user_postcode = kwargs.get("postcode")
        check_paon(user_paon)
        check_postcode(user_postcode)

        session = requests.Session()
        session.headers["User-Agent"] = (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
        )

        form, fields = read_form(session.get(PAGE_URL, timeout=30))
        fields[f"{FORM}_PAGE1_POSTCODE"] = user_postcode
        fields[f"{FORM}_FORMACTION_NEXT"] = f"{FORM}_PAGE1_FINDADDRESS"

        form, fields = read_form(session.post(form["action"], data=fields, timeout=30))
        addresses = [
            (option["value"], option.get_text(strip=True))
            for option in form.select(f"select#{FORM}_PAGE1_ADDRESS option[value]")
            if option["value"]
        ]
        address_id, _ = select_unique_address(addresses, user_paon, lambda a: a[1])
        fields[f"{FORM}_PAGE1_ADDRESS"] = address_id
        fields[f"{FORM}_FORMACTION_NEXT"] = f"{FORM}_PAGE1_ADDRESSNEXT"

        form, _ = read_form(session.post(form["action"], data=fields, timeout=30))
        data = {"bins": []}
        current_month = ""
        for row in form.select("tr"):
            # A row with only the month, then a row per day
            if row.find("th"):
                current_month = row.find("th").get_text(strip=True)
                continue
            columns = row.find_all("td")
            if len(columns) < 4:
                continue
            date = datetime.strptime(
                f"{columns[0].get_text(strip=True)} {current_month}", "%d %B %Y"
            )
            for bin_type in columns[3].get_text(strip=True).split(" & "):
                data["bins"].append(
                    {"type": bin_type, "collectionDate": date.strftime(date_format)}
                )

        if not data["bins"]:
            raise ValueError("St Helens listed no bin collections for this address")
        return data
