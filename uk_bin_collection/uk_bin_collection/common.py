import calendar
import json
import os
import re
import sys
from datetime import datetime, timedelta
from enum import Enum
from importlib.metadata import PackageNotFoundError, version as _pkg_version

import pandas as pd
import requests
from dateutil.parser import parse
from requests.adapters import HTTPAdapter
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from urllib3.exceptions import MaxRetryError
from urllib3.util.retry import Retry
from webdriver_manager.chrome import ChromeDriverManager

date_format = "%d/%m/%Y"
days_of_week = {
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6,
}


class Region(Enum):
    ENG = 1
    NIR = 2
    SCT = 3
    WLS = 4


def check_postcode(postcode: str):
    """
    Checks a postcode exists and validates UK formatting against a RegEx string
        :param postcode: Postcode to parse
    """
    postcode_api_url = "https://api.postcodes.io/postcodes/"
    # Without a timeout, requests waits forever for a server that stops answering
    postcode_api_response = requests.get(f"{postcode_api_url}{postcode}", timeout=30)

    if postcode_api_response.status_code != 200:
        val_error = json.loads(postcode_api_response.text)
        raise ValueError(
            f"Exception: {val_error['error']} Status: {val_error['status']}"
        )
    return True


def check_paon(paon: str):
    """
    Checks that PAON data exists
        :param paon: PAON data to check, usually house number
        :raises ValueError: if no house number was provided
    """
    if paon is None or paon == "":
        raise ValueError("Invalid house number. Please check the provided PAON.")
    return True


def matching_addresses(options, wanted: str, label=lambda option: option) -> list:
    """The different options whose address starts with `wanted`; see select_unique_address."""

    def text(option) -> str:
        return re.sub(r"\s*,\s*|\s+", " ", str(label(option))).strip()

    wanted_text = re.sub(r"\s*,\s*|\s+", " ", str(wanted or "")).strip()
    pattern = re.compile(rf"{re.escape(wanted_text)}(?!\w)", re.IGNORECASE)
    matches = []
    for option in options:
        if option not in matches and pattern.match(text(option)):
            matches.append(option)
    return matches


def select_unique_address(options, wanted: str, label=lambda option: option):
    """
    Pick the one address a user asked for from a council's list, or raise.

    The match is anchored at the start of the address and ends on a word boundary, so
    "1" matches "1 High Street" and "1, High Street" but not "10 High Street", "1A High
    Street" or "21 High Street". Never guesses: zero matches and several matches both
    raise, listing what was found, so the user can give a fuller address.
        :param options: the council's addresses; any objects, e.g. (uprn, text) pairs
        :param wanted: house number, name, or the start of the address
        :param label: how to read an option's address text (default: the option itself)
        :return: the single matching option
        :raises ValueError: if wanted is blank, nothing matches, or more than one matches
    """
    wanted_text = re.sub(r"\s+", " ", str(wanted or "")).strip()
    if not wanted_text:
        raise ValueError("A house number or name is needed to choose an address.")

    unique = []
    for option in options:
        if option not in unique:
            unique.append(option)
    matches = matching_addresses(unique, wanted_text, label)
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ValueError(
            f"'{wanted_text}' matches {len(matches)} addresses, so give more of the address: "
            + "; ".join(str(label(option)) for option in matches[:10])
        )
    raise ValueError(
        f"No address starting with '{wanted_text}' was found. Addresses found: "
        + "; ".join(str(label(option)) for option in unique[:10])
    )


def check_uprn(uprn: str):
    """
    Checks that the UPRN exists
        :param uprn: UPRN to check
        :raises ValueError: if no UPRN was provided
    """
    if uprn is None or uprn == "":
        raise ValueError("Invalid UPRN. Please check the provided UPRN.")
    return True


def check_usrn(usrn: str):
    """
    Checks that the USRN exists
        :param usrn: USRN to check
        :raises ValueError: if no USRN was provided
    """
    if usrn is None or usrn == "":
        raise ValueError("Invalid USRN. Please check the provided USRN.")
    return True


