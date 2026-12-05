from bs4 import BeautifulSoup
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


# Harrogate is now part of North Yorkshire Council. The old
# secure.harrogate.gov.uk page has been retired, so scrape the replacement
# bin-calendar page instead.
class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)

        data = {"bins": []}

        headers = {
            "accept": "application/json",
            "accept-language": "en-GB,en;q=0.9",
            "cache-control": "no-cache",
            "user-agent": "Mozilla/5.0",
        }

        url = (
            "https://www.northyorks.gov.uk"
            f"/bin-calendar/Harrogate/results/{user_uprn}/ajax"
        )

        response = requests.get(url, headers=headers)
        response.raise_for_status()

        # The page is rendered client-side. Drupal's AJAX endpoint returns a
        # list of commands, and the schedule is the "insert" command that
        # replaces #init-results-container.
        html = None
        for command in response.json():
            if (
                command.get("command") == "insert"
                and command.get("selector") == "#init-results-container"
            ):
                html = command.get("data")
                break

        if not html:
            raise ValueError(
                f"Could not find bin collection data for UPRN {user_uprn}"
            )

        soup = BeautifulSoup(html, features="html.parser")

        collections = []

        table = soup.find("table")
        if table is None:
            raise ValueError(
                f"Could not find bin collection table for UPRN {user_uprn}"
            )

        for row in table.find_all("tr"):
            cells = row.find_all("td")
            if len(cells) < 3:
                continue

            collection_date = cells[0].get_text(strip=True)

            try:
                next_collection = datetime.strptime(collection_date, "%d %B %Y")
            except ValueError as exc:
                raise ValueError(
                    f"Unexpected collection date {collection_date!r} for UPRN {user_uprn}"
                ) from exc

            # A row can list more than one service in its bin-type cell.
            for bin_type in cells[2].stripped_strings:
                collections.append((bin_type, next_collection))

        # The new site calls the refuse service "Household waste". Keep the
        # historical label so existing consumers keep stable bin type names.
        label_overrides = {"Household waste": "Refuse"}

        # Sort the bins by collection date
        ordered_data = sorted(collections, key=lambda x: x[1])

        for bin_type, next_collection in ordered_data:
            data["bins"].append(
                {
                    "type": label_overrides.get(bin_type, bin_type),
                    "collectionDate": next_collection.strftime(date_format),
                }
            )

        return data
