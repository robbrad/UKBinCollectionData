from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import NorthYorkshire


def parse(html):
    with patch.object(NorthYorkshire, "requests") as requests:
        requests.get.return_value.json.return_value = [{"command": "x"}, {"data": html}]
        return NorthYorkshire.CouncilClass().parse_data("", uprn="10093091235")


def test_reads_the_collections():
    row = "<tr><td>7 January 2027</td><td>Thursday</td><td><i></i> Glass</td></tr>"
    html = f'<div id="upcoming-collection"><table><tbody>{row}</tbody></table></div>'
    assert parse(html) == {"bins": [{"type": "Glass", "collectionDate": "07/01/2027"}]}


def test_a_failed_lookup_passes_on_the_councils_message():
    with pytest.raises(ValueError, match="We were unable to find your property"):
        parse("<div><p>We were unable to find your property.</p></div>")
