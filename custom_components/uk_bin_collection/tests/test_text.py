"""Every screen and notice needs its words, or users see a blank or a code."""

import json
import pathlib
import re

import pytest

from custom_components.uk_bin_collection import household
from custom_components.uk_bin_collection.options_flow import BinOptionsFlow
from custom_components.uk_bin_collection.repairs import NewBinNameFlow

FOLDER = pathlib.Path(household.__file__).parent
TEXT = json.loads((FOLDER / "strings.json").read_text())


def steps_of(flow) -> set[str]:
    prefix = "async_step_"
    named = {name[len(prefix) :] for name in dir(flow) if name.startswith(prefix)}
    # Home Assistant's own steps, which these flows do not use.
    return named - {"ignore", "user"}


def test_english_matches_the_source_text():
    assert json.loads((FOLDER / "translations" / "en.json").read_text()) == TEXT


def test_every_step_has_text():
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
    new = json.dumps([TEXT["options"], TEXT["issues"]])
    assert not re.search(r"https?://", new)