def get_date_with_ordinal(date_number: int) -> str:
    """
    Return ordinal text on day of date
        :rtype: str
        :param date_number: Date number as an integer (e.g. 4)
        :return: Return date with ordinal suffix (e.g. 4th)
    """
    return str(date_number) + (
        "th"
        if 4 <= date_number % 100 <= 20
        else {1: "st", 2: "nd", 3: "rd"}.get(date_number % 10, "th")
    )


def has_numbers(inputString: str) -> bool:
    """

    :rtype: bool
    :param inputString: String to check for numbers
    :return: True if any numbers are found in input string
    """
    return any(char.isdigit() for char in inputString)


def remove_ordinal_indicator_from_date_string(date_string: str) -> str:
    """
    Remove the ordinal indicator from a written date as a string.
    E.g. June 12th 2022 -> June 12 2022
    :rtype: str
    """
    ord_day_pattern = re.compile(r"(?<=\d)(st|nd|rd|th)")
    return re.compile(ord_day_pattern).sub("", date_string)


def remove_bracketed_text(text: str) -> str:
    """
    Remove any text in round brackets, along with the whitespace before it.
    Councils often add notes to dates, such as "(BH)", "(*)" or "(Today)".
    E.g. Monday 28 December (BH) -> Monday 28 December
    :rtype: str
    """
    return re.sub(r"\s*\([^()]*\)", "", text).strip()


def parse_header(raw_header: str) -> dict:
    """
    Parses a header string and returns one that can be useful
            :rtype: dict
            :param raw_header: header as a string, with values to separate as pipe (|)
            :return: header in a dictionary format that can be used in requests
    """
    header = dict()
    for line in raw_header.split("|"):
        if line.startswith(":"):
            a, b = line[1:].split(":", 1)
            a = f":{a}"
        else:
            a, b = line.split(":", 1)

        header[a.strip()] = b.strip()

    return header


def is_holiday(date_to_check: datetime, region: Region = Region.ENG) -> bool:
    """
    Checks if a given date is a public holiday
        :param date_to_check: Date to check if holiday
        :param region: The UK nation to check. Defaults to ENG.
        :return: Bool - true if a holiday, false if not
    """
    # Imported here rather than at the top of the module: only one scraper needs
    # it, but every scraper imports this module, so a broken `holidays` install
    # (e.g. a half-upgraded package in a Home Assistant container, as in #2335)
    # would otherwise stop the whole integration from loading.
    import holidays

    uk_holidays = holidays.country_holidays("GB", subdiv=region.name)

    if date_to_check in uk_holidays:
        return True
    else:
        return False


def is_weekend(date_to_check: datetime) -> bool:
    """
    Checks if a given date is a weekend
    :param date_to_check: Date to check if it falls on a weekend
    :return: Bool - true if a weekend day, false if not
    """
    return True if date_to_check.date().weekday() >= 5 else False


def is_working_day(date_to_check: datetime, region: Region = Region.ENG) -> bool:
    """
    Wraps is_holiday() and is_weekend() into one function
    :param date_to_check: Date to check if holiday
    :param region: The UK nation to check. Defaults to ENG.
    :return: Bool - true if a working day (non-holiday, Mon-Fri).
    """
    return (
        False
        if is_holiday(date_to_check, region) or is_weekend(date_to_check)
        else True
    )


def get_next_working_day(date: datetime, region: Region = Region.ENG) -> datetime:
    while not is_working_day(date, region):
        date += timedelta(days=1)
    return date


def get_weekday_dates_in_period(start: datetime, day_of_week: int, amount=8) -> list:
    """
    Returns a list of dates of a given weekday from a start date for the given amount of weeks
        :param start: Start date
        :param day_of_week: Day of week number. Recommended to use calendar.DAY (Monday=0, Sunday=6)
        :param amount: Number of weeks to get dates. Defaults to 8 weeks.
        :return: List of dates where the specified weekday is in the period
    """
    return (
        pd.date_range(
            start=start, freq=f"W-{calendar.day_abbr[day_of_week]}", periods=amount
        )
        .strftime(date_format)
        .tolist()
    )


