"""Adding an entry and changing its details, through the screens a user sees."""

import asyncio
from unittest.mock import patch

import pytest
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    SOURCE_USER,
    ConfigEntryState,
)
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import issue_registry as ir

from custom_components.uk_bin_collection import build_ukbcd_args
from custom_components.uk_bin_collection.check_details import (
    NothingFound,
    async_find_bins,
)
from custom_components.uk_bin_collection.const import DOMAIN

from .home_assistant import ENTRY_ID, add_entry, refresh, state_of

BIN = "Blue recycling bin"
COUNCILS = {
    "NewCouncil": {"wiki_name": "New", "postcode": "x", "wiki_note": "Use a postcode."},
    "ParkCouncil": {
        "wiki_name": "Park",
        "original_parser": "SharedParser",
        "uprn": "x",
        "url": "https://park.test",
        "skip_get_url": True,
    },
    "RushmoorCouncil": {"wiki_name": "Rushmoor", "uprn": "x"},
    "ShownUrlCouncil": {
        "wiki_name": "Shown URL",
        "url": "https://sample.test",
        "skip_get_url": True,
        "custom_component_show_url_field": True,
    },
}


@pytest.fixture(autouse=True)
def council_list():
    """The published list of councils, which a test can change."""
    with (
        patch(
            "custom_components.uk_bin_collection.config_flow.async_fetch_councils",
            return_value=COUNCILS,
        ) as fetch,
        patch(
            "custom_components.uk_bin_collection.household.async_fetch_councils",
            return_value={},
        ),
    ):
        yield fetch


async def start(hass, source, *answers, **context):
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": source, **context}
    )
    return await answer(hass, flow, *answers)


async def add(hass, council, *answers):
    first = {"name": "Home", "council": council}
    return await start(hass, SOURCE_USER, first, *answers)


async def reconfigure(hass, *answers):
    return await start(hass, SOURCE_RECONFIGURE, *answers, entry_id=ENTRY_ID)


async def answer(hass, result, *answers):
    """Give the answers in turn, waiting for the council whenever it is asked."""
    flows = hass.config_entries.flow
    for user_input in answers:
        if isinstance(user_input, str):
            user_input = {"next_step_id": user_input}
        result = await flows.async_configure(result["flow_id"], user_input)
        if result["type"] is FlowResultType.SHOW_PROGRESS:
            await hass.async_block_till_done()
            result = await flows.async_configure(result["flow_id"])
    await hass.async_block_till_done()
    return result


def suggested(form) -> dict:
    return {
        str(key): key.description["suggested_value"]
        for key in form["data_schema"].schema
        if key.description
    }


# --- Adding


async def test_the_bins_are_shown_before_anything_is_saved(real_hass, council):
    council.lists_dates([(BIN, 10), (BIN, 3), ("Green bin", 5)])
    result = await add(real_hass, "Park", {"uprn": "1"})
    assert result["step_id"] == "found"
    assert result["description_placeholders"]["bins"] == (
        f"- **{BIN}**: 31/12/2026\n- **Green bin**: 02/01/2027"
    )
    assert real_hass.config_entries.async_entries(DOMAIN) == []

    result = await answer(real_hass, result, "save")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    (entry,) = real_hass.config_entries.async_entries(DOMAIN)
    assert entry.state is ConfigEntryState.LOADED
    assert build_ukbcd_args(entry.data)[:2] == ["SharedParser", "https://park.test"]
    assert state_of(real_hass, "sensor.home_blue_recycling_bin") == "In 3 days"


async def test_details_can_be_corrected_without_starting_again(real_hass, council):
    council.goes_down()
    result = await add(real_hass, "Park", {"uprn": "wrong"})
    assert result["step_id"] == "not_found"
    assert result["description_placeholders"] == {"problem": "council site is down"}

    form = await answer(real_hass, result, "edit_details")
    assert form["step_id"] == "council"
    assert suggested(form)["uprn"] == "wrong"

    council.lists(**{BIN: 3})
    result = await answer(real_hass, form, {"uprn": "right"})
    assert result["step_id"] == "found"
    result = await answer(real_hass, result, "save")
    assert result["data"]["uprn"] == "right"


async def test_an_entry_can_be_saved_while_the_council_is_down(real_hass, council):
    council.goes_down()
    result = await add(real_hass, "Park", {"uprn": "1"}, "save")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    (entry,) = real_hass.config_entries.async_entries(DOMAIN)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_the_form_shows_the_councils_own_help(real_hass, council):
    form = await add(real_hass, "New")
    assert form["description_placeholders"]["help"] == "Use a postcode."
    form = await add(real_hass, "Rushmoor")
    assert "/wiki/Councils" in form["description_placeholders"]["help"]


async def test_an_address_the_user_types_is_not_replaced_by_the_sample(
    real_hass, council
):
    council.lists(**{BIN: 3})
    result = await add(real_hass, "Shown URL", {"url": "https://mine.test"}, "save")
    assert result["data"]["url"] == "https://mine.test"


async def test_a_name_can_only_be_used_once(real_hass, council):
    council.lists(**{BIN: 3})
    await add_entry(real_hass)
    result = await add(real_hass, "New")
    assert result["errors"] == {"base": "duplicate_entry"}


async def test_closing_the_window_stops_the_check(real_hass, council):
    async def never(*_):
        await asyncio.Event().wait()

    with patch(
        "custom_components.uk_bin_collection.check_details.async_find_bins",
        side_effect=never,
    ):
        form = await add(real_hass, "Park")
        flows = real_hass.config_entries.flow
        result = await flows.async_configure(form["flow_id"], {"uprn": "1"})
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        # Looking again while it is still going shows the same progress.
        result = await flows.async_configure(form["flow_id"])
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        flows.async_abort(form["flow_id"])
        await real_hass.async_block_till_done()
    assert real_hass.config_entries.async_entries(DOMAIN) == []


