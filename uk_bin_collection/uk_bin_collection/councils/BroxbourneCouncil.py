import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

PAGE_URL = "https://www.broxbourne.gov.uk/bin-collection-date"
FORM_URL = "https://www.broxbourne.gov.uk/xfp/form/205"


def read_form(response):
    """The council's form on a page, and the values its next step needs."""
    response.raise_for_status()
    form = BeautifulSoup(response.text, "html.parser").select_one(
        "form.form--form-builder"
    )
    if not form:
        raise ValueError("Broxbourne's bin collection form is not on the page")
    fields = {i["name"]: i.get("value", "") for i in form.select("input[name]")}
    return form, fields


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        user_postcode = kwargs.get("postcode")
        check_uprn(user_uprn)
        check_postcode(user_postcode)

        session = requests.Session()
        session.headers["User-Agent"] = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
        )

        def submit(fields):
            # The form is multipart/form-data
            files = {name: (None, value) for name, value in fields.items()}
            return read_form(session.post(FORM_URL, files=files, timeout=30))

        form, fields = read_form(session.get(PAGE_URL, timeout=30))
        postcode_input = form.select_one("input[autocomplete=postal-code]")
        lookup_button = form.select_one("button[name=callback]")
        if not postcode_input or not lookup_button:
            raise ValueError("Broxbourne's address search is not on the page")
        fields[postcode_input["name"]] = user_postcode
        fields["callback"] = lookup_button["value"]

        form, fields = submit(fields)
        select = form.select_one("select[name]")
        options = select.select("option") if select else []
        # With nothing found, the list holds only "My address was not found"
        uprns = [
            option.get("value")
            for option in options
            if option.get("value") and "not found" not in option.get_text().lower()
        ]
        if not uprns:
            raise ValueError(
                f"Broxbourne's address lookup returned no addresses for postcode "
                f"{user_postcode}. If the postcode is right, its own search is currently "
                f"broken, so try again later."
            )
        if str(user_uprn) not in uprns:
            raise ValueError(
                f"No address with UPRN {user_uprn} in the list for {user_postcode}"
            )
        fields[select["name"]] = str(user_uprn)
        fields["next"] = "Next"

        form, _ = submit(fields)
        bindata = {"bins": []}
        for row in form.select("table tr")[1:]:
            columns = [td.get_text(strip=True) for td in row.find_all("td")]
            if len(columns) >= 2 and has_numbers(columns[0]):
                # "Mon 11 Jan". Parsed in a leap year, so that 29 February works
                day = datetime.strptime(f"{columns[0]} 2000", "%a %d %b %Y")
                bindata["bins"].append(
                    {
                        "type": columns[1],
                        "collectionDate": get_nearest_occurrence_from_day_month(
                            day
                        ).strftime(date_format),
                    }
                )

        if not bindata["bins"]:
            raise ValueError("Broxbourne listed no bin collections for this address")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )
        return bindata
