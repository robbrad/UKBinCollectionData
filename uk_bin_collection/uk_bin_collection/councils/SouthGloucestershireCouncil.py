from datetime import timedelta

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


def format_bin_data(key: str, date: datetime):
    formatted_date = date.strftime(date_format)
    servicename = key.get("hso_servicename")
    if not servicename:
        return None
    if re.match(r"^Recycl", servicename) is not None:
        return [ ("Recycling", formatted_date) ]
    elif re.match(r"^Refuse", servicename) is not None:
        return [("General Waste (Black Bin)", formatted_date)]
    elif re.match(r"^Garden", servicename) is not None:
        return [("Garden Waste (Green Bin)", formatted_date)]
    elif re.match(r"^Food", servicename) is not None:
        return [("Food Waste", formatted_date)]
    elif re.match(r"^AHP", servicename) is not None:
        # Absorbent hygiene products (nappies, incontinence products): purple sacks
        return [("Absorbent Hygiene Products (Purple Sacks)", formatted_date)]
    else:
        # Any other service the council has dated (e.g. a new or subscription service):
        # keep it under the council's own name rather than silently dropping it.
        return [(servicename, formatted_date)]


class CouncilClass(AbstractGetBinDataClass):
    def parse_data(self, page: str, **kwargs) -> dict:
        """
        Parse waste collection data for the given UPRN and return upcoming bin collections within the next eight weeks.
        
        Parameters:
            page (str): Raw page content (unused by this implementation; included for signature compatibility).
            uprn (str, keyword): Unique Property Reference Number used to query the South Gloucestershire collection API.
        
        Returns:
            dict: A mapping with a "bins" key containing a list of collection entries. Each entry is a dict with:
                - "type" (str): Human-friendly bin type (e.g., "Recycling", "General Waste (Black Bin)").
                - "collectionDate" (str): Formatted collection date string.
        
        Raises:
            ValueError: If the API returns no collection data for the provided UPRN.
        """
        uprn = kwargs.get("uprn")
        check_uprn(uprn)

        api_url = (
            f"https://api.southglos.gov.uk/wastecomp/GetCollectionDetails"
            f"?uprn={uprn}"
        )

        headers = {"content-type": "application/json"}

        response = requests.get(api_url, headers=headers)

        json_response = response.json()
        if not json_response:
            raise ValueError("No collection data found for provided UPRN.")

        collection_data = json_response.get('value')

        today = datetime.today()
        eight_weeks = datetime.today() + timedelta(days=8 * 7)
        data = {"bins": []}
        collection_tuple = []
        for collection in collection_data:
            item = collection.get('hso_nextcollection')

            if not item:
                continue

            collection_date = datetime.fromisoformat(item)
            if today.date() <= collection_date.date() <= eight_weeks.date():
                bin_data = format_bin_data(collection, collection_date)
                if bin_data is not None:
                    for bin_date in bin_data:
                        collection_tuple.append(bin_date)

        ordered_data = sorted(collection_tuple, key=lambda x: x[1])

        for item in ordered_data:
            dict_data = {
                "type": item[0],
                "collectionDate": item[1],
            }
            data["bins"].append(dict_data)

        return data