def get_dates_every_x_days(start: datetime, step: int, amount: int = 8) -> list:
    """
    Returns a list of dates for `X` days from start date. For example, calling `get_stepped_dates_in_period(s, 21, 4)` would
    return `4` dates every `21` days from the start date `s`
        :param start: Date to start from
        :param step: X amount of days
        :param amount: Number of dates to find
        :return: List of dates every X days from start date
        :rtype: list
    """
    return (
        pd.date_range(start=start, freq=f"{step}D", periods=amount)
        .strftime(date_format)
        .tolist()
    )


def get_dates_every_x_days_ahead(
    start: datetime, step: int, horizon_days: int = 400
) -> list:
    """
    Like `get_dates_every_x_days`, but sized so the dates reach `horizon_days` past today
    instead of a fixed count. Use this when `start` is a fixed anchor date, otherwise the
    schedule silently runs out once the anchor ages.
        :param start: Anchor date to step forward from
        :param step: X amount of days
        :param horizon_days: How far past today the last date must reach
        :return: List of dates every X days from the anchor, covering the horizon
        :rtype: list
    """
    horizon = (datetime.now() + timedelta(days=horizon_days)).date()
    days_to_horizon = (horizon - start.date()).days
    steps_to_horizon = -(-days_to_horizon // step)
    return get_dates_every_x_days(start, step, max(1, steps_to_horizon + 1))


def get_next_occurrence_from_day_month(date: datetime) -> datetime:
    current_date = datetime.now()
    # Get the current day and month as integers
    current_day = current_date.day
    current_month = current_date.month

    # Extract the target day and month from the input date
    target_day = date.day
    target_month = date.month

    # Check if the target date has already occurred this year
    if (target_month < current_month) or (
        target_month == current_month and target_day < current_day
    ):
        date = pd.to_datetime(date) + pd.DateOffset(years=1)

    return date


def get_nearest_occurrence_from_day_month(date: datetime) -> datetime:
    """
    Sets the year on a date that was published without one, picking whichever of
    last, this or next year puts it closest to today.
    """
    today = datetime.now()
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            candidates.append(date.replace(year=year))
        except ValueError:
            continue  # 29 February outside a leap year
    return min(candidates, key=lambda candidate: abs(candidate - today))


def remove_alpha_characters(input_string: str) -> str:
    return "".join(c for c in input_string if c.isdigit() or c == " ")


def update_input_json(council: str, url: str, input_file_path: str, **kwargs):
    """
    Create or update a council's entry in the input.json file.

    :param council: Name of the council.
    :param url: URL associated with the council.
    :param input_file_path: Path to the input JSON file.
    :param kwargs: Additional parameters to store (postcode, paon, uprn, usrn, web_driver, skip_get_url).
    """
    try:
        data = load_data(input_file_path)
        council_data = data.get(council, {"wiki_name": council})
        # kwargs holds every CLI flag (postcode, uprn, web_driver, ...), but a flag
        # not passed on this run still shows up here as None. Without this filter,
        # that None would overwrite the real value already saved from a previous run.
        kwargs = {k: v for k, v in kwargs.items() if v is not None}
        council_data.update({"url": url, **kwargs})
        data[council] = council_data

        save_data(input_file_path, data)
    except IOError as e:
        print(f"Error updating the JSON file: {e}")
    except json.JSONDecodeError:
        print("Failed to decode JSON, check the integrity of the input file.")


def get_scraper_user_agent(fallback_version="1.0"):
    """
    Build a polite User-Agent string of the form "uk-bin-collection/<version> (+repo url)"
    for requests-based scrapers, using the installed package's real version where
    available. Falls back to fallback_version if the package isn't installed with
    metadata (e.g. running directly from source without `pip install`/`poetry install`),
    since importlib.metadata.version() would otherwise raise in that case.
        :param fallback_version: Version string to use when package metadata isn't available
    """
    try:
        pkg_version = _pkg_version("uk_bin_collection")
    except PackageNotFoundError:
        pkg_version = fallback_version
    return f"uk-bin-collection/{pkg_version} (+https://github.com/robbrad/UKBinCollectionData)"


def build_retry_session(headers=None, retry_methods=("GET",)):
    """
    Build a requests.Session with retry/backoff configured for transient failures.
        :param headers: Optional dict of headers to set on the session
        :param retry_methods: HTTP methods the retry adapter should apply to
    """
    session = requests.Session()
    if headers:
        session.headers.update(headers)
    retry = Retry(
        total=5,
        backoff_factor=1.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=retry_methods,
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def load_data(file_path):
    if os.path.exists(file_path):
        with open(file_path, "r") as file:
            return json.load(file)
    return {}


def save_data(file_path, data):
    with open(file_path, "w") as file:
        json.dump(data, file, sort_keys=True, indent=4)


def get_next_day_of_week(day_name, date_format="%d/%m/%Y"):
    days_of_week = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    today = datetime.now()
    today_idx = today.weekday()  # Monday is 0 and Sunday is 6
    target_idx = days_of_week.index(day_name)

    days_until_target = (target_idx - today_idx) % 7
    if days_until_target == 0:
        days_until_target = 7  # Ensure it's the next instance of the day, not today if today is that day

    next_day = today + timedelta(days=days_until_target)
    return next_day.strftime(date_format)


def contains_date(string, fuzzy=False) -> bool:
    """
    Return whether the string can be interpreted as a date.

    :param string: str, string to check for date
    :param fuzzy: bool, ignore unknown tokens in string if True
    """
    try:
        parse(string, fuzzy=fuzzy)
        return True

    except ValueError:
        return False


_local_chrome_major: str = ""


def get_local_chrome_major_version() -> str:
    """
    Return the major version of the locally installed Chrome, e.g. "154", or an
    empty string if it can't be determined. Cached, since the lookup shells out
    to the OS and every council in a run would otherwise repeat it.
    """
    global _local_chrome_major
    if _local_chrome_major == "":
        try:
            from webdriver_manager.core.os_manager import (
                ChromeType,
                OperationSystemManager,
            )

            full = OperationSystemManager().get_browser_version_from_os(
                ChromeType.GOOGLE
            )
            _local_chrome_major = (full or "").split(".")[0]
        except Exception:
            _local_chrome_major = None
    return _local_chrome_major or ""


#         sys.platform prefix -> the platform token real Chrome sends there
_UA_PLATFORM_TOKENS = (
    ("win", "Windows NT 10.0; Win64; x64"),
    ("darwin", "Macintosh; Intel Mac OS X 10_15_7"),
    ("linux", "X11; Linux x86_64"),
)


def get_local_ua_platform_token() -> str:
    """
    Return the User-Agent platform token real Chrome sends on this OS, e.g.
    "Windows NT 10.0; Win64; x64", or an empty string for an OS we don't map.
    """
    for prefix, token in _UA_PLATFORM_TOKENS:
        if sys.platform.startswith(prefix):
            return token
    return ""


def align_user_agent_to_browser(
    user_agent: str, chrome_major: str, platform_token: str = ""
) -> str:
    """
    Rewrite a user agent's Chrome major version and platform token so they
    match the browser that will actually send them.

    Councils' scrapers hardcode a User-Agent string, which goes stale as Chrome
    moves on and is wrong on any OS but the author's. Cloudflare's bot
    management compares the claimed values against what the browser's own
    JavaScript reports, so announcing "Chrome/134" from a Chrome 154 binary, or
    "X11; Linux x86_64" from Windows, earns an endless "Just a moment..."
    interstitial - the exact symptom that looked like a CI-only IP block. GOSS
    iCM councils serve it on the form POST rather than the first page load,
    which made it look like a selector change instead.

        :param user_agent: The User-Agent the caller asked for
        :param chrome_major: Major version of the real browser, e.g. "154"
        :param platform_token: The real platform token, e.g. "Windows NT 10.0; Win64; x64"
        :return: The user agent realigned to the real browser
    """
    if not user_agent:
        return user_agent
    if chrome_major:
        user_agent = re.sub(
            r"\b(Chrome|Edg)/(\d+)\b",
            lambda m: f"{m.group(1)}/{chrome_major}",
            user_agent,
        )
    if platform_token:
        user_agent = re.sub(
            r"^(Mozilla/[\d.]+ )\(([^)]*)\)",
            lambda m: f"{m.group(1)}({platform_token})",
            user_agent,
        )
    return user_agent


def has_local_display() -> bool:
    """
    Whether a real (non-headless) browser window can be opened here.

    Windows and macOS always have a desktop. On Linux, a window needs an X or
    Wayland display - which on a server means something like Xvfb being set up
    and exported.
    """
    if sys.platform.startswith(("win", "darwin")):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def create_stealth_webdriver(user_agent: str = None):
    """
    Create a non-headless undetected-chromedriver browser, or None if that
    isn't possible here.

    A handful of councils front their bin-day checkers with Cloudflare
    Turnstile, which plain ChromeDriver cannot satisfy however its flags and
    User-Agent are dressed up - the challenge is served on the form POST and
    never clears. undetected-chromedriver patches the driver binary itself and
    does get through, but only with a real browser window, so it needs a
    display (see has_local_display).

    Returns None rather than raising, so callers can fall back to the ordinary
    driver and fail with their own diagnostics instead of an import error.

        :param user_agent: Optional custom user agent string
    """
    if not has_local_display():
        return None
    try:
        import undetected_chromedriver as uc
    except ImportError:
        return None

    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    if user_agent:
        options.add_argument(
            f"--user-agent="
            f"{align_user_agent_to_browser(user_agent, get_local_chrome_major_version(), get_local_ua_platform_token())}"
        )
    try:
        # No version_main: undetected-chromedriver detects the installed
        # Chrome itself. Pinning it, as MidlothianCouncil used to, goes stale
        # the moment Chrome updates and stops the driver starting at all.
        return uc.Chrome(options=options)
    except Exception as e:
        print(f"Could not start undetected-chromedriver, falling back: {e}")
        return None


def create_webdriver(
    web_driver: str = None,
    headless: bool = True,
    user_agent: str = None,
    session_name: str = None,
    stealth: bool = False,
) -> webdriver.Chrome:
    """
    Create and return a Chrome WebDriver configured for optional headless operation.

    :param web_driver: URL to the Selenium server for remote web drivers. If None, a local driver is created.
    :param headless: Whether to run the browser in headless mode.
    :param user_agent: Optional custom user agent string.
    :param session_name: Optional custom session name string.
    :param stealth: Prefer a non-headless undetected-chromedriver browser, for
        councils behind Cloudflare Turnstile. Only applies to a local driver
        with a display available; falls back to the ordinary driver otherwise.
    :return: An instance of a Chrome WebDriver.
    :raises WebDriverException: If the WebDriver cannot be created.
    """
    if stealth and not web_driver:
        stealth_driver = create_stealth_webdriver(user_agent)
        if stealth_driver is not None:
            return stealth_driver
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    if user_agent:
        # Only the local browser's version is knowable up front; a remote grid's
        # Chrome is whatever the image ships, so leave that caller's UA alone.
        if not web_driver:
            user_agent = align_user_agent_to_browser(
                user_agent,
                get_local_chrome_major_version(),
                get_local_ua_platform_token(),
            )
        options.add_argument(f"--user-agent={user_agent}")
    # Some council sites have started fronting their bin-day checkers with
    # Cloudflare's bot management, which can flag the automation tells
    # ChromeDriver otherwise leaves in place (navigator.webdriver, the
    # "Chrome is being controlled by automated test software" banner) even
    # for a real, non-headless-detected browser.
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option(
        "excludeSwitches", ["enable-logging", "enable-automation"]
    )
    options.add_experimental_option("useAutomationExtension", False)
    if session_name and web_driver:
        options.set_capability("se:name", session_name)

    try:
        if web_driver:
            driver = webdriver.Remote(command_executor=web_driver, options=options)
        else:
            driver = webdriver.Chrome(
                service=ChromeService(ChromeDriverManager().install()), options=options
            )

        # Set window position to ensure it's visible on screen
        driver.set_window_position(0, 0)

        return driver
    except MaxRetryError as e:
        print(f"Failed to create WebDriver: {e}")
        raise
