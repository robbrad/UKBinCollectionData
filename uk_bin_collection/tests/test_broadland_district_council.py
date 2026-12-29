"""Offline tests for Broadland, which is read without a browser."""

from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    BroadlandDistrictCouncil as module,
)

SEARCH_URL = module.FIND_ADDRESS_URL
SEARCH_PAGE = """<form action="/search"><input id="q" name="q"/></form>
<form method="post"><input type="text" id="Postcode" name="Postcode"/>
<input type="hidden" name="__RequestVerificationToken" value="token-1"/></form>"""
ADDRESS_PAGE = """<form action="/FindAddress/Submit" method="post">
<input type="hidden" name="Postcode" value="NR10 3FD"/>
<input type="hidden" name="__RequestVerificationToken" value="token-2"/>
<select id="UprnAddress" name="UprnAddress">
<option value="">40 addresses found</option>
<option value="id-11">11 Park View, Horsford, Norfolk, NR10 3FD</option>
<option value="id-1">1 Park View, Horsford, Norfolk, NR10 3FD</option>
</select></form>"""
COLLECTIONS_PAGE = """<div class="card-body"><h4>Your next collections</h4>
<div class="my-2"><strong>Recycling</strong><br/>Friday 8 January 2027<br/></div>
<div class="my-2"><strong>Food</strong><br/>Saturday 2 January 2027<br/></div>
<div class="my-2"><strong>Garden (if applicable)</strong><br/>Friday 22 January 2027</div>
</div>"""


def run(paon="1", pages=(ADDRESS_PAGE, COLLECTIONS_PAGE)):
    session = Mock(headers={})
    session.get.return_value = Mock(text=SEARCH_PAGE, url=SEARCH_URL)
    session.post.side_effect = [Mock(text=page, url=SEARCH_URL) for page in pages]
    with patch.object(module.requests, "Session", return_value=session):
        result = module.CouncilClass().parse_data("", postcode="NR10 3FD", paon=paon)
    return result["bins"], session


def test_collections_are_read_sorted_and_keep_their_names():
    bins, _ = run()

    assert bins == [
        {"type": "Food", "collectionDate": "02/01/2027"},
        {"type": "Recycling", "collectionDate": "08/01/2027"},
        {"type": "Garden", "collectionDate": "22/01/2027"},
    ]


def test_both_forms_are_submitted_with_their_hidden_values_and_a_timeout():
    _, session = run()

    search, address = session.post.call_args_list
    assert search.args == (SEARCH_URL,)
    assert search.kwargs["data"] == {
        "__RequestVerificationToken": "token-1",
        "Postcode": "NR10 3FD",
    }
    assert address.args == (f"{SEARCH_URL}/Submit",)
    assert address.kwargs["data"] == {
        "__RequestVerificationToken": "token-2",
        "Postcode": "NR10 3FD",
        "UprnAddress": "id-1",
    }
    assert search.kwargs["timeout"] == address.kwargs["timeout"] == 30


def test_a_full_address_is_matched():
    _, session = run(paon="11 park view, Horsford, Norfolk, NR10 3FD ")

    assert session.post.call_args.kwargs["data"]["UprnAddress"] == "id-11"


@pytest.mark.parametrize("paon", ["40", "99"])
def test_the_address_count_is_not_taken_for_an_address(paon):
    with pytest.raises(ValueError, match="Could not find a matching address"):
        run(paon=paon)


def test_an_unknown_postcode_is_a_clear_error():
    with pytest.raises(ValueError, match="no addresses for postcode"):
        run(pages=(SEARCH_PAGE,))


def test_a_page_without_collections_is_an_error():
    with pytest.raises(ValueError, match="did not show any collections"):
        run(pages=(ADDRESS_PAGE, "<h4>Something else</h4>"))


def test_being_refused_by_cloudflare_is_a_clear_error():
    session = Mock(headers={})
    session.get.return_value = Mock(status_code=403)
    with patch.object(module.requests, "Session", return_value=session):
        with pytest.raises(ValueError, match="Cloudflare"):
            module.CouncilClass().parse_data("", postcode="NR10 3FD", paon="1")
