# Issue Resolution Progress

## September 2026 release: PR consolidation + reverse-order issue triage

Reviewed all open PRs, folded the mergeable ones into
[PR #2220](https://github.com/robbrad/UKBinCollectionData/pull/2220), then worked
through every open issue newest-first.

**PR consolidation:**
- #2219/#2207/#2199 (dependabot bumps) - merged as-is, all green.
- #2211 (TestValleyBoroughCouncil date parsing, geekball) - folded in with the dead
  commented-out regex actually deleted and a clean commit message (the two CI
  failures were just commitlint tripping on a trailing period, not a real problem).
- #2209 (SocietyWorks consolidation for 7 councils, dracos) - genuinely nice
  architectural improvement (per-council HTML polling replaced with a shared iCal
  client). Found and fixed two real bugs while testing live before merging: an
  unguarded `resp.headers["Location"]` access that would `KeyError` on anything
  that isn't a 404-or-redirect-with-Location (confirmed Bexley really does 302
  with a Location header for a valid UPRN), and address matching via bare
  substring (`addr_lower in text`) that could wrongly match e.g. paon "6" against
  "56 Greyhound Road" before a real "6 ..." entry - anchored to the start instead.
  This also surfaced a parity-check gap: the new shared `SocietyWorks.py` base
  class has no `input.json` entry (correctly - it's not itself a selectable
  council), which the file/JSON parity script didn't know how to allow; added a
  small `NON_COUNCIL_FILES` exclusion list rather than inventing a fake entry.
- #2180 (South Kesteven + HA runtime hardening, Dozi3) - held per explicit
  instruction pending the author's reply to an open maintainer question on the PR;
  independently has real merge conflicts against master's CI-pinning work and
  bundles 4 unrelated concerns across 199 files, so it isn't batchable as-is
  regardless.

**Issues, newest first (15 open at the start of this pass):**
- #2218 HighPeakCouncil - fixed: switched to the site's built-in Agenda view
  before reading appointments, since the default Month view only renders up to
  the end of its last displayed week, not a genuine rolling window. Left the
  "today, already collected" edge case alone - no completion-status signal
  exists in the data to fix it safely.
- #2217 GatesheadCouncil - fixed: same GOSS iCM platform as Sunderland/Powys,
  rewritten as pure HTTP. The existing Cloudflare-Turnstile-handling code was
  solving a problem that isn't real - no challenge appears anywhere in the flow.
- #2216 WokingBoroughCouncil - fixed: a `"u1"` (numeral) vs `"ul"` (tag) typo
  meant the lookup could never match, and the site now renders each
  date/bin-type pair as its own separate `<ul>` (17 of them) rather than one
  shared list - `find()` only ever saw the first. Same shape of bug already
  fixed for Slough this cycle.
- #2215 CanterburyCityCouncil - investigated, not fixed: the AWS API the
  scraper calls directly now returns a bare 403 for every payload tried, and
  tracing the site's own live flow shows it no longer calls this API from the
  browser at all - the redirect-based flow now calls it server-side, and even
  the council's own live site is currently stuck on a permanent loading
  spinner. Added a clear outage-detection error (matching the EnvironmentFirst
  precedent) rather than force a rewrite against a backend I couldn't verify
  was even working for the council's own front end.
- #2213 ValeofWhiteHorseCouncil - fixed: `get_next_occurrence_from_day_month()`'s
  year adjustment was discarded by an unconditional `.replace(year=current_year)`
  right after it, so a fortnightly bin collected earlier in the current
  fortnight could never roll forward. Replaced with day-based 14-day rollover.
- #2212 MidlothianCouncil - fixed: added a short settle delay before typing into
  the postcode field - it reports clickable well before the third-party form's
  own JS finishes wiring up its address-lookup handlers, exactly as the reporter
  observed over VNC. Deliberately didn't build a generic implicit-wait feature
  for this - a scraper-side fix matches this one narrow race better.
- #2210 Broadland - investigated, not a code bug: the exact URL the scraper
  uses resolves and responds correctly from outside the reporter's network;
  `net::ERR_NAME_NOT_RESOLVED` points at their own Selenium container's DNS
  resolver specifically.
- #2202 NewarkAndSherwoodDC - fixed: `check_postcode()` was called
  unconditionally even when a PID (uprn) was already provided, and the site's
  PID is genuinely sufficient on its own - restructured so postcode is only
  required as a fallback. Also fixed a second, independent bug: the results
  table's class changed from `table-condensed` to `table-sm`, so even a
  successful postcode search would have returned nothing. This was also why
  the project's own test fixture for this council had silently never passed.
- #2201 Blackpool - asked for more info: the scraper passes bin type names
  straight through from the council's API with no filtering that could drop a
  type; can't reproduce without the reporter's specific address.
