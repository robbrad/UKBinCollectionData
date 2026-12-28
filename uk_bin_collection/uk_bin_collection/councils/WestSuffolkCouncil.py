import itertools

from bs4 import BeautifulSoup, Tag
from dateutil.parser import parse as date_parse

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


class CouncilClass(AbstractGetBinDataClass):

    def parse_data(self, page: str, **kwargs) -> dict:
        data = {"bins": []}
        user_uprn = kwargs.get("uprn")

        api_url = f"https://maps.westsuffolk.gov.uk/MyWestSuffolk.aspx?action=SetAddress&UniqueId={user_uprn}"

        # West Suffolk's IIS now returns 404 to requests without a User-Agent,
        # so send a realistic browser UA to get a valid response.
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(api_url, headers=headers, timeout=30)

        soup = BeautifulSoup(response.text, features="html.parser")
        soup.prettify()

        def panel_search(cur_tag: Tag):
            """
            Helper function to find the correct tag
            """
            if cur_tag.name != "div":
                return False

            tag_class = cur_tag.attrs.get("class", None)
            if tag_class is None:
                return False

            # The header was renamed from "Bin collection days" to
            # "Bin collection days current"; match as a substring so the
            # scraper survives either label.
            parent_has_header = cur_tag.parent.find_all(
                "h4", string=lambda s: s and "Bin collection days" in s
            )
            if len(parent_has_header) < 1:
                return False

            return "atPanelData" in tag_class

        collection_tag = soup.body.find_all(panel_search)

        # Parse the resultant div
        for tag in collection_tag:
            text_list = list(tag.stripped_strings)

            # Filter out any empty strings or whitespace-only entries
            text_list = [text.strip() for text in text_list if text.strip()]

            # Check if we have an even number of elements
            if len(text_list) % 2 != 0:
                # If odd number, log warning and skip the last element
                # This handles cases where there's extra text or a missing date
                text_list = text_list[:-1]

            # Create and parse the list as tuples of name:date
            for bin_name, collection_date in itertools.batched(text_list, 2):
                try:
                    # Clean-up the bin_name
                    bin_name_clean = (
                        bin_name.strip()
                        .replace("\r", "")
                        .replace("\n", "")
                        .replace(":", "")
                    )
                    bin_name_clean = re.sub(" +", " ", bin_name_clean)

                    # Get the bin colour
                    bin_colour = "".join(re.findall(r"^(.*) ", bin_name_clean))

                    # Parse the date
                    next_collection = date_parse(collection_date)
                    next_collection = get_nearest_occurrence_from_day_month(
                        next_collection
                    )

                    dict_data = {
                        "type": bin_name_clean,
                        "collectionDate": next_collection.strftime(date_format),
                    }

                    data["bins"].append(dict_data)

                except Exception as ex:
                    raise ValueError(f"Error parsing bin data: {ex}")

        return data