# --- What the check says


async def find(hass, timeout=60):
    return await async_find_bins(hass, ["AnyCouncil", "url"], timeout)


async def test_a_council_with_no_dates_is_not_a_success(real_hass, council):
    council.lists(**{BIN: -3})
    with pytest.raises(NothingFound, match="listed no upcoming collections"):
        await find(real_hass)


async def test_a_council_that_does_not_answer(real_hass, council):
    with patch(
        "custom_components.uk_bin_collection.check_details.asyncio.wait_for",
        side_effect=TimeoutError,
    ):
        with pytest.raises(NothingFound, match="No answer within 30 seconds"):
            await find(real_hass, timeout=30)


@pytest.mark.parametrize(
    "error, shown",
    [
        (ValueError("Bad\n  UPRN"), "Bad UPRN"),
        (KeyError(), "KeyError"),
        (ValueError("x" * 999), "x" * 300),
    ],
)
async def test_the_scrapers_reason_is_kept_short(real_hass, council, error, shown):
    council.error = error
    with pytest.raises(NothingFound) as raised:
        await find(real_hass)
    assert str(raised.value) == shown


# --- Reconfiguring


@pytest.fixture
async def home(real_hass, council):
    council.lists(**{BIN: 3})
    return await add_entry(
        real_hass,
        data={"original_parser": "OldParser", "number": "7", "timeout": 90},
        options={"keep_known_dates": True},
    )


async def test_a_new_uprn_is_checked_first(real_hass, home):
    result = await reconfigure(
        real_hass, {"name": "Home", "council": "Rushmoor", "uprn": "2"}
    )
    assert result["step_id"] == "found"
    assert home.data["uprn"] == "1"

    result = await answer(real_hass, result, "save")
    assert result["reason"] == "reconfigure_successful"
    assert home.data["uprn"] == "2"
    assert home.data["timeout"] == 90
    assert dict(home.options) == {"keep_known_dates": True}
    assert home.state is ConfigEntryState.LOADED


async def test_a_new_name_needs_no_check(real_hass, home):
    result = await reconfigure(real_hass, {"name": "Mum", "council": "Rushmoor"})
    assert result["reason"] == "reconfigure_successful"
    assert home.title == "Mum"


async def test_reconfiguring_keeps_what_the_form_does_not_show(real_hass, council):
    council.lists(**{BIN: 3})
    mine = {"council": "ShownUrlCouncil", "url": "https://mine.test", "usrn": "8"}
    entry = await add_entry(real_hass, data=mine)
    result = await reconfigure(real_hass, {"name": "Home", "council": "Shown URL"})
    assert result["reason"] == "reconfigure_successful"
    assert mine.items() <= entry.data.items()


async def test_reconfiguring_removes_another_councils_scraper(real_hass, home):
    """Left behind by changing council before that was handled."""
    await reconfigure(real_hass, {"name": "Home", "council": "Rushmoor"})
    assert "original_parser" not in home.data


async def test_changing_council_leaves_nothing_of_the_old_one(real_hass, home, council):
    form = await reconfigure(real_hass, {"name": "Home", "council": "New"})
    assert form["step_id"] == "council"
    assert suggested(form)["postcode"] == "GU14 7JU"
    assert suggested(form)["timeout"] == 90

    council.lists(**{"Grey bin": 4})
    details = {"url": "https://new.test", "postcode": "AB1 2CD", "timeout": 90}
    await answer(real_hass, form, details, "save")
    assert home.data == {
        "name": "Home",
        "council": "NewCouncil",
        "url": "https://new.test",
        "postcode": "AB1 2CD",
        "timeout": 90,
        "update_interval": 12,
        "auto_refresh_enabled": True,
        "icon_color_mapping": "",
    }
    assert state_of(real_hass, "sensor.home_grey_bin") == "In 4 days"
    # The new council's bins are not the old one's under new names.
    await refresh(real_hass)
    assert state_of(real_hass, "binary_sensor.home_bins_action_needed") == "off"
    assert not [key for key in ir.async_get(real_hass).issues if key[0] == DOMAIN]


async def test_moving_to_a_council_that_shares_a_scraper(real_hass, home):
    form = await reconfigure(real_hass, {"name": "Home", "council": "Park"})
    await answer(real_hass, form, {"uprn": "5"}, "save")
    assert build_ukbcd_args(home.data)[:2] == ["SharedParser", "https://park.test"]


async def test_giving_up_a_reconfigure_changes_nothing(real_hass, home, council):
    before = dict(home.data)
    council.goes_down()
    answers = {"name": "Home", "council": "Rushmoor", "uprn": "wrong"}
    result = await reconfigure(real_hass, answers)
    assert result["step_id"] == "not_found"
    real_hass.config_entries.flow.async_abort(result["flow_id"])
    assert dict(home.data) == before


async def test_reconfigure_needs_the_list_of_councils(real_hass, home, council_list):
    council_list.return_value = {}
    result = await reconfigure(real_hass)
    assert result["reason"] == "councils_unavailable"


async def test_a_council_no_longer_offered_must_be_chosen_again(
    real_hass, home, council_list
):
    council_list.return_value = {"NewCouncil": COUNCILS["NewCouncil"]}
    form = await reconfigure(real_hass)
    assert form["step_id"] == "reconfigure_confirm"
    form = await answer(real_hass, form, {"name": "Home", "council": "New"})
    assert form["step_id"] == "council"
