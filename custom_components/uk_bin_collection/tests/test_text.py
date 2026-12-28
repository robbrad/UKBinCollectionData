"""Every screen and notice needs its words, or users see a blank or a code."""

import json
import pathlib
import re

import pytest

from custom_components.uk_bin_collection import household
from custom_components.uk_bin_collection.config_flow import UkBinCollectionConfigFlow
from custom_components.uk_bin_collection.councils import COUNCIL_DETAILS
from custom_components.uk_bin_collection.options_flow import (
    BIN_COLOURS,
    BinOptionsFlow,
)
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


def test_every_colour_has_a_name():
    assert list(TEXT["selector"]["bin_colour"]["options"]) == BIN_COLOURS


def test_no_web_addresses_in_the_text():
    """Home Assistant's validation refuses them; they are passed in instead."""
    text = json.dumps(TEXT)
    assert not re.search(r"https?://", text)


def flat(text: dict, path: str = "") -> dict[str, str]:
    """Every piece of text by its path, such as `config/step/user/title`."""
    found = {}
    for key, value in text.items():
        if isinstance(value, dict):
            found |= flat(value, f"{path}{key}/")
        else:
            found[path + key] = value
    return found


@pytest.mark.parametrize("language", ["cy", "ga", "gd", "pt"])
def test_every_language_is_complete(language):
    text = json.loads((FOLDER / "translations" / f"{language}.json").read_text())
    theirs, english = flat(text), flat(TEXT)
    assert theirs.keys() == english.keys()

    def placeholders(value):
        return set(re.findall(r"{\w+}", value))

    # Home Assistant drops a translation whose placeholders differ from English.
    for path, value in english.items():
        assert placeholders(theirs[path]) == placeholders(value), path


def all_forms():
    steps = TEXT["config"]["step"] | {
        f"options {name}": step for name, step in TEXT["options"]["step"].items()
    }
    return {name: step for name, step in steps.items() if "data" in step}


@pytest.mark.parametrize("name, form", all_forms().items())
def test_help_is_only_for_fields_that_exist(name, form):
    assert form.get("data_description", {}).keys() <= form["data"].keys()


async def test_every_setup_field_has_a_label():
    """A field without one is shown by its code name, such as `web_driver`."""
    everything = {"wiki_name": "Any", "web_driver": "", "usrn": "", "url": ""}
    everything |= dict.fromkeys(COUNCIL_DETAILS.values(), "")
    flow = UkBinCollectionConfigFlow()
    flow.councils_data = {"AnyCouncil": everything}
    flow.council_options = ["Any"]
    labels = {step: set(form["data"]) for step, form in all_forms().items()}

    details = (await flow.get_council_schema("AnyCouncil")).schema
    assert {str(field) for field in details} <= labels["council"]
    stored = dict.fromkeys(map(str, details), "1")
    reconfigure = flow.build_reconfigure_schema(stored, "Any", everything).schema
    assert {str(field) for field in reconfigure} <= labels["reconfigure_confirm"]