- #2197 SouthOxfordshireCouncil - fixed: same BINZONE platform and same
  year-rollover bug as #2213, plus the actual reported issue - the council
  describes each visit as one combined sentence ("Grey bin, small electrical
  items and food bin"), which the scraper returned as a single type that no
  `icon_color_mapping` entry could sensibly match. Split into individual bins.
- #2195 Powys - closed: re-verified live, dates are correct; was very likely a
  symptom of the now-resolved #2193 auto-refresh bug combined with the earlier
  Powys pure-HTTP rewrite (0.170.6).
- #2194 TestValley - fixed via the folded-in #2211 (see PR consolidation above).
- #2192 Torridge - closed: council already exists and works, verified live;
  the wiki listing just hadn't been checked recently.
- #2191 Hinckley and Bosworth - investigated, not fixed: the scraper's whole
  approach was built on a wrong assumption - the `round` URL parameter is a
  round *code* (e.g. `REFUSEW2THU`), not a UPRN, and the old iCal feed endpoint
  now returns `200 text/calendar` with a genuinely empty body regardless of
  what's passed. The site has moved to an HTML-based flow instead, but
  bin-type differentiation isn't clear from a single test address - needs more
  example data before a confident rewrite.
- #2182 Gravesham (council request) - investigated, not implemented: confirmed
  AchieveForms platform (same family as many existing councils), but this
  particular form has unusually elaborate parallel field groups (5 collection
  slots, separate "parent" and "tree" collection variants) that need more
  dedicated mapping work than fit in this pass.
- #1881 NE Derbyshire - re-checked, no change: still no working form, PDF+area-
  list rewrite remains the only path forward.

## Next Issue: FyldeCouncil needs a full rewrite for its new login-gated "personal
waste account" system (if feasible without real user credentials), or GedlingBoroughCouncil's
upstream API needs re-checking for stability

## Deep-dive triage round 2 (2026-07-13, PR #2165)

Worked through every council flagged as "genuinely broken, needs individual
investigation" from the previous triage pass, plus Gateshead (#1560) and re-checks
on a couple of previously-confirmed-broken ones.

**6 real fixes:**
- **EastLindseyDistrictCouncil**: form element ids are year-versioned
  (`WASTECOLLECTIONDAYS202526`); the council rolled to `202627`. Matched on the
  stable id suffix instead of hardcoding a year, so this won't break again at the
  next rollover.
- **AngusCouncil**: AchieveForms form rebuilt - `searchString`→`search`,
  `customerAddress`→`select_NewAddress`, plus a new required "Show Calendar" button
  click. Results markup unchanged.
- **BarkingDagenham**: a promotional overlay (`.prefix-overlay`) sits on top of the
  page and intercepts clicks/typing on everything below it, including the cookie
  banner - `ElementNotInteractableException` on the postcode field. Now dismisses
  both overlays explicitly.
- **MidAndEastAntrimBoroughCouncil**: the embedded iframe widget is gone entirely -
  moved to a linked-out WhiteSpace WRP portal (same platform as 8 other councils
  already in this repo, e.g. WaverleyBoroughCouncil). Rewrote as pure HTTP, no
  Selenium needed. **Breaking change**: now takes postcode + house number as
  separate parameters instead of the whole address crammed into postcode (a quirk
  of the old iframe's free-text search that no longer applies).
- **SwaleBoroughCouncil**: not a Cloudflare block - the old fallback message was a
  guess, not a diagnosis (verified the page loads completely normally). The Squiz
  Matrix form was rebuilt with new field ids; results page structure unchanged.
- **DartfordBoroughCouncil**: the site silently serves a stripped-down page with no
  results table for requests without a browser-like User-Agent - the scraper sent
  none, always got the empty variant, and silently returned zero bins instead of
  erroring. Sent the project's UA string and made a missing table a hard error.
  This was never actually a dead backend, as the earlier triage pass (using a
  UA-less request) concluded - worth remembering when re-checking "confirmed dead
  backend" verdicts, since a missing User-Agent can look identical to a genuine
  outage.

**Hardening only, live issue not resolved:**
- **HorshamDistrictCouncil**: switched to `build_retry_session()` for consistency,
  but verified live it still fails after 5 retries - a sustained connection reset,
  not a transient blip.
- **GatesheadCouncil** (#1560): removed a stray unconditional debug file write
  (`debug_page.html` to cwd on every run) and a stale error message referencing it.
  Could not reproduce the reported "stuck date" symptom live - scraper currently
  produces correctly advancing dates. Commented on the issue asking for more detail.

**Confirmed not fixable here:**
- **HaltonBoroughCouncil**: genuine Google reCAPTCHA v2 - confirmed blocked even
  with `undetected-chromedriver` against a real local, non-headless Chrome.
- **AshfieldDistrictCouncil**: a genuine client-side JS error on the council's own
  portal (`Cannot read properties of null (reading 'id')`) leaves the page stuck on
  "Loading..." for every visitor, not just automation.
- **GedlingBoroughCouncil**: re-checked, still unstable (3 different failures across
  3 live attempts this pass too).
- **FyldeCouncil**: re-checked, still on the login-gated "personal waste account"
  system with no public lookup.

**Systematic audit completed (2026-07-13, same PR #2165):** followed up on the
Aberdeenshire "page-ignoring" risk class rather than leaving it as noted latent
risk. Re-ran the AST scan (fixed a bug in the first pass - it missed councils that
reassign `page = requests.get(...)` immediately, which discards the framework's
fetch just as completely as never referencing `page` at all) and found **79**
councils with the same shape, not 59. Spot-checked a sample and confirmed the
overwhelming majority are a single shared AchieveForms/apibroker template
(`SESSION_URL` + `API_URL`, e.g. Bolsover, Dudley, Aberdeen City) that never needed
the framework's fetch. Marked all 79 `skip_get_url: true`, closing off the
regression risk class entirely. Verified via a full live BDD run of all 79 (had to
route around an unrelated pytest-xdist worker-crash flake under parallel execution
by using a plain Python driver script calling `pytest.main()` directly instead of
the `-k "A or B or ..."` shell expression, which also turned out to be silently
truncating itself under Windows Git Bash) - 78 passed, 1 failed (FyldeCouncil, the
same pre-existing unrelated failure documented above).

## Post-#2154-merge full-suite triage (2026-07-13)

Reconfigured the local Docker Selenium grid for real concurrency (was capped at
`SE_NODE_MAX_SESSIONS=1`, causing most of the earlier "66 failed" run to be pure
session-contention noise) - recreated with `SE_NODE_MAX_SESSIONS=8`,
`SE_NODE_OVERRIDE_MAX_SESSIONS=true`, `--shm-size 4g` (host has 32 CPU/32GB available
to Docker). Ran the full 352-council suite at `-n 8` (matched to the grid's real
capacity, not `-n logical`/32 which would just recreate the contention problem): **26
failed, 326 passed in 5m21s** - a much cleaner signal than the previous run.

**Found and fixed a self-inflicted regression** from the #2073 retry fix (shipped in
0.168.0): `AberdeenshireCouncil`'s `parse_data()` ignores the page it's given and
makes its own request to a working endpoint, but the generic framework fetch to an
*unused* root URL ran first regardless - that URL happens to return a persistent 500
on the council's own end, and the new retry logic correctly (if unfortunately) turned
that into a hard failure, breaking every user's sensors (reported live as #2158).
Fixed by overriding `get_data()` for that council to skip the pointless fetch - see
[PR #2159](https://github.com/robbrad/UKBinCollectionData/pull/2159). Found 59 other
councils with the same *shape* (page ignored, own request made, no `skip_get_url`)
via AST scan, but cross-referenced against real failures and only Aberdeenshire is
currently affected - the rest have `url` fields that happen to point somewhere
healthy. Worth a slower systematic audit sometime, not urgent.

Triage of the 26 failures:
- **2 transient** (CheltenhamBoroughCouncil, BoltonCouncil) - DNS failures during the
  run, hosts resolve fine on recheck.
- **4 stale test fixtures** - NorthWestLeicestershire/OrkneyIslandsCouncil (missing
  disambiguation params), SouthendOnSeaCityCouncil/TamworthBoroughCouncil (fixture
  UPRN has no live collections). Also newly found: **IsleOfWightCouncil and
  NewarkAndSherwoodDC's "Invalid postcode Status: 404"** turned out to be the same
  root cause - both fixtures are missing the required `postcode` field entirely
  (only `uprn` is set), so `check_postcode(None)` queries
  `api.postcodes.io/postcodes/None` and legitimately 404s. Not a scraper bug; needs
  a maintainer to supply a real postcode for the existing UPRN (couldn't resolve one
  via free public UPRN-lookup APIs).
- **3 fixed:**
  - AberdeenshireCouncil (#2158) - see above, [PR #2159](https://github.com/robbrad/UKBinCollectionData/pull/2159)
  - EastDevonDC - 403 was purely a missing User-Agent header (default
    `python-requests/x.x` UA gets blocked; the project's own polite scraper UA
    string works fine). [PR #2160](https://github.com/robbrad/UKBinCollectionData/pull/2160)
  - GlasgowCityCouncil, KnowsleyMBCouncil, Hillingdon - re-ran clean on retest
    (KnowsleyMBCouncil 3/3, GlasgowCityCouncil and Hillingdon both passed on a
    sequential re-run with no worker contention) - these were flakes from the old
    single-session grid, not real bugs. No code change needed.
- **1 hardened, not fixed:** HorshamDistrictCouncil - switched to
  `build_retry_session()` for consistency ([PR #2161](https://github.com/robbrad/UKBinCollectionData/pull/2161)),
  but verified live it still fails after 5 retries - a sustained block/outage on
  their end, not a transient blip. Live issue remains unfixed.
- **16 confirmed genuinely broken, not fixed this pass:**
  - **GedlingBoroughCouncil** - `api.gbcbincalendars.co.uk` is unstable right now:
    3 separate live attempts gave 3 different failures (500, 500, ReadTimeout).
    Not us; their backend.
  - **DartfordBoroughCouncil** - the scraper's endpoint
    (`windmz.dartford.gov.uk/ufs/...`) now 404s under a bare default IIS placeholder
    page - the whole legacy "Universal Form Service" subsystem looks decommissioned.
    The council's *own* current site still links to this dead endpoint, so there's
    no alternative URL to fall back to yet. Needs the council to actually publish a
    working replacement before this is fixable.
  - **FyldeCouncil** - the page no longer has the `bartec-iframe` the scraper looks
    for; the whole page has moved to a login-gated "personal waste account" system
    with no public UPRN-based lookup visible anymore. Likely needs a much bigger
    rework (if even feasible without real user credentials), not a quick selector
    fix.
  - **SwaleBoroughCouncil** - confirmed Cloudflare bot-check blocking page load
    (the scraper's own diagnostic print already says so). Same class of problem as
    Sunderland (#2140, fixed with undetected-chromedriver). Not attempted this pass.
  - **EastLindseyDistrictCouncil, AngusCouncil, HaltonBoroughCouncil,
    AshfieldDistrictCouncil, BarkingDagenham, MidAndEastAntrimBoroughCouncil** -
    confirmed genuinely broken on a sequential re-run (not contention), each with a
    generic Selenium `TimeoutException` (or `ElementNotInteractableException` /
    `NoSuchFrameException`) - needs individual selector/page-change investigation
    per council, not done this pass given time already spent.
  - **NorthEastDerbyshireDistrictCouncil** - already deeply investigated earlier
    this session (see "Investigated, not fixed" below); unchanged.

## July 2026 Release: [PR #2154](https://github.com/robbrad/UKBinCollectionData/pull/2154) (merged) + [PR #2155](https://github.com/robbrad/UKBinCollectionData/pull/2155) (follow-up)

## July 2026 Release: [PR #2154](https://github.com/robbrad/UKBinCollectionData/pull/2154) (merged) + [PR #2155](https://github.com/robbrad/UKBinCollectionData/pull/2155) (follow-up)

20 open community/dependabot PRs consolidated onto `july-release-26`, plus 29 additional
issues/bugs fixed while validating the branch and triaging a full nightly integration
run. All fixes verified live (pure HTTP directly, Selenium-based ones against a local
Docker Selenium grid, or undetected-chromedriver against a local Chrome for
Cloudflare-gated sites). Issues below are commented with a link to the PR and are wired
up (`fixes #NNNN` in the PR body) to auto-close when the PR is merged to master.

**Note:** #2154 was merged as a regular (non-squash) merge from a snapshot of
`july-release-26` that predated the last 5 fixes below (Mid Suffolk, Wiltshire,
Pembrokeshire retry, Rochford, HA sensor availability) - those are carried to
`master` by the follow-up [PR #2155](https://github.com/robbrad/UKBinCollectionData/pull/2155)
instead.

### ⚠️ Breaking change: automations keyed on the bin sensor's `unavailable` state

The HA sensor availability fix (#1672, in PR #2155) changes when the **main bin
sensor** (`sensor.<name>_<bin_type>`) reports `unavailable`, for **every council**,
not just the ones it was filed against - this is generic integration code, not
council-specific.
- **Before:** went `unavailable` whenever that bin type had no upcoming date in the
  current data (e.g. a seasonal service currently out of season) - indistinguishable
  from a real fetch failure.
- **After:** only goes `unavailable` when the coordinator update itself genuinely
  fails. No date for a bin type now shows the state `"No collections scheduled"`
  and stays available.
- **Action needed:** any automation triggering on this sensor's state being
  `unavailable` to detect "this bin type isn't in service right now" must be
  updated to check for `"No collections scheduled"` instead once #2155 merges.
  Automations reacting to `unavailable` to catch a genuine integration failure are
  unaffected and should be more reliable than before.

### Other side effects worth knowing about

- **Shared HTTP fetch retry** (#2073 fix, PR #2155): affects **101 of the 352**
  councils in `input.json` (the ones using the default `requests`-based fetch path -
  149 handle their own requests via `skip_get_url`, 102 use Selenium, neither
  affected). Adds resilience against transient errors, but a genuinely-down council
  site now takes longer to fail (up to ~46s of retry backoff alone, on top of each
  attempt's own connection time) instead of failing immediately - and may surface
  as a generic HA "Timeout while updating data" instead of a more specific
  connection error, since the retries can outlast HA's own per-update timeout.
- **Lewes/Eastbourne DB-outage detection** (#2127 fix, PR #2157): during a future
  EnvironmentFirst outage, sensors for these two councils will now go `unavailable`
  with a clear log message instead of silently continuing to show the last known
  good (stale) collection dates. Scoped to just these two councils.
- **Removing the unused `ocr` extra** (PR #2156): no functional change for any
  council (nothing used it); only affects anyone with `pip install
  uk_bin_collection[ocr]` pinned externally.

## Issues Fixed This Session: 24 (16 direct fixes + 8 covered by merged PRs)

| Issue | Council | Status | Notes |
|-------|---------|--------|-------|
| #2125 | Stratford-on-Avon | Fixed | UPRN-only configs now skip the postcode lookup entirely |
| #2126 | Fenland | Fixed | API needs its own small PremiseID, not a national UPRN; test fixture was also wrong |
| #2149 | High Peak | Fixed | Rewritten for the new Syncfusion "Public Dashboard" |
| #2120 | Powys | Fixed | Cookie-consent dialog was intercepting the Find address click |
| #1945 | Bolsover | Fixed | WeekBlack/WeekBandG are "1"/"2" (alternating week), not booleans - Round B was silently dropped |
| #2146 | Newcastle | Fixed | Rewritten for the ReCollect widget API (old AJAX endpoint retired) |
| #2150 | Torridge | Fixed | Same webservice, now reached via the council's AchieveForms broker instead of the retired SOAP endpoint |
| #2141 | Ceredigion | Fixed | "Every 3 weeks" panel used a different auto-generated class than the hardcoded one |
| #2140 | Sunderland | Fixed | Cloudflare-gated; rewritten with undetected-chromedriver (new dependency) - needs local Chrome, not remote grid; see CI note below |
| #2139 | Staffordshire Moorlands | Fixed | Same Syncfusion Public Dashboard migration as High Peak (#2149) |
| #2111 | Bedford | Fixed | API dropped the trailing `/{days}` path segment; now also returns past jobs, added a date filter |
| #2109 | Mid Suffolk | Fixed | Postcode field lost its `aria-label`; results moved from cards to a `<table>`. Rewritten to target stable ids and parse the new table |
| #2098 | Wiltshire | Fixed | `select_one()` only captured the first same-day event; iterate all `.rc-event-container` elements per day |
| #2073 | Pembrokeshire | Fixed | Shared HTTP fetch had no retry, so a transient `ConnectionResetError` failed the whole update; wired in `build_retry_session()` |
| #1462 | Rochford | Fixed | Use end of the published collection-week range, not the start, so "next collection" isn't skipped a fortnight early |
| #1672 | (garden waste) | Fixed | Main bin sensor's `available` now keys off `coordinator.last_update_success` like every other sensor; shows "No collections scheduled" instead of Unavailable when a type has no upcoming date |
| #2147 | Rugby | Fixed | Merged via #2148 |
| #2136 | Wigan | Fixed | Merged via #2145 (supersedes #2131) |
| #2114 | Warrington | Fixed | Merged via #2134 |
| #2117 | East Cambridgeshire | Fixed | Merged via #2132 |
| #2116 | Vale of White Horse | Fixed | Merged via #2115 |
| #1907 | South Kesteven | Fixed | Merged via #2121 full rewrite (supersedes #2119) |
| #1670 | South Kesteven | Fixed | Merged via #2121 |
| #1668 | South Kesteven | Fixed | Merged via #2121 |
| #2000 | South Kesteven | Fixed | Merged via #2121 |

Also fixed while validating merged PRs or triaging the nightly suite (no separate issue
filed):
- **BirminghamCityCouncil** - `NameError: date_format` crash left by PR #2144
- **EdenDistrictCouncil** - own portal stopped showing bin days; now delegates to WestMorlandAndFurness's working backend (same UPRNs, Eden was absorbed into that unitary authority)
- **DarlingtonBoroughCouncil** - results page lost its `#detailsDisplay` wrapper and moved the date out of an `<h3>` into a plain `<p class="bold">`
- **WaverleyBoroughCouncil** - one-character bug: `soup.find_all("u1", ...)` (numeral) instead of `"ul"` (the tag), so the results block was always empty
- **SomersetCouncil** - two bugs: date lookup used `soup.find()` against the whole page instead of the current bin's own block, and crashed outright when a bin type had no second "followed by" date

**CI note (Sunderland):** the GitHub Actions integration-test workflow runs councils
against a remote `selenium/standalone-chrome` grid service. Sunderland's new
undetected-chromedriver-based scraper can't use that - it needs a real local Chrome +
display (e.g. Xvfb). It will fail in the current CI harness until that's addressed;
this is a maintainer decision, not made in this session.

## Investigated, not fixed

| Issue | Council | Notes |
|-------|---------|-------|
| #2113 | Haringey | New site is behind AWS WAF Bot Control (CloudFront), not Cloudflare. Plain Selenium blocked; undetected-chromedriver also blocked (5/5 attempts). A pure-HTTP rewrite isn't feasible either - the site is a Next.js app using server actions, not a discoverable REST API. Needs a more specialized bypass (e.g. residential-IP browser farm) or a different data source. Findings posted on the issue. |
| #1881 | NE Derbyshire | Re-checked live: self-service form still redirects to the homepage, only PDF calendars available, no postcode/address lookup exists. No change since the last update on the issue. Holding off on a PDF+area-list rewrite per earlier guidance - large, fragile, and possibly throwaway if the council republishes the form. |

## Code Fixes Made

| Commit | Council | Fix |
|--------|---------|-----|
| 0fd90006 | StratfordUponAvonCouncil | Skip postcode lookup entirely when UPRN already known |
| 5d1b4a86 | BirminghamCityCouncil | Import missing `date_format` from common |
| ac15aa21 | FenlandDistrictCouncil | Accept PremiseID directly via uprn param; fixed test fixture |
| 6e9033a5 | HighPeakCouncil | Rewrite for new Syncfusion Public Dashboard |
| 3fee3223 | PowysCouncil | Dismiss cookie consent prompt before Find address click |
| e26b8310 | BolsoverCouncil | Correctly handle Round B (WeekBlack/WeekBandG == "2") |
| c3ed3a5a | NewcastleCityCouncil | Rewrite for ReCollect API |
| 34aa0faf | TorridgeDistrictCouncil | Reach getRoundCalendarForUPRN via AchieveForms broker |
| f629330f | CeredigionCountyCouncil | Capture all schedule panels, not just "Weekly" |
| 22390ee6 | SunderlandCityCouncil | Bypass Cloudflare with undetected-chromedriver |
| 1bef35c1 | EdenDistrictCouncil | Delegate to WestMorlandAndFurness backend |
| 0a5856e6 | StaffordshireMoorlandsDistrictCouncil | Rewrite for new Syncfusion Public Dashboard |
| 534aefe5 | DarlingtonBoroughCouncil | Update selectors for redesigned results page |
| f766bc2f | WaverleyBoroughCouncil | Fix `"u1"` tag-name typo, should be `"ul"` |
| b37921d9 | BedfordBoroughCouncil | Drop stale `/35` path segment, filter past dates |
| 7c13317e | SomersetCouncil | Scope date lookups per-bin, handle missing "followed by" date |
| e60ccc54 | MidSuffolkDistrictCouncil | Rewrite selectors for redesigned postcode form; parse new results table |
| 7e028b4b | WiltshireCouncil | Capture all same-day event containers, not just the first |
| 3d61f3d6 | get_bin_data.py (shared) | Use build_retry_session() for the default HTTP fetch |
| d3af17bd | RochfordCouncil | Use end of collection-week range; harden mojibake separator parsing |
| 16df19e8 | custom_components/sensor.py | Base bin sensor availability on coordinator.last_update_success |
| 28627dc3 | AberdeenshireCouncil | Skip unused root-URL fetch that was breaking the whole scraper (#2158) |
| 29a242d0 | EastDevonDC | Send scraper User-Agent header to get past a 403 block |
| 7a5a585e | HorshamDistrictCouncil | Use build_retry_session() for resilience (hardening, not a fix) |
| 65261e47 | LincolnCouncil | Fix NoneType error when UPRN not provided (zfill on None) [prior session] |
| 82886007 | EalingCouncil / LondonBoroughEaling | Dedupe #1884 - see note below |
| f86f8c87 | BaberghDistrictCouncil | Anchor paon regex to string start; clear error on backend "temporarily unavailable" (#2173) |
| ba9739de | PowysCouncil | Rewrite as pure HTTP (GOSS iCM postback + JSONP postcode lookup), drops Selenium entirely - see note below |

**Dedupe (Ealing, #1884):** both modules hit the same
`WasteCollectionWS/home/FindCollection` API and, per the maintainer's own earlier
comment on the issue, deleting either would break existing users' saved config (the
council module name is stored verbatim and dynamically imported - see
`collect_data.py`'s `import_council_module`). Picked `LondonBoroughEaling` as
canonical on the merits rather than by fiat: it matches this repo's own established
naming convention for London boroughs (10 other councils use the
`LondonBorough<Name>` pattern; `EalingCouncil` is the outlier), and its
implementation was slightly more complete (explicit JSON `Content-Type` + a real
`status_code` check, vs. `EalingCouncil.py`'s vestigial
`requests.packages.urllib3.disable_warnings()` call that had no effect since nothing
in that file ever passed `verify=False`). `EalingCouncil.py` is now a two-line shim
that delegates to `LondonBoroughEaling.CouncilClass` - same behaviour, zero
duplicated logic, still importable under its old name.

Also found and fixed a latent bug this surfaced: both `input.json` entries shared the
identical `wiki_name` ("Ealing"), and the Home Assistant config flow builds its
council dropdown from `wiki_name` then maps a selection back to a council key via
`list.index()` (`config_flow.py`'s `map_wiki_name_to_council_key`) - a linear search
that always resolves to whichever entry happens to come first, so new users picking
"Ealing" from the dropdown had no reliable way to choose between the two. Renamed
`EalingCouncil`'s `wiki_name` to `"Ealing (deprecated, use LondonBoroughEaling)"` so
it's distinguishable and existing users' saved selections are unaffected.

## Post-release triage (2026-07-15, three new issues)

**Fixed - BaberghDistrictCouncil (#2173):** the reporter found two real problems.
(1) The `paon_pattern` regex used to select an address from the dropdown wasn't
anchored to the start of the option text (`(^|[ ,])PAON[A-Z]?([ ,]|$)`), so it could
match a house name as a substring of a *different* property's name later in the
string (verified live: Babergh's dropdown options have no separator between fields,
e.g. `"LITTLE CHANGES BLUNDENS CORNER STOKE BY NAYLAND COLCHESTER CO6 4RA"` - a paon
of `"ELM COTTAGE"` would wrongly match an option for `"THE OLD ELM COTTAGE ..."`
since the pattern allowed the match anywhere after a space). Anchored to `^` only.
(2) The council's own backend errors for specific addresses with "Collection day
finder is temporarily unavailable" instead of rendering results, which the scraper
had no way to distinguish from "something changed" - it just burned the full 30s
Selenium wait and raised an unhelpful bare timeout. Now detects that text and raises
a clear error identifying it as an upstream fault. Couldn't run the live BDD test for
this one (no local Selenium grid available this session) - verified the regex fix
with standalone unit-style checks against the reporter's exact scenario, and walked
the live site's postcode/address selectors end-to-end via browser automation to
confirm the DOM structure the scraper depends on is unchanged.

**Investigated, not a code bug - PowysCouncil (#2175):** reporter hit a generic
`[UKBinCollection] Timeout while updating data` during first setup. Drove the exact
same flow live (postcode → address dropdown → next → results table) end-to-end via
browser automation using the project's own selectors - every element ID still
resolves correctly and the full flow completes in ~3 seconds. No selector/site change
found. Most likely cause is environment-specific (their Selenium remote webdriver
being slow, unreachable, or under resource contention at setup time) rather than a
scraper regression - commented on the issue asking for their `web_driver`/`timeout`
config to narrow it down further.

**Follow-up - PowysCouncil moved off Selenium entirely.** While investigating #2175,
noticed the site's element ids (`BINDAYLOOKUP_ADDRESSLOOKUP_...`) match the exact
same GOSS iCM platform naming convention as Sunderland's form
(`BINCOLLECTIONCHECKERNEWV3_...`). Confirmed live: the postcode search is a JSONP
call to `/apiserver/postcode` (`{"id":.., "method":"postcodeSearch", "params":
{"provider":"", "postcode":...}}`, wrapped in a callback - trivially strippable),
returning clean address JSON (`line1`, `postalAddress`, `udprn`); submitting the
selected address's `udprn`/`postalAddress` to the same
`/apiserver/formsservice/http/processsubmission` postback endpoint the initial page
load points at returns the full results page - including all three bin-type cards -
in a single POST, no separate "Find collection days" step needed via pure HTTP (the
Selenium version's extra click was for a client-side-only page transition). No
Cloudflare/WAF involved at any point. Rewrote `PowysCouncil.py` to use this directly;
`input.json`'s `web_driver` field is no longer needed. This also incidentally fixes a
pre-existing under-counting bug: the old Selenium version's `find_next("ul")` only
ever grabbed the *first* `<ul>` after each bin-card heading, but the site wraps each
individual date in its own separate `<ul><li>`, so only one date per bin type was
ever being captured; the new version collects every `<li>` under each card and now
correctly returns all 5.

**Investigated, not a code bug - FenlandDistrictCouncil (#2174):** reporter saw 500
errors from `bins.azurewebsites.net/api/getcollections`. Reproduced the exact error
live: an empty/invalid `premisesid` param produces that same 500
(`System.FormatException: The input string '...' was not in a correct format.`),
while a valid PremiseID returns 200 with real data - confirming Fenland's API itself
is healthy and this is a param-plumbing issue on the reporter's end, not a backend
outage. Also checked their two suspected `custom_components/uk_bin_collection/
__init__.py` bugs: `build_ukbcd_args` already forwards arbitrary `config_data` keys
(including `postcode`/`number`) unless excluded, so no fix needed there. Their other
claim - that `manual_refresh_only`'s branch logic is inverted - turned out to be
**not a bug**: the config UI's own field label for that key is literally
`"Automatically refresh the sensor"` (`strings.json`/`translations/en.json`) and
defaults to `True` for new installs, which is exactly what the current code does
when the flag is set. The *key name* `manual_refresh_only` is just confusingly worded
relative to its own UI label and behaviour, but "fixing" the branch to match the key
name would have silently disabled automatic refresh for every existing user relying
on the current (correct, UI-matching) behaviour - did not touch it. Commented on the
issue pointing at the existing `input.json` guidance (use the 5-digit Fenland
PremiseID directly in the `uprn` field) as the actual fix for their symptom, and
noted the council's own comment thread that Fenland is migrating to a new site
(`yourbins.fenland.gov.uk`) which may supersede this entirely.

## Nightly integration suite triage

Ran the full `uk_bin_collection/tests/step_defs/` suite (~352 councils) against a local
Docker Selenium grid: **66 failed, 286 passed**. Triaged all 66:

**Confirmed environmental noise (not real bugs), ~35 councils:**
- ~21 `SessionNotCreatedException` failures were pure Selenium-grid contention - a
  single-node `selenium/standalone-chrome` container can only run one session at a
  time, and the full suite runs many xdist workers in parallel. Re-running the same
  councils sequentially (`-n 1`) passed almost all of them.
- 7 `NameResolutionError`/DNS failures (Aberdeen, Bristol, Buckinghamshire, Brent,
  Braintree, Amber Valley, Dover) were transient - all resolved fine on retry via curl.
- `ambervalley.gov.uk` "SSL" failure was a local CA trust store gap in raw curl, not a
  real site issue (the scraper itself already disables cert verification).

**Fixed, see above:** Staffordshire Moorlands, Bedford, Eden, Darlington, Waverley,
Somerset.

**Confirmed stale test fixtures, not code bugs (need a fresh valid UPRN):**
- SouthendOnSeaCityCouncil - API returns `null` for every container for this UPRN
- TamworthBoroughCouncil (Lichfield portal) - "We have no collection information for this property"
- WalsallCouncil - API 504 Gateway Timeout at time of testing (their server, not us)
- NorthWestLeicestershire, OrkneyIslandsCouncil - test fixtures missing required disambiguation params (house_number / area name)

**Confirmed genuine remaining bugs, not yet fixed (24 councils):**
HaltonBoroughCouncil, MidAndEastAntrimBoroughCouncil, WestOxfordshireDistrictCouncil
(genuine Selenium timeouts, confirmed real via sequential re-run), GlasgowCityCouncil
(`AttributeError`), FyldeCouncil ("Unexpected response"), HackneyCouncil
(`JSONDecodeError`), EastDevonDC (403 Forbidden), IsleOfWightCouncil /
NewarkAndSherwoodDC ("Invalid postcode Status: 404" - same symptom, worth checking
together), Hillingdon (`StaleElementReferenceException`), SwaleBoroughCouncil, EastLindseyDistrictCouncil,
AngusCouncil, AshfieldDistrictCouncil (Selenium `TimeoutException`), BarkingDagenham
(`ElementNotInteractableException`), GedlingBoroughCouncil, IslingtonCouncil
(`ReadTimeout` - possibly transient, worth a retry),
HorshamDistrictCouncil (connection reset), SouthKestevenDistrictCouncil (hit a live
"business rule 4143" error on the council's own site, same as seen earlier in this
session - likely transient), NorthEastDerbyshireDistrictCouncil (matches open issue
#1881, needs full rewrite), NewhamCouncil (timed out during triage, not yet
investigated), BelfastCityCouncil (page now shows a "must enable JavaScript" fallback
for a plain-`requests` POST - needs investigation into whether a hidden anti-bot field
is missing or a genuine Selenium rewrite is needed), DartfordBoroughCouncil (not yet
investigated), ForestOfDeanDistrictCouncil (Selenium, empty bins, not yet investigated).

## Remaining Issues (not covered above)

| Issue | Council | Type | Notes |
|-------|---------|------|-------|
| #2153 | Lincoln | Bug (no repro) | Works fine with known-good test UPRN; asked reporter for error/UPRN/postcode |
| #2127 | Lewes/Eastbourne/Seaford | Info only | Reporter already diagnosed as upstream DB outage, not a code bug |
| #2118 | Flintshire | Enhancement | Scraper already correctly extracts "Brown Bin" when present (verified live) - likely an opt-in subscription question, not a code gap. Also found an unrelated minor bug: a schedule-note row (`*New Round* - Tuesday AHP`) gets parsed as if it were a bin type. Asked reporter to confirm subscription status. |
| #2079 | Slough | Bug (Selenium timeout) | Could not reproduce: exact production config succeeded 5/5 live runs, <1.1s each. The community-proposed fix's diagnosis (Cloudflare, zero window size) doesn't hold up - no Cloudflare signature in headers, and window-size is already hardcoded to 1920x1080 regardless of council code. Likely transient or reporter-environment-specific (e.g. cloud/CI IP). Commented asking reporter to confirm it's still happening. |
| #1986 | Mid Suffolk | Enhancement | Expose additional future collection dates |
| #1784 | Selenium Addon Removed | HA ecosystem | Not a code bug - HA's Selenium add-on repo was removed; needs a docs/wiki note about running `selenium/standalone-chrome` via Docker instead |
| #1560 | Gateshead | Bug (wrong dates) | Now have a local Selenium grid available - worth revisiting next session |

---

## Local live-suite pass (2026-10-15, post-0.172.7)

**First pass run from a UK residential connection rather than a cloud sandbox or a
GitHub runner.** That alone changed the diagnosis for most of the "blocked in CI" list.

### The numbers

| Run | Result |
|---|---|
| `make unit-tests` equivalent | **339 passed, 0 failed**, coverage 82% |
| Full live suite before the fixes, `-n 4 --local_browser True` | **325 passed, 27 failed** in 8m46s |
| The 27 failures re-run serially | **3 passed, 24 failed** |
| Full live suite **after** the fixes | **331 passed, 21 failed** in 8m20s |

The three that only failed under `-n 4` were **ArunCouncil, StHelensBC and
WealdenDistrictCouncil** - pure local concurrency noise, no action. Always re-run
failures serially before believing them (playbook 9a).

The postcode and webdriver unit tests that only ever failed in the sandbox
(`test_check_postcode_valid`, `test_check_postcode_invalid`,
`test_create_webdriver_local`) all pass here, as expected.

### Headline finding: "Cloudflare IP block" was mostly a client fingerprint problem

37 councils on the post-0.172.7 CI blocked list **pass locally untouched**, so those
really are CI-network-only and should be left alone. But the ones that failed locally
too were mostly not failing for the reason recorded:

- **Real Chrome passes Cloudflare cleanly from here, headless or not.** Boston,
  Chichester, Stockton-on-Tees, East Lindsey and East Renfrewshire all loaded their bin
  pages with no challenge at all when driven by a browser whose User-Agent matched
  itself.
- The scrapers' **hardcoded User-Agent strings** were the tell: they claim a stale
  Chrome version (`Chrome/138`, now 154) and almost all claim `X11; Linux x86_64`
  whatever OS they run on. Cloudflare compares both against what the browser's own
  JavaScript reports and serves "Just a moment..." on the mismatch - and on GOSS iCM
  sites it does so on the **form POST**, not the first page load. The scraper therefore
  got through the postcode step and timed out waiting for the address dropdown, which
  looked exactly like a selector change. Fixed centrally in `create_webdriver`.
- Several "Azure App Gateway 403" councils simply needed a non-default User-Agent on a
  plain `requests` call - Herefordshire 403s with `python-requests/...` and 200s with
  `get_scraper_user_agent()`.

### Fixed this pass

| Council | Root cause | Fix |
|---|---|---|
| **HerefordshireCouncil** | Azure App Gateway 403s the default `python-requests` UA; the scraper then reported "Address/UPRN not found", blaming the user's UPRN | send `get_scraper_user_agent()`; raise a named `ConnectionError` on a 403 |
| **TeignbridgeCouncil** | `/repositories/hidden-pages/bin-finder` 404s. The scraper parsed the 404 page and died with `IndexError: list index out of range` | follow the site's own lookup to `/umbraco/surface/bincollection/GetCollections?uprn=`; drops Selenium entirely; input.json loses `web_driver` and the "pass Google as the URL" workaround |
| **BostonBoroughCouncil**, **GreatYarmouthBoroughCouncil** | stale/wrong UA triggered Cloudflare on the form POST | `align_user_agent_to_browser()` in `create_webdriver` |
| **BroxbourneCouncil** (error quality only) | its lookup was down for several hours, and `select_by_value` raised "Cannot locate option with value: 148048608", which reads as stale test data. Recovered the same day | detect the empty dropdown and name the council-side cause |

### Still broken locally, with the actual cause

| Council | Cause | Fixable in code? |
|---|---|---|
| ChichesterDistrictCouncil, EastLindseyDistrictCouncil, EastRenfrewshireCouncil, StocktonOnTeesCouncil | Cloudflare **Turnstile** - still challenged with a correctly-aligned UA and a real local Chrome. `ChichesterDistrictCouncil`'s own docstring already says it needs non-headless undetected-chromedriver | needs a stealth-driver decision, not a selector fix |
| TorfaenCouncil | `iportal.itouchvision.com` returns a bare **403 Forbidden** to the browser mid-flow | no |
| AshfieldDistrictCouncil | the council's own bundled JS throws; the page never leaves the spinner in a real browser | no |
| HaltonBoroughCouncil | Google serves a **reCAPTCHA** challenge to the automated browser; the scraper already reports this clearly | no |
| EastHampshireDC | `maps.easthants.gov.uk` TLS certificate **expired**. Never disable verification | no |
| HorshamDistrictCouncil | `satellite.horsham.gov.uk` resets the connection; `curl_cffi` gets a 500 | no |
| GedlingBoroughCouncil | `api.gbcbincalendars.co.uk` read-times-out at 30s | no |
| CanterburyCityCouncil | API 403 - the known outage (#2215); the scraper's outage error works as designed | no |
| SwanseaCouncil | `www1.swansea.gov.uk` 502s - draft PR #2252 | no |
| FyldeCouncil | portal is login-only now | retire? (decision) |
| **DoncasterCouncil** | **new**: `/Compass/PremiseDetail/GetCollectionsForCalendar` now redirects to an ASP.NET error page and `/Compass/Entity/Launch/D3/` says "Nothing To Display". Migrated to `doncaster-wasterecycling.oncreate.app/w/webpage/bin-query`, a JS-rendered Granicus/oncreate app | rewrite (decision - changes inputs from `uprn` to postcode + address, like `SevenoaksDistrictCouncil`) |
| **IsleOfWightCouncil** | **new, and not a test-data problem**: the results page no longer contains a PDF calendar link at all. "View Collection Calendar" is now a `<button>` with a Blazor handler, so `soup.find("a", class_="download")` can never match. The ~300 lines of colour-coded PDF parsing have no source | rewrite (decision) |
| RhonddaCynonTaffCouncil | collection page moved - open PR #2276 | in that PR |
| NorthEastDerbyshireDistrictCouncil | no per-address lookup exists (#1881) | rewrite (decision) |
| SouthendOnSeaCityCouncil, TamworthBoroughCouncil | genuinely stale test data - see below | yes, pending test-data sign-off |

### Councils that pass locally but are blocked in CI (leave alone)

BarkingDagenham, BrecklandCouncil, CastlepointDistrictCouncil, DacorumBoroughCouncil,
DartfordBoroughCouncil, DumfriesandGallowayCouncil, EastDevonDC,
EastStaffordshireBoroughCouncil, ExeterCityCouncil, GatesheadCouncil,
HarrogateBoroughCouncil, InverclydeCouncil, IpswichBoroughCouncil, IslingtonCouncil,
LancasterCityCouncil, LondonBoroughHammersmithandFulham, LondonBoroughHarrow,
MidAndEastAntrimBoroughCouncil, MidSussexDistrictCouncil, NorthKestevenDistrictCouncil,
NorthSomersetCouncil, NorthTynesideCouncil, NorwichCityCouncil, PowysCouncil,
PrestonCityCouncil, SouthHamsDistrictCouncil, SouthHollandDistrictCouncil,
SouthTynesideCouncil, SunderlandCityCouncil, TamesideMBCouncil, TonbridgeAndMallingBC,
WalsallCouncil, WarringtonBoroughCouncil, WaverleyBoroughCouncil, WestBerkshireCouncil,
WestDevonBoroughCouncil, WokingBoroughCouncil.

Note **HarrogateBoroughCouncil passes locally** - `secure.harrogate.gov.uk/inmyarea`
still answers, contrary to the CI note that its old site does not respond.

### Test data in input.json

- **TamworthBoroughCouncil**: the Lichfield shared portal identifies properties by a
  **9-digit Bartec id** (e.g. `394007949`), not a 12-digit national UPRN. The fixture's
  `100031767448` is a national UPRN, so it could never have matched - and `wiki_note`
  telling users to get a UPRN from FindMyAddress is wrong for the same reason. The
  portal's own lookup is `POST /bartec_ajax/<postcode>`, returning
  `{"addresses":[{"uprn","label"}]}`. The fixture's `postcode` field is never read by
  the scraper. Verified replacements: **Two Gates Working Mens Club, 6 Dosthill Road,
  B77 1HU = `394007949`** (3 bin types) or **Anker Valley Primary School, Brooklime Way,
  B79 0FD = `394043177`** (2).
- **SouthendOnSeaCityCouncil**: the API has an undocumented address lookup,
  `GET /addresses?postcode=`. Swept every Southend postcode: civic, museum and office
  addresses all return null containers, so a non-residential fixture has to be a
  community building. Verified: **St Cedds Church Hall, Bridgwater Drive,
  Westcliff-on-Sea SS0 0DS = `010012148303`** (4 containers).
- **IsleOfWightCouncil**: *not* a test-data problem. Swept 440 island postcodes for
  community centres, church halls, libraries and scout huts - every one returns "no
  waste collection details", so the tool is domestic-only and no non-residential fixture
  exists. A working domestic address still fails one step later, on the missing PDF link.
- **BroxbourneCouncil**: *not* a test-data problem either. For several hours its own
  form returned only "My address was not found" for every postcode tried in a real
  browser, including the EN11 8EH its page carries a workaround note for. It recovered
  later the same day and EN8 7FL now returns its 18 real addresses, so input.json's
  `148048608` was valid throughout. A transient council-side outage, now reported as
  one rather than as "Cannot locate option with value".

### Regression check on the shared `create_webdriver` change

The UA change touches every Selenium council, so the full live suite was re-run after
it: **331 passed, 21 failed**, with 8 councils moving FAIL to PASS (Arun, Boston,
Broxbourne, Great Yarmouth, Herefordshire, St Helens, Teignbridge, Wealden) and two
moving PASS to FAIL - **CeredigionCountyCouncil** and **GloucesterCityCouncil**.

Both were A/B'd three runs each with UA alignment on and off, and neither is caused by
it:

- **Gloucester**: 2/3 with the change, 2/3 without. `select_by_value` intermittently
  runs before the address dropdown is fully populated -> "Cannot locate option with
  value: 100120479507". Pre-existing flakiness, worth its own fix.
- **Ceredigion**: 0/3 with the change, 0/3 without, failing on the 10s wait for
  `//a[contains(text(), 'Postcode Search')]`. It passed earlier the same day, and the
  link is still in the page's static HTML, so this is a fresh rendering or
  cookie-banner-interception problem rather than a renamed selector. Needs its own
  investigation.

### Consolidated into one release

Fylde's retirement and the North East Derbyshire, Isle of Wight and Doncaster rewrites
were each developed as their own PR (#2279, #2280, #2281, #2282) and then cherry-picked
into #2277, because `bump.yml` runs on every master push and five merges would have cut
five releases. All four originals were closed pointing at #2277. The squash title must
carry the breaking change marker (`fix!:`), or the reconfiguration requirements for
North East Derbyshire and Doncaster won't reach the changelog.

Two of those came back with better answers than the triage expected, which is worth
remembering before writing a council off:

- **Isle of Wight** was rewritten rather than retired. The calendar PDF still exists;
  its URL lives inside the Blazor circuit and is reachable by hooking the anchor click,
  so the colour-coded PDF parsing survived. A non-residential fixture also turned out to
  exist (Orme House Nursery, PO30 1JW) - the 440-postcode sweep above missed it only
  because the keyword filter didn't include "nursery". Treat that sweep's conclusion as
  a limit of the filter, not of the island.
- **Doncaster**'s first fixture was `3, Sandown Gardens, Cantley, DN4 6HN`, a dwelling.
  Caught in review and replaced with The Laurels Nursing Home, Norton, DN6 9EU. Worth
  checking explicitly whenever a council moves from a UPRN to a postcode-plus-address
  lookup: a bare UPRN is far less identifying than a printed street address, so the
  switch quietly raises the privacy stakes of the fixture.

Doncaster returns two past-dated collections among its 15. Harmless: the integration's
`process_bin_data` keeps only `collection_date >= current_date`. 11 councils filter at
the scraper instead; this one doesn't.

### Incidental findings

- 14 councils carry a stale `web_driver` in input.json without calling
  `create_webdriver`: Bexley, BromleyBorough, ChelmsfordCity, EastRiding,
  EppingForestDistrict, KingstonUponThames, NorthWarwickshireBorough, PeterboroughCity,
  RugbyBorough, SouthHollandDistrict, Stirling, WindsorAndMaidenhead, Wirral,
  WokinghamBorough. Harmless to the scrapers, but it makes the HA config flow ask for a
  Selenium URL that is never used. Left alone deliberately - a 14-council input.json
  commit is the kind of sprawl the playbook warns against.
- `black .` silently checks almost nothing here: `.gitignore` opens with `*` and
  re-includes only file patterns, never directories, so black skips every
  subdirectory and sees two root-level files. Pass changed files explicitly.
  `bin_to_ics.py` is already unformatted on master.
- Boston is **intermittent** rather than cleanly fixed: 6 passes to 1 failure observed
  after the User-Agent change, against a consistent failure before it. Cloudflare still
  challenges it occasionally.
- `check_selenium_url_in_input.json.py` reads from the GitHub API and prints nothing but
  an empty table when rate-limited, so it can silently pass without checking anything.
  Offline equivalent added to the playbook (9a).

---

## Releases 0.173.0, 0.173.1 and 0.173.2 (2026-10-15/16)

Continuation of the local live-suite pass above. Three releases in two days, all
driven from the full live suite run on a UK residential connection.

### Where the council list ended up

| | councils | pass | fail |
|---|---|---|---|
| start of the pass (0.172.7) | 352 | 325 | 27 (24 after serial re-check) |
| after 0.173.1 | 351 | 335 | 16 (10 after serial re-check) |
| after 0.173.2 | 351 | **341** | **10** |

The ten still failing are all council-side or in someone else's PR: Ashfield (the
council's own JS throws), Canterbury (#2215), Gedling (API read timeouts), Halton
(reCAPTCHA), Horsham (connection resets), **Neath Port Talbot** (new - the council has
withdrawn its bin day finder; its page now says to use myNPT), **Newark and Sherwood**
(new - intermittent ASP.NET error page, passed one serial re-run and failed the next),
Rhondda Cynon Taff (#2276) and Swansea (#2252), plus Torfaen (itouchvision 403).

**No scraper bugs remain on the list.**

### 0.173.0 - the big one

Herefordshire, Teignbridge, Boston, Great Yarmouth; Fylde retired; North East
Derbyshire, Isle of Wight and Doncaster rewritten; Southend and Tamworth test data
replaced. Detail in the section above.

Five PRs (#2279, #2280, #2281, #2282) were consolidated into #2277 before merging,
because `bump.yml` fires on every master push and five merges would have cut five
releases. That pattern - develop separately, cherry-pick into one PR, close the
originals with a pointer - is now the house style for a multi-council pass.

### 0.173.1 - Ceredigion, Gloucester, and the Turnstile four

- **Ceredigion**: the council wrapped the "Postcode Search" link's label in a `<span>`.
  XPath's `text()` selects only an element's *own* direct text nodes, so
  `contains(text(), 'Postcode Search')` stopped matching an anchor whose text was
  plainly on the page, and the scraper timed out on a 10s wait. Now matched on the form
  id in the href, which also survives the Welsh label. 0/3 runs -> 2/2.
- **Gloucester**: the address `<select>` is present and clickable before its options
  arrive, so a fixed `sleep(2)` raced the data and roughly one run in three died with
  "Cannot locate option with value". Waits for the option itself now. 2/3 -> 5/5.
- **Chichester, East Lindsey, East Renfrewshire, Stockton-on-Tees**: Cloudflare
  Turnstile. `create_webdriver` gained an opt-in `stealth` flag using
  undetected-chromedriver where a visible browser window is available. Verified live on
  all four, with no changes to the scrapers' own logic - only the driver.

  **This does not help Home Assistant users.** It needs a real Chrome window: the CLI or
  API server on a desktop, or a Linux server with Xvfb. It does *not* work through the
  remote headless Selenium grid the HA add-on provides. Each council's `wiki_note` says
  so, and #2249 was told the same rather than being closed.

  It also collapsed `MidlothianCouncil`'s inline copy of the same trick, which pinned
  `version_main=146` and had stopped starting once Chrome passed 146.

### 0.173.2 - East Hampshire

`maps.easthants.gov.uk`'s TLS certificate has been **renewed** (valid to May 2027), so
the SSL failure that had this council written off as unfixable is gone. Behind it was a
PDF parser that never worked: the calendar is four month columns side by side, so one
line of extracted text holds days for four different months under a header reading
"OCT 2025 JAN 2026 APR 2026 JUL 2026". The parser read line by line and took the first
month it matched, iterating a dict that starts at JAN, so every day in the block was
filed under January - and the year was stamped as `datetime.now().year` regardless.
57 dates, 52 of them in Jan-Mar, none in the future, so zero bins.

Now parses the layout by position and takes the bin type from the colour of the cell
each day number sits on, which is the only place the PDF says which bin goes out.
Also removed a hardcoded `"/home/mark/pdf-scrapers/easthants"` cache path.

**Lesson worth keeping: a council written off for an environmental reason is worth
re-checking.** Certificates get renewed, outages end. Broxbourne's address lookup was
stone dead for several hours in the same pass and had recovered by the afternoon.

### Things that bit, and are worth remembering

- **Stale hardcoded User-Agents were most of the "Cloudflare IP block" list.** Covered
  in the section above and in playbook 9b. Chrome updated 154 -> 155 on the test machine
  *during* this pass and the new alignment tracked it automatically, which is as good a
  demonstration as any of why the old hardcoded strings rot.
- **The parallel suite lies.** Always re-run failures serially. Flakes rose from 3 to 6
  after the stealth work landed, plausibly because four non-headless Chrome windows now
  open partway through an `-n 4` run. If a run looks unusually bad, deselect the five
  Turnstile councils first.
- **`black .` checks almost nothing here** - `.gitignore` opens with `*` and re-includes
  only file patterns, never directories. Pass changed files explicitly. See playbook 9.
- **codecov/patch is the one to read.** A failing `codecov/project` can be a fair
  consequence of adding Selenium lines; a failing `codecov/patch` means the code you
  just wrote isn't tested. It caught exactly that on the East Hampshire rewrite, where
  only the pure parsing function had tests and the whole network-facing half didn't.
- **PyPI's JSON API updates before the `simple` index pip reads.** `release.yml`'s
  propagation wait polled the JSON API, so it declared 0.173.2 live and the Docker build
  then failed to install the version it had just confirmed - twice. Fixed to poll pip
  itself. PyPI, the GitHub release and the tag were all fine throughout; only the Docker
  image was delayed.
- **Merging is the one step that needs the maintainer.** `master` requires one approving
  review and PRs are opened under the maintainer's own account, so they can never
  self-approve; every release this pass needed either the GitHub UI or an admin
  override.


---

## November release pass (2026-11-14)

Prepared from the cloud sandbox (no council-site access; live evidence came from PR CI).
Nothing was merged or released without the maintainer's say-so. **Released as 0.173.6,
0.173.7 and 0.173.8** (outcome in "Release outcome" below).

### What was assembled

| PR | Branch | Contents | Release? |
|---|---|---|---|
| #2341 | `claude/fix-time-bomb-tests` | Orkney test fixtures relative to today; Broxbourne tests stub `check_postcode` | no (`test:`) |
| #2342 | `claude/november-deps` | 10 dependabot bumps (HA 2026.11.1, Pillow 13, soupsieve 4, cryptography 50, ...); #2297 dropped as superseded by #2339 | no (`chore:`) |
| #2343 | `claude/november-release` | 11 contributor PRs cherry-picked with authorship kept, plus my follow-ups (below) | yes (0.173.6) |
| #2344 | `claude/fix-legacy-url-regression` | `check_uprn` now raises (0.173.5), which broke the legacy stored-URL fallback in 8 scrapers | yes (0.173.7) |
| #2345 | `claude/lazy-holidays-import` | `holidays` imported inside `is_holiday()` instead of at import time of `common.py` | yes (0.173.8) |

#2343 must be merged with a **merge commit or rebase**, not a squash, or all contributor
authorship is lost (see playbook §6).

### Real defects found while reviewing (not reported by anyone)

- **Nightly unit job red since 12 Nov**: my own Orkney test had hardcoded future dates
  against code that filters past dates. A time bomb. Broxbourne tests hit api.postcodes.io.
- **`check_uprn` regression (#2294)**: 0.173.5 made it raise. Eight scrapers called it
  *before* falling back to a legacy `url` kwarg, so every stored-URL config broke.
- **`Exception(...)` built but never raised (Nuneaton, #2334)**: five sites. An unknown
  street returned an empty result, a failed street page crashed with `UnboundLocalError`.
  This is the "blank JSON report" in the issue.
- **Address matching that guesses**: Wolverhampton (number matched anywhere in the label,
  first address as fallback), Sevenoaks (#2305: `"40" in option.text` picks "140 ..." or
  nothing), Gedling (silent first match on ties), Newcastle (`parcels[0]` fallback). All
  now start-anchored, whole-word, and raise on no match or ambiguity. The same flaw is in
  every one of the six postcode-to-UPRN PRs (#2316-#2321), which is why they are not in.
- **Wolverhampton page layout**: outer `col-*` wrapper repeated its first service because
  every nested column was read; now only innermost columns.

### Issue triage (no external comments posted yet; all held for release time)

| Issue | Finding |
|---|---|
| #2294 | Fixed by #2344 (`Targets`, unverifiable offline) |
| #2335 | Fixed by #2345 plus environment advice |
| #2334 | Wolverhampton (#2310 + follow-up) and Nuneaton raise fix (in #2343) |
| #2305 | Sevenoaks matching fixed in #2343 |
| #2292 | **Not a bug.** HA's `get_color()` returns `"black"` for any bin type without an `icon_color_mapping` entry. Reply with a mapping example for `Green Recycling Bin` |
| #2327 | Chelmsford: #2332 deferred (see below) |
| #2322, #2249 | East Lindsey / Stockton: Turnstile, not solvable on the HA remote grid |
| #2293 | Sevenoaks log is from another integration (waste_collection_schedule) |
| #2303 | South Glos: council-side API error |
| #2298 | Wigan/Brent 502s: council-side, check nightly |
| #2240, #2238, #2228 | Reporter-confirmed or transient: close |
| #1881 | NE Derbyshire rewritten in 0.173.0: verify then close |
| #2253 | Burnley: needs live API data from someone with an address |
| #2329 | Carmarthenshire: probably the expected unavailable blue-bag sensor |

### Contributor PRs not taken, with reasons (draft feedback not yet posted)

#2316-#2321 (shared unsafe `match_address`; HA form still requires UPRN; residential test
data), #2309 East Cambridgeshire (28-day window down from 42, first-address fallback),
#2311 South Lanarkshire (breaks existing tests), #2312 Hyndburn (unverifiable API),
#2332 Chelmsford (edits generated `wiki/Councils.md`, RGB PDF parse with no fixture,
substring matching), #2252 Swansea (already fixed on master).

### Release outcome

Merged in this order, each bump checked before the next merge: #2341 (squash, `test:`),
#2342 (merge commit, `chore(deps):`), #2343 (merge commit, so contributor authorship is
kept), #2344 and #2345 (squash, `fix:`). `Release - Bump Version` succeeded for each and
`Release - Publish to PyPI` succeeded for 0.173.6, 0.173.7 and 0.173.8.

Things that went differently from the plan:

- **Two commit-message checks fail differently.** `lint.yml` disables `body-max-line-length`;
  `validate-release-ready.yml` (PR-only, "Validate Release Prerequisites") does not. A
  contributor's Lancaster commit body had a line over 100 characters and failed it, so it
  was re-worded (author kept) before merging. My own Sevenoaks title was 103 characters
  and failed both. Run commitlint locally with the *strict* config too.
- **Gedling test data**: replaced the contributor's home address with Gedling Civic Centre
  (NG5 6LU), with the maintainer's OK. Live CI could not be read per-council from the
  sandbox, so whether the portal lists that address is unconfirmed; swap it if the
  nightly Gedling test fails.
- **Contributor PRs closed with a credit comment** (they landed via the release branch,
  not as merged PRs): #2295, #2300, #2308, #2310, #2313, #2314, #2315, #2323, #2324,
  #2330, #2336. Dependabot #2270, #2271, #2301, #2302, #2325, #2326, #2339, #2340
  closed (landed via #2342).
- **Issues commented, left open until the reporter confirms**: #2294 (0.173.7), #2305,
  #2334 (0.173.6), #2335 (0.173.8). #2292 answered (HA's default colour is black unless
  `icon_color_mapping` has an entry for the bin type).
- **Review comments posted, PRs left open for the authors**: #2309, #2311, #2312,
  #2316-#2321, #2332 (what would make each mergeable; none of the six postcode-to-UPRN PRs
  has tests, and #2320's `input.json` doesn't even exercise the new lookup).
- **The Lancaster sensor rename** (single "Recycling" becomes "Recycling Red" and
  "Recycling Yellow") has no automated flag; the release page can't be edited from the
  sandbox, so a paragraph was handed to the maintainer to paste into the 0.173.6 release.
- **Reading CI**: the MCP `get_job_logs` call returns only the tail of a log and the blob
  URL it returns is blocked by the sandbox proxy, so per-council pytest results for a
  live integration run could not be read this time. Use the CI check conclusions plus a
  local run, and say so rather than implying live verification.

### Decisions for the maintainer

- ~~Gedling test data looked residential~~: replaced with the Civic Centre (see above).
- **Lancaster** splits "Recycling" into red and yellow: a breaking sensor rename for HA
  users. Release-note line. Pre-existing and unfixed: its address loop keeps the *last*
  match, not the first.
- Whether to rework #2316-#2321 around one tested helper.
- 14 councils still carry a stale `web_driver` in `input.json`; deliberately untouched.
- Still failing and needing a local look: St Helens (`[] should be non-empty`), Leicester
  and North Ayrshire (`JSONDecodeError`), Torbay (timeout).
- Canterbury moved to a new API that rejects unrecognised callers; unverifiable from CI.

### Lessons (also in playbook §12)

- A test that passes today against fixtures with a hardcoded future date will fail the
  night the clock passes it. Use dates relative to today.
- Mutation-test new tests: revert the fix and watch them fail. One Wolverhampton test
  passed with the guard removed because deduplication masked it.
- Dependabot bumps of HA's dev dependency pull a whole transitive set; apply the HA bump
  first and drop the PRs it supersedes.

## Local live pass (2026-11-28)

Run from a UK residential machine with Chrome 158. First local look at the 0.173.6 to 0.173.8
releases. Nothing was merged or released; the work is one branch (`claude/november-local-pass`)
for one PR, which must be merged with a **merge commit** to keep contributor authorship.

### Baseline

- `make unit-tests` on master was **not green**: 2 failures in `test_adur_and_worthing_councils.py`
  (year-less October fixtures; the parser rolls dates over 30 days old into 2027). The nightly
  unit job had been red since 26 Nov for the same reason. Fixed by contributor PR #2350.
- Live suite, 4 workers: **18 failed, 333 passed** (nightly of 28 Nov: 58 failed). All 18 also
  failed serially, so none was concurrency noise. 42 of the nightly's 58 pass locally, i.e. CI-IP
  blocks (including Canterbury, Lancaster, St Helens, Leicester, North Ayrshire).

### The 0.173.6 councils, checked live (output read, not just the schema)

Gedling, Canterbury, Wolverhampton, Nuneaton and Bedworth, Sevenoaks, Newcastle, Charnwood,
East Herts, East Suffolk, Torfaen, East Hampshire and Lancaster all return sensible data.
- Gedling's Civic Centre address is listed by the portal but returns only *Trade* bins.
- The four tightened address matchers (Gedling, Wolverhampton, Sevenoaks, Newcastle) resolve a
  valid number and raise on an invalid one, listing candidates (Wolverhampton: with no UPRN given).
- Nuneaton returns the whole year calendar including past dates; upcoming dates are present.
- East Hampshire emits a "Collection (bank holiday change)" type, and Liverpool's first Refuse
  date is 06/01/2026 (a past date). Both look pre-existing and were left alone.

### What went into the PR

Contributor commits, authorship kept (messages reworded only where commitlint required it):
#2350 Adur & Worthing test (Sean Stoube); #2354 Edinburgh/Thurrock/Greenwich schedules
(calmathan); #2349 Carmarthenshire separated recycling (Sean Stoube); #2348 Epping Forest new
lookup (James Radley); #2332 Chelmsford PDF calendar (Ethan John).

My commits, each live-verified serially with an offline test that was mutation-checked:

| Council | Cause | Fix |
|---|---|---|
| Arun | address select read before the page loaded | wait; anchored match |
| Ashfield | portal is a redirector; council page calls a JSON API | requests |
| Boston, East Lindsey, Stockton, Chichester, East Renfrewshire, Great Yarmouth | Cloudflare challenges the browser's form POST | curl_cffi, no browser |
| Cherwell | search page no longer renders results; returned `[]` | forms.cherwell.gov.uk, raises when empty |
| Midlothian | `headless=False` + stealth with no `$DISPLAY` | honour headless |
| Torbay | absolute XPath stale | partial link text |
| Cotswold, Forest of Dean, Guildford, West Oxfordshire | Salesforce shadow DOM | shared JS-driven helper |

Ashfield, Boston, Chichester, East Lindsey, East Renfrewshire, Great Yarmouth and Stockton lose
`web_driver` and the Turnstile/Xvfb wording in `input.json`. Every address matcher touched is now
start-anchored, whole-word and raises on none or several (the old code picked the last option, the
second item, the first address, or a substring).

### Not fixed

- **Halton**: reCAPTCHA v2 checkbox on the form. Deliberately not attempted.
- **Havering**: server sends no intermediate certificate (leaf issued 25 Nov). Needs a decision.
- **Burnley #2253**: the council moved "Find my Bin Day" behind a Salesforce login; the scraper's
  lookup is a partial legacy feed with no food waste. Not fixable without per-user credentials.

### Issues (nothing posted at the time of writing)

Reporter-confirmed: #2294 (Cheshire East on 0.173.8), #2305, #2334. #2335 only thanked us, so
unconfirmed. #2303 (South Glos), #2298 (Brent, Wigan) return data again. #2329 is not just an
unavailable sensor: Carmarthenshire changed its service (#2349). #2322 and #2249 were not
unsolvable after all: curl_cffi POSTs pass.

### Open contributor PRs

#2309, #2311, #2312, #2316-#2321 (InertiaUK) and #2252: no replies or commits since the 14 Nov
review. #2332 was updated by the author and is included above, except that its test address is
still residential (carried over from master).

### Needs the maintainer

Residential addresses still in public `input.json` (all on master already): Ashfield, Chichester,
East Renfrewshire, Great Yarmouth, Guildford, Cotswold, Chelmsford; West Oxfordshire looks
commercial; Cherwell, Torbay and Midlothian not checked.
Release-note lines for breaking changes: Carmarthenshire sensor names, Epping Forest (postcode to
UPRN), Lancaster (already known).

## Late December pass (28 Dec 2026)

Run locally on willow. 22 of the 24 open contributor PRs were consolidated.

Not taken: #2395 (Hyndburn: the new key was already on master, and the rest removed the
single-address case) and #2396 (Gedling: master already reads the portal without a browser).

### Fixed on top
- Trafford added (#2386), Hertsmere alternating weeks (#2375), Oxford blank date (#2389),
  East Cambridgeshire (#2404), the Home Assistant reconfigure form (#2377, #2373).
- Cheshire East returned only the next few jobs; it now reads the full year. Its live test
  passed throughout, because a short list is still a valid one.
- Found in review of the contributed code: Tower Hamlets recursed on every run; East
  Cambridgeshire and Torridge never fetched the new AchieveForms token.

### Still failing live, council side
- Forms closed over Christmas: Tower Hamlets, Hartlepool, Highland, Anglesey, Perth and
  Kinross, Stevenage, Cheshire West (says back on 29 Dec). Recheck these.
- Lookup blocked or down: Mid Devon, Milton Keynes, Bolsover.
- Lincoln and Plymouth: the form page gives no lookup token. Recheck.
- Burnley: behind a login.

### Follow-ups
- Address matching that can still take the wrong house: Brighton and Hove, St Helens,
  Greenwich, Moray.
- Midlothian's festive changes and Trafford's and Hertsmere's calendar layouts need
  rechecking next winter. Pendle has no offline test.
- Hertsmere's NARROW calendar is untested: no address on it was found.
