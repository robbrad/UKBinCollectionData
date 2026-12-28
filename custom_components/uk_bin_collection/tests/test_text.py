"""Every screen and notice needs its words, or users see a blank or a code."""

import json
import pathlib
import re

import pytest

from custom_components.uk_bin_collection import household
from custom_components.uk_bin_collection.config_flow import UkBinCollectionConfigFlow
from custom_components.uk_bin_collection.options_flow import BinOptionsFlow
from custom_components.uk_bin_collection.repairs import NewBinNameFlow

FOLDER = pathlib.Path(household.__file__).parent
TEXT = json.loads((FOLDER / "strings.json").read_text())


def steps_of(flow) -> set[str]:
    """The flow's own steps, without those that come with Home Assistant."""
    prefix = "async_step_"
    return {
        name[len(prefix) :]
        for name in dir(flow)
        if name.startswith(prefix)
        and not getattr(flow, name).__module__.startswith("homeassistant.")
    }


def test_english_matches_the_source_text():
    assert json.loads((FOLDER / "translations" / "en.json").read_text()) == TEXT


def test_every_step_has_text():
    # These lead to another step or finish at once.
    no_screen = {"import", "reconfigure", "edit_details", "save"}
    setup_steps = set(TEXT["config"]["step"]) | set(TEXT["config"]["progress"])
    assert steps_of(UkBinCollectionConfigFlow) - no_screen == setup_steps
    assert steps_of(BinOptionsFlow) == set(TEXT["options"]["step"])
    # "Different bin" finishes at once, so it has no screen.
    fix_steps = TEXT["issues"]["new_bin_name"]["fix_flow"]["step"]
    assert steps_of(NewBinNameFlow) - {"different_bin"} == set(fix_steps)


@pytest.mark.parametrize(
    "reason",
    [
        household.NEW_BIN_NAME,
        household.DETAILS_MISSING,
        household.COUNCIL_UNAVAILABLE,
    ],
)
def test_every_notice_has_text(reason):
    issue = TEXT["issues"][reason]
    # An issue has either a description or a fix flow, never both.
    assert issue["title"] and ("description" in issue) != ("fix_flow" in issue)


def test_no_web_addresses_in_the_text():
    """Home Assistant's validation refuses them; they are passed in instead."""
    text = json.dumps(TEXT)
    assert not re.search(r"https?://", text)


@pytest.mark.parametrize("language", ["cy", "en", "ga", "gd", "pt"])
@pytest.mark.parametrize("step", ["council", "reconfigure_confirm"])
def test_every_language_shows_the_councils_help(language, step):
    """Home Assistant drops a translation that lacks one of the placeholders."""
    text = json.loads((FOLDER / "translations" / f"{language}.json").read_text())
    assert "{help}" in text["config"]["step"][step]["description"]
