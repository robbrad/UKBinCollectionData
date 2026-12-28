import requests
from bs4 import BeautifulSoup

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
        user_postcode = kwargs.get("postcode")
        check_uprn(user_uprn)
        check_postcode(user_postcode)
        bindata = {"bins": []}

        session_uri = "https://www.oxford.gov.uk/xfp/form/142"
        URI = "https://www.oxford.gov.uk/xfp/form/142#q6ad4e3bf432c83230a0347a6eea6c805c672efeb_0"

        session = requests.Session()
        session.headers.update(
            {"User-Agent": "HomeAssistant UK Bin Collection integration"}
        )
        token_response = session.get(session_uri)
        soup = BeautifulSoup(token_response.text, "html.parser")
        token = soup.find("input", {"name": "__token"}).attrs["value"]

        form_data = {
            "__token": token,
            "page": "12",
            "locale": "en_GB",
            "q6ad4e3bf432c83230a0347a6eea6c805c672efeb_0_0": user_postcode,
            "q6ad4e3bf432c83230a0347a6eea6c805c672efeb_1_0": user_uprn,
            "next": "Next",
        }

        collection_response = session.post(URI, data=form_data)

        soup = BeautifulSoup(collection_response.text, "html.parser")
        # print(soup)

        for editor_div in soup.find_all("div", class_="editor"):
            for paragraph in editor_div.find_all("p"):
                matches = re.match(
                    r"^Your next (\w+) collections: (.*)", paragraph.text
                )
                if matches:
                    collection_type, date_string = matches.groups()
                    # The council leaves a date blank when it has none to give,
                    # e.g. "Your next garden collections:    , Friday 15 January 2027"
                    date_text = next(
                        (d.strip() for d in date_string.split(",") if d.strip()), None
                    )
                    if not date_text:
                        continue
                    try:
                        date = datetime.strptime(date_text, "%A %d %B %Y").date()
                    except ValueError:
                        date = datetime.strptime(date_text, "%A %d %b %Y").date()

                    dict_data = {
                        "type": collection_type,
                        "collectionDate": date.strftime("%d/%m/%Y"),
                    }
                    bindata["bins"].append(dict_data)

        if not bindata["bins"]:
            raise ValueError(f"No collections found for UPRN {user_uprn}")

        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x.get("collectionDate"), "%d/%m/%Y")
        )

        return bindata
