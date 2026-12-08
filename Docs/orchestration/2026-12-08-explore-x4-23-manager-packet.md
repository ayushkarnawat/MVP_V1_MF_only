# Antigravity packet X4-23: Fund Manager tab: one profile card per manager, track record during tenure (S18)

**READY** (8 Dec 2026). Cut from `batch/x4` at `d649db50` or later. The red tests are merged there (H4-RT3: commit `a6bc0acc`, merge `04952c41`), the copy object `exploreManagerCopy` exists with an exact-match test, and the owner approved every NEW string on 8 Dec; Q1 (no photo or LinkedIn note) is decided and copied below. Backend merged: X4-11 `GET /explore/funds/{id}/manager`. S18 is a real drawing of this tab, so nothing here is composed. **This card has no dependency on another card** (it does not use `TermTip`). The Fund Manager tab stays hidden (`ready: false` in `fundTabs.ts`) until Claude flips it at integration; **this card mounts its block in the Fund Manager panel and does not touch `fundTabs.ts`.** Read "Open points" at the end of section 6 before you start.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-manager`. Branch: `ag/x4-manager`. New folder and project. Cut from `batch/x4`.

## 1. Status and parent
Plan card X4-23 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-mgr-`. Red-test handoff `Docs/orchestration/2026-12-08-explore-h4-rt3-risk-manager-facts-tests-handoff.md` (cases G1 to G8, H1 to H4, mount M2 and M4); if this packet and a test disagree, the test wins and you report it. Backend merged on `batch/x4`: X4-11 `GET /explore/funds/{id}/manager` (service `backend/app/services/explore/manager.py`; golden `manager.json`; name, role, start date, tenure, the count of other funds, qualifications where a factsheet states them, and one track-record row per fund the manager runs; **no photo, social or biography field exists**, Q19). Foundation (merged, read-only): api `getFundManager(schemeId, signal?)`, types `ManagerSection`, `Manager`, `TrackRecord`, `ManagerBenchmark`, `ManagerUnavailable`, schema `managerSchema`, fixture `fixtures/manager.json` (byte copy of the backend golden), `monthLabel` from `components/MonthPicker.tsx`, `initialsOf` from `@/features/individual-fund/fundFormat`, `formatPercent` and `formatDate` from `@/lib/format`. **Out of this card:** S18's numbered notes (design commentary), S18's photo-and-LinkedIn note (Q1 decided, owner 8 Dec: dropped, because Q19 says no photo, LinkedIn or bio and the note promises a feature we do not build), total experience (no source: it always reads "Data unavailable"), making the tab visible, and any score or rank.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S18 | 1 | `Docs/orchestration/explore-mockups/S18/01-fund-manager-tab.html` | `Docs/orchestration/explore-mockups/S18/01-fund-manager-tab.png` | `Docs/orchestration/explore-mockups/S18/01-fund-manager-tab.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: the content of the Fund Manager tab (panel `#ex-fund-panel-fund-manager`) of `/explore/funds/:schemeId`, `ExploreFundPage.tsx`. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY these regions of S18 state 1, everything under the tab bar:

| Part | Taken from | How |
|---|---|---|
| Manager profile card | S18: the first `div.m-card` of `div.m-two` (inline `grid-template-columns: 1fr 1.2fr`): `div.m-ch` (`h3` name, `span.m-sub` "from factsheets"), an avatar row (`i.lg.xl` initials, `b` name, `p.m-note` role), `div.m-kv` of four label and value pairs | `ManagerCard`: **one block per manager** in the API's order; each block's left card is this profile card |
| Facts | S18: `div.m-kv` ("Managing this fund since", "Other funds managed", "Total experience", "Education, past firms") | four rows in that order |
| Track record card | S18: the second `div.m-card`: `div.m-ch` ("Track record during tenure", "vs benchmark, annualised"), four grid rows (`span` fund, `div.m-bar` with a coloured `i`, `b` signed value), `p.m-note` "Bar = years managed on each fund." | `TrackRecord`: one row per fund the manager runs, in the API's order, in the block's right card |

**Not built, render nothing for:** the photo and LinkedIn note (`p.m-note` under the facts; Q1 decided), the Simple/Detailed switch and the tab bar, the shell, the numbered note markers, any photo, image or link (Q19), a biography, a score or rank, the track record's fund returns (`fund_return_pct`, `benchmark_return_pct`), the fund names and the measurement window dates of the track rows (only the clipped-window sentence uses a date), the benchmark key.

### S18 state 1

```text
Strings:
Home
Portfolio
Explore
Liabilities
Planning
Profile
Help & Support
Ask Mira
+ Add data
Ask Mira
Family Combined ▾
☾
Explore › Flexi Cap ›
Meridian Flexi Cap Fund
ME
Meridian Flexi Cap Fund
Direct
Growth
Flexi Cap
Meridian Mutual Fund
☆ Add to watchlist
+ Add to compare
Overview
Portfolio
Performance
Risk
AUM & Flows
Fund Manager
Expenses
News
Scheme Details
Simple
Detailed
Example Manager
from factsheets
EM
Example Manager
Fund manager, Meridian Mutual Fund
Managing this fund since
Apr 2019 (7.6 yrs)
Other funds managed
3
Total experience
Data unavailable
Education, past firms
Data unavailable
Photo and LinkedIn link only where the manager or fund house permits and we can verify them.
1
Track record during tenure
vs benchmark, annualised
Flexi Cap
+3.1%
Large Cap
+1.4%
Focused
−0.6%
Value
+2.2%
Bar = years managed on each fund.
2

Elements:
div.m-wrap |
div.m-app.h780 |
div | display:flex; gap:10px; min-width:0
div.m-side |
span |
span |
span.on.nw |
span |
span |
span.off |
span.off |
div | flex:1; min-width:0
div.m-topbar |
span.m-in.sp | flex:1; max-width:240px; display:flex; gap:6px; align-items:center
span.m-sic |
span.m-btn.ol |
span.m-btn.ol |
span.m-sel |
span.m-ico |
div | margin-top:12px
div.m-crumb |
b |
div.m-title |
div.l |
i.lg.xl | background:#2563EB
div |
h1 | font-size:16px
div.m-tags |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
div | display:flex; gap:6px
span.m-btn.ol |
span.m-btn.ol |
div.m-tabs |
div.m-tl |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp.on |
span.m-tp |
span.m-tp |
span.m-tp |
span.m-seg |
span.on |
span |
div.m-two | grid-template-columns:1fr 1.2fr
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:flex; gap:10px; align-items:center
i.lg.xl | background:#7C3AED
div |
b |
p.m-note |
div.m-kv | margin-top:8px
span |
span |
span |
span |
span |
span |
span |
span |
p.m-note | margin-top:6px
i.mn |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
div | display:grid; grid-template-columns:80px 1fr 34px; gap:6px; align-items:center; font-size:9.5px; margin:4px 0
span |
div.m-bar | position:relative; margin:0
b | text-align:right
p.m-note |
i.mn |

Notes:
1. What exists today: name, role and the date they started on each fund, for funds whose house publishes it (10 houses need a hand import, 5 publish nothing). Everything marked Data unavailable is new data (Q19).
2. Track record. Needs other funds by manager name: a query by name, because no manager master table exists.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). **The strings come from the exported object `exploreManagerCopy` at the end of the file (not a namespace of `exploreCopy`), merged by H4-RT3 with an exact-match test; read the file for the exact text. Never type a string literal into a component.** The only literal allowed is the dash `—` where a rule below says so. A placeholder is a brace name filled with `.replace("{x}", value)`.

**Mockup strings, in `exploreManagerCopy` (import as `copy`):** `source` "from factsheets, {month}" (S18's sub-line "from factsheets"; `{month}` is `monthLabel(reference_period)`); `facts.since` "Managing this fund since", `facts.others` "Other funds managed", `facts.experience` "Total experience", `facts.education` "Education, past firms" (the four row labels, in this order); `sinceValue` "{month} ({years} yrs)" (S18 "Apr 2019 (7.6 yrs)"; `{month}` is `monthLabel(managing_since)`, `{years}` is `tenure_years` as sent); `dataUnavailable` "Data unavailable"; `trackTitle` "Track record during tenure"; `trackSub` "vs benchmark, annualised"; `trackCaption` "Bar = years managed on each fund."; `roleLine` "{role}, {amc}" (S18 "Fund manager, Meridian Mutual Fund").

**NEW strings, owner-approved 8 Dec (all exist in `exploreManagerCopy`; no drawing contains them):** `qualificationsAsOf` "as of {date}" (`{date}` is `formatDate(qualifications_as_of)`); `thisFund` "This fund"; `trackChartName` (the one `role="img"`'s accessible name, never drawn); `trackReasons.since_unknown|tenure_not_started|no_price_history|tenure_under_1_year|no_category_benchmark|benchmark_history_short|benchmark_stale`; `clipped` "Measured from {date}, when our price history starts."

**Existing keys elsewhere:** `exploreCopy.states.managerMissing` ("Manager details not available yet."), the text of the unavailable state; `exploreCopy.tabs.fundManager` ("Fund Manager"), used only as the `label` of the shared `SectionState` ("Loading Fund Manager", "Couldn't load Fund Manager."). The Retry button text comes from `SectionState`. The initials come from `initialsOf(name)`, never typed.

**NEW key requests: none.** A string you need that has no key is left out and listed under "strings flagged NEW" in your report.

Numbers and names: the manager's name, role, tenure and qualifications are printed exactly as the API sends them; dates `formatDate`; months `monthLabel` (`components/MonthPicker.tsx`); each excess return is `formatPercent(excess_pts, { digits: 1, signed: true })` (the golden gives `+4.0%`, `+3.0%`).

## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): `components/ManagerCard.tsx` (named export `ManagerCard`, props exactly `ManagerCardProps` from the read-only `ManagerCard.props.ts`: `{ schemeId: string; amcName: string | null }`) and `components/TrackRecord.tsx` (named export `TrackRecord`, props exactly `TrackRecordProps` from `TrackRecord.props.ts`: `{ records: readonly TrackRecordData[] }`; import the data type as `import type { TrackRecord as TrackRecordData } from "../types"`). Edit `ExploreFundPage.tsx` for the mount only (end of this section). Use the inline-style pattern of `components/FundFactsBand.tsx` (read it; titles `h2` as there).

### ManagerCard (the Fund Manager tab's content)
**Fetching.** `useFundSection<ManagerSection>(signal => getFundManager(schemeId, signal), [schemeId])` from `@/features/individual-fund/useFundSection` (import `getFundManager` by name from `../api`: the tests spy on the module and check the call is exactly `(schemeId, AbortSignal)`). It aborts on a new `schemeId`, refetches, and its `retry` refetches. Import the data type as `import type { ManagerSection }`.

**Root.** `div` `data-testid="ex-mgr-card"`, **always rendered**, `display: grid`, gap `--space-4`, holding exactly one of:
- Loading: `div` `ex-mgr-loading` wrapping `<SectionState status="loading" label={exploreCopy.tabs.fundManager}>` (from `@/features/individual-fund/components/SectionState`). No profile, no figure.
- Failure: `div` `ex-mgr-error` wrapping `<SectionState status="error" label=... onRetry={section.retry}>`; Retry refetches. The rest of the panel is unaffected.
- Unavailable (reason `no_manager_data`; also a ready answer with an empty `managers` list): one `p` `ex-mgr-unavailable` holding exactly `exploreCopy.states.managerMissing`. No profile, no figure.
- Ready: one block per entry of `managers`, **in the API's order, never sorted**.

**One block** (an `article`, `data-testid="ex-mgr-person"`; `display: grid`, columns `1fr 1.2fr` from 1024 px, stacked below, gap `--space-3`) holds two cards: the profile card on the left and `<TrackRecord records={manager.track_record} />` on the right.

**Profile card** (a card, `section`):
- header: an `h2` `ex-mgr-name` with exactly the manager's `name` (it is the block's one heading with that name); a sub-line `span` `ex-mgr-source` with exactly `copy.source` with `{month}` = `monthLabel(reference_period)` (one per manager, as the test reads it inside each block);
- the identity row (flex, gap `--space-3`, as the drawing's avatar row): the initials avatar, a `span` `ex-mgr-initials` with exactly `initialsOf(name)` (circle, `--ui-card` background, `--ui-text`, bold caption text; **not an `img`**, `aria-hidden="true"`); beside it a `b` repeating the name (as drawn, `aria-hidden="true"`, no test id; Open point 2) and a `p` `ex-mgr-role` (caption, muted): when `amcName` is not null exactly `copy.roleLine` with `{role}` = `manager.role` and `{amc}` = `amcName`; when `amcName` is null exactly `manager.role` alone; when `manager.role` is null the role line is omitted (Open point 5);
- the facts: a `dl` (two columns, label left in muted caption, value right in body-medium weight, gap `--space-1` by `--space-3`) of **four** rows, each a `div` `data-testid="ex-mgr-fact"` with `data-key` `since`, `others`, `experience`, `education` in that order, holding a `dt` with exactly `copy.facts[key]` and a `dd` that holds a `span` `ex-mgr-fact-value` and, where listed, a separate `span` `ex-mgr-fact-note` (never inside the value element):
  - `since`: value `copy.sinceValue` with `{month}` = `monthLabel(managing_since)` and `{years}` = `tenure_years`, or `—` when `managing_since` or `tenure_years` is null (Open point 4);
  - `others`: value `String(other_funds_count)` (a count of `0` prints `0`: it is a real count, not a missing figure);
  - `experience`: value always exactly `copy.dataUnavailable` (`total_experience` is null for every manager);
  - `education`: value the manager's `qualifications` as sent, with the note exactly `copy.qualificationsAsOf` with `{date}` = `formatDate(qualifications_as_of)` **only when `qualifications` and `qualifications_as_of` are both not null**; when `qualifications` is null (reason `not_in_factsheet` or `no_source`) the value is exactly `copy.dataUnavailable` and there is **no note element**.
- Nothing else: no photo, no image, no link, no biography, no social handle. The card's text must not contain "linkedin", "photo" or "bio".

### TrackRecord (a card inside each block)
- **Root:** a `figure` `data-testid="ex-mgr-track"` (margin 0, a card). Header (inside the figure, outside the `role="img"` element): `h2` exactly `copy.trackTitle` and a sub-line `span` exactly `copy.trackSub`.
- **Chart:** exactly one element with `role="img"` and `aria-label` = `copy.trackChartName` (the **only** `role="img"` in the figure), wrapping the rows. A `figcaption` with exactly `copy.trackCaption`, inside the figure. Render nothing at all (`null`) when `records` is empty.
- **Rows:** one `div` per record, **in the API's order, never sorted**, `data-testid="ex-mgr-track-row"`, `data-scheme-id={scheme_id}`, `data-years={tenure_years}` **only when `tenure_years` is not null** (omit the attribute otherwise), `data-this-fund="true"` **only when `is_this_fund` is true** (omit the attribute otherwise). A row is a grid of three columns (`minmax(0, 1fr)` `minmax(0, 2fr)` `auto`, gap `--space-2`, caption size, as the drawing's `80px 1fr 34px`):
  1. the label: a `span` with exactly `category_label`; for the row where `is_this_fund` is true, after it a small chip `span` with exactly `copy.thisFund` (`--ui-card` background, `--ui-text-muted`, pill radius);
  2. the bar: a track (`--ui-divider` fill, height `--space-2`, radius `999px`) with one fill whose width is `tenure_years` divided by the largest `tenure_years` among this figure's rows (display arithmetic only, scale from zero, nothing when `tenure_years` is null or the largest is 0); fill colour `--pos` when `excess_pts` is above 0, `--neg` when it is below 0, `--c3` when it is 0 or null (the drawing's bar: years managed, coloured by sign of the excess);
  3. the value: a `b` `ex-mgr-track-value`, right-aligned, exactly `formatPercent(excess_pts, { digits: 1, signed: true })`; a null `excess_pts` gives exactly `—`. `data-tone="pos"` (colour `--pos-text`) or `data-tone="neg"` (`--neg-text`) on this element **only when the excess is not 0**: its text then always starts with `+` or `-`.
  - Below the three columns, full width (`grid-column: 1 / -1`), caption muted, only when they apply: a `span` `ex-mgr-track-reason` with exactly `copy.trackReasons[reason]` **only when `reason` is one of the seven keys** (an unknown reason string prints nothing: the dash only, and the reason string must not appear anywhere in the row); a `span` `ex-mgr-track-clipped` with exactly `copy.clipped` with `{date}` = `formatDate(window_start)` **only when `window_clipped` is true and `window_start` is not null**.

### Mount (this card edits `ExploreFundPage.tsx`, nothing else outside the two new files)
In the panel loop (`READY_TABS.map((tab) => ...)`), add one import (`ManagerCard`) and one branch next to the existing `overview` branch:
`{tab.key === "fund-manager" && activeTab === "fund-manager" && <ManagerCard schemeId={schemeId} amcName={ctx.summary.scheme.amc_name} />}`
Both values are in scope (`schemeId` from `useParams`, `ctx` from the frame callback; `summary.scheme.amc_name` is the fund house's name). The card mounts only while its tab is active, as the News card does (Open point 8). Do not change `READY_TABS`, the tab bar, the `hidden` rule, the overview branch or `fundTabs.ts`. Other cards edit this file too: one import and one branch, nothing else.

**Test ids (all):** `ex-mgr-card`, `ex-mgr-person`, `ex-mgr-name`, `ex-mgr-initials`, `ex-mgr-role`, `ex-mgr-source`, `ex-mgr-fact`, `ex-mgr-fact-value`, `ex-mgr-fact-note`, `ex-mgr-unavailable`, `ex-mgr-loading`, `ex-mgr-error`, `ex-mgr-track`, `ex-mgr-track-row`, `ex-mgr-track-value`, `ex-mgr-track-reason`, `ex-mgr-track-clipped`.

**Payload** (`ManagerSection`, golden `backend/tests/golden/explore/manager.json`, byte copy in `fixtures/manager.json`): `status "ready"`, `scheme_id`, `as_of`, `computed_at`, `reference_period` (a date), `source "factsheet"`, `managers[]` (`name`, `role` (nullable), `managing_since`, `tenure_years`, `total_experience` (always null), `total_experience_reason`, `qualifications`, `qualifications_reason`, `qualifications_as_of`, `other_funds_count`, `track_record[]`); a track record row has `scheme_id`, `name`, `category`, `category_label`, `is_this_fund`, `managing_since`, `tenure_years`, `window_start`, `window_end`, `window_clipped`, `fund_return_pct`, `benchmark_return_pct`, `excess_pts`, `benchmark`, `reason`. The golden has two managers (Asha Rao with five track rows, Vikram Shah with qualifications missing). A field this packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| call | `fixtures/manager.json` (golden), `amcName` "Meridian Mutual Fund" | one call `getFundManager(id, AbortSignal)` | none |
| ready | the golden | two blocks in API order: Asha Rao, then Vikram Shah | S18 |
| identity | the golden | name as heading, initials, "from factsheets, Oct 2026", role line "Fund Manager, Meridian Mutual Fund" | S18 |
| no fund house | `amcName` null | role line is the role alone | NEW wording |
| facts | the golden, first manager | "Managing this fund since Dec 2025 (1.0 yrs)", "Other funds managed 4", "Total experience Data unavailable", "Education, past firms MBA (Finance); CFA" with "as of 31 Oct 2026" under it | S18 |
| education missing | second manager (`not_in_factsheet`), variant `no_source` | "Data unavailable", no note | S18 "Data unavailable" |
| since unknown | variant `managing_since: null`, `tenure_years: null` | the dash | none |
| track record | the golden, first manager | "Track record during tenure", "vs benchmark, annualised", five rows; first row "Flexi Cap" with "This fund" and `+4.0%`, second "Large Cap" `+3.0%`; bars as long as the years managed; caption "Bar = years managed on each fund." | S18 |
| no benchmark, under a year, start unknown | the golden's rows three to five | `—` and the reason sentence under the row | NEW wording |
| other reasons | variants `tenure_not_started`, `no_price_history`, `benchmark_history_short`, `benchmark_stale` | `—` and the reason sentence; an unknown reason string shows `—` only | NEW wording |
| clipped window | variant `window_clipped: true`, `window_start: "2023-01-02"` | "Measured from 02 Jan 2023, when our price history starts." under that row | NEW wording |
| no photo, no links | the golden | no image, no link, no "linkedin", "photo" or "bio" text | S18 note dropped (Q1) |
| unavailable | `{ status: "unavailable", reason: "no_manager_data" }` | "Manager details not available yet.", no block | existing S8 wording |
| loading | pending call | skeleton inside the card (`ex-mgr-loading`), a sibling stays, no `figure` | none |
| failed | rejected call | error with Retry inside the card (`ex-mgr-error`); Retry calls again; a new scheme id calls again | none |
| no score or rank | any | the card text has neither word and no `ex-score-` element | none |
| stale, no disclosure, month not held | not applicable (the only date is the factsheet month, shown in each block's sub-line) | none | none |

**Open points (regions the mockup draws that have no data, and decisions of this packet; nothing here blocks the card):**
1. **The rows sit inside the one `role="img"`.** Test H1 wants exactly one image named `trackChartName` and five rows inside the figure. A screen reader therefore hears the chart's name for the whole list, not each row's numbers (the name cannot carry them: the test compares it exactly). Sighted users get every figure in text. If the owner wants the rows read aloud, the test and the one image change together.
2. **The name appears twice, as drawn.** S18 prints the name as the card title and again beside the avatar. The title is the heading (and the one `ex-mgr-name`); the second copy is `aria-hidden`.
3. **Hidden, no copy:** S18's photo-and-LinkedIn note (Q1 decided, dropped); the fund return and benchmark return of each track row; the fund's name and the window dates of each track row; the benchmark key; the factsheet `source` word. Total experience always reads "Data unavailable" because no source holds it (the test requires the row).
4. **Tenure needs both fields.** `sinceValue` has two placeholders, so the row shows a dash unless both `managing_since` and `tenure_years` are present.
5. **A manager with no role** gets no role line (a fund house alone would be an invented title). The golden has none such.
6. **The sub-line repeats per manager.** "from factsheets, Oct 2026" appears in each block, because the test reads it inside each block.
7. **Layout.** S18 declares two columns (`1fr 1.2fr`); the drawing shows them stacked only because its note markers sit between the cards. What is built is two columns from 1024 px, stacked below, per manager. The drawing's per-person avatar colour (a hex) is not built: the avatar is `--ui-card` with `--ui-text`; its size is `--space-8` (the drawing's 36 px has no token, listed as a named difference).
8. **Lazy mount (for Claude).** The card mounts only while the Fund Manager tab is active (as X4-24's News card). The mount test passes either way. If Claude prefers every panel to mount at once, change one condition at integration.
9. **Bar scale per figure.** Each track-record figure scales its bars to its own longest tenure, so two managers' bars are not comparable with each other (the row's years are in `data-years`, and the bar answers "how long here", not "how good").

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below). The drawing's profile card is 555 px wide and 182 px high (the facts grid `m-kv` 523 x 68 px, two columns, gap 4 px by 10 px: `--space-1` by `--space-3`), the track-record card is 555 x 133 px; each track row is a grid of 80 px, one flexible column and 34 px with a 7 px bar (`--space-2`, pill radius) and 9.5 px text (caption role). The drawing's two cards sit one above the other only because of its numbered note markers; the declared grid is two columns (`1fr 1.2fr`), which is what is built from 1024 px, stacked below. Cards: `--ui-elevated` background, `1px solid var(--ui-border)`, radius `--radius-lg` (drawing 18 px), padding `--space-4`; the card header is a title and a sub-line on one baseline with `--space-2` between them; gap between the blocks `--space-4`, between the two cards of a block `--space-3`.

Type by role, never by size: labels, notes, sub-lines, track labels and values are the caption role (`--ui-text-muted` for labels, notes and sub-lines); fact values and the track value are body-medium weight; the name `b` beside the avatar is body-medium; card titles are `h2` as in `FundFactsBand`. All sizes, colours, radii and spacing map through the token map (section 7); the pill radius `999px` is the one allowed literal.

### S18 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 346 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 244 | 555 | 182 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 446 | 555 | 133 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 530 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-kv | 191 | 325 | 523 | 68 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 523 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 460 | 523 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| c | 180 | 17 | 327 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 537 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 565 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-btn ol | 1180 | 148 | 112 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-btn ol | 1298 | 148 | 109 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-pill | 399 | 160 | 122 | 23 | 9.5px 700 | rgb(113, 113, 113) | rgb(255, 255, 255) | 99px |
| m-sel | 1258 | 70 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-seg | 1295 | 201 | 105 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 99px |
| m-tp | 696 | 201 | 87 | 24 | 10px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 10px |

## 9. Accessibility and keyboard

Every control is a real element with a visible label; the focus ring is the live token `--ui-focus` (the card has no control except Retry in the error state); the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. Each block is an `article` whose `h2` is the manager's name; the facts are a `dl` of `dt` and `dd` pairs; the avatar and the repeated name are `aria-hidden`. The loading region is `role="status"` and the error region `role="alert"` (the shared `SectionState`). Colour is never the only carrier of meaning: every excess figure starts with `+` or `-`, a bar's colour repeats the sign that is already in the text, and a missing figure is a real `—` with its reason in words. Any element you give a `data-tone` attribute must contain one of `+ - − ▲ ▼ = ≠` in its text (the tests check it). The track-record figure holds exactly one `role="img"` named by the copy and one `figcaption`; Open point 1 states what that costs a screen-reader user.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT3, **merged on `batch/x4`**, commit `a6bc0acc`, merge `04952c41`; read-only for you): `components/ManagerCard.test.tsx` (G1 to G8), `components/TrackRecord.test.tsx` (H1 to H4) and mount cases M2 and M4 of `ExploreFundPage.x4rt3.mount.test.tsx`; the `exploreManagerCopy` copy test already passes. Fixture (read-only): `fixtures/manager.json`; every variant (missing qualifications, unknown tenure, other reasons, a clipped window, the unavailable answer) is built inside the test from a `structuredClone` of the golden and checked with `managerSchema`.

Named proofs (read the tests for the exact assertions): the call is `(id, AbortSignal)`; two blocks in API order, each with the name as a heading, the initials, the source month and the role line (with and without a fund house); four facts in order with the exact values, the dash for an unknown tenure, "Data unavailable" for experience, the dated qualifications note and no note when qualifications are missing for either reason; no image, no link and no "linkedin", "photo" or "bio" text; the unavailable sentence with no block; loading and failure stay inside the card and keep a sibling (no `figure`), Retry calls again, a new scheme id calls again; no "score" or "rank"; the track-record figure (title, sub-line, one image named `trackChartName`, the caption, five rows in API order with their category labels, `data-years` omitted when null, `data-this-fund` only on the fund's own row with its chip, signed values); every known reason sentence and the dash-only unknown reason; the clipped-window sentence with the formatted date; every non-dash value starts with `+` or `-`. Mount M2: pressing the tab named `exploreCopy.tabs.fundManager` puts `ex-mgr-card` inside `#ex-fund-panel-fund-manager`.

**In your branch only M2 of the mount file can pass** (M1 needs X4-20, M3 needs X4-25), and **M4 stays red** (it also needs the risk plan sub-line from X4-20): report both, never fake the siblings. The other cards' red tests are on your branch too and fail because their components do not exist: ignore them, never fix them. `ExploreFundPage.test.tsx` must stay green after your mount edit.

## 11. Allowed and forbidden files

Allowed to create (under `frontend/src/features/explore/components/`): `ManagerCard.tsx`, `TrackRecord.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one branch). Allowed to import, read-only: `@/features/individual-fund/components/SectionState`, `@/features/individual-fund/useFundSection`, `@/features/individual-fund/fundFormat` (`initialsOf`), `./MonthPicker` (`monthLabel`), `../api`, `../types`, `../exploreCopy`, `@/lib/format`. Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract**, `ExploreFundPage.x4rt3.mount.test.tsx`, `exploreCopy.test.ts`, `exploreCopy.ts` (the copy objects are there: import them, never edit them), `exploreTerms.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `fundTabs.ts` (the tabs' `ready` flags are Claude's flip at integration; the mount test mocks them), `components/SortableTable.tsx` and the other shared table pieces, `components/MonthPicker.tsx` (import `monthLabel` only), `components/OverviewTab.tsx`, `useExploreSection.ts` and the other foundation files, the fixtures (`fixtures/**`), `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import `SectionState` and `useFundSection` only; never edit), `frontend/src/components/info/**` (import `InfoPopover` only), `backend/**`, every other card's component and any existing screen. A string, type, helper or file you need and cannot find is reported, not added; a file you need outside the list is reported, not edited.

## 12. Commands

Only these, in the lane `ag-explore-x4-manager`: `wave-fe-check.sh ag-explore-x4-manager test src/features/explore/components/ManagerCard.test.tsx src/features/explore/components/TrackRecord.test.tsx src/features/explore/ExploreFundPage.x4rt3.mount.test.tsx src/features/explore/ExploreFundPage.test.tsx` (first run it before you write code to show the red tests; expected at the end: green except mount cases M1, M3 and M4); `wave-fe-check.sh ag-explore-x4-manager types` (the only errors allowed are TS2307 "cannot find module" in test files of **other** cards; none in your files); `wave-fe-check.sh ag-explore-x4-manager lint src/features/explore/components/ManagerCard.tsx src/features/explore/components/TrackRecord.tsx src/features/explore/ExploreFundPage.tsx`; and `wave-fe-check.sh ag-explore-x4-manager build` at the end. Do not run the whole `src/features/explore` folder: your branch holds the other cards' red tests. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-23
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-manager (branch ag/x4-manager, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass (TrackRecord.tsx first, then ManagerCard.tsx, then in ExploreFundPage.tsx only the one import and one branch in section 5; never touch fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet, but a red test wins over the mockup (the packet names where); if the mockup and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only (map every value through token-map.md). Every visible string comes from exploreManagerCopy (and exploreCopy.states.managerMissing and exploreCopy.tabs.fundManager) by key: never type a string literal into a component; a string with no key is left out and reported. No photo, image, link or biography anywhere (Q19). Keep each filled string as one text node in its own element, show a dash (never 0) for a missing figure, never sort or re-order the API's lists, and give no element a data-tone attribute unless its text carries a sign or arrow.
```

## Appendix A. Reference markup (verbatim, light)

### S18 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp on">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-two" style="grid-template-columns:1fr 1.2fr"><div class="m-card" ><div class="m-ch"><h3>Example Manager</h3><span class="m-sub">from factsheets</span></div><div style="display:flex;gap:10px;align-items:center"><i class="lg xl" style="background:#7C3AED">EM</i><div><b>Example Manager</b><p class="m-note">Fund manager, Meridian Mutual Fund</p></div></div><div class="m-kv" style="margin-top:8px"><span>Managing this fund since</span><span>Apr 2019 (7.6 yrs)</span><span>Other funds managed</span><span>3</span><span>Total experience</span><span>Data unavailable</span><span>Education, past firms</span><span>Data unavailable</span></div><p class="m-note" style="margin-top:6px">Photo and LinkedIn link only where the manager or fund house permits and we can verify them.</p></div><i class="mn">1</i><div class="m-card" ><div class="m-ch"><h3>Track record during tenure</h3><span class="m-sub">vs benchmark, annualised</span></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Flexi Cap</span><div class="m-bar" style="position:relative;margin:0"><i style="width:66%;background:var(--a-pos)"></i></div><b style="text-align:right">+3.1%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Large Cap</span><div class="m-bar" style="position:relative;margin:0"><i style="width:30%;background:var(--a-pos)"></i></div><b style="text-align:right">+1.4%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Focused</span><div class="m-bar" style="position:relative;margin:0"><i style="width:14%;background:var(--a-neg)"></i></div><b style="text-align:right">&minus;0.6%</b></div><div style="display:grid;grid-template-columns:80px 1fr 34px;gap:6px;align-items:center;font-size:9.5px;margin:4px 0"><span>Value</span><div class="m-bar" style="position:relative;margin:0"><i style="width:48%;background:var(--a-pos)"></i></div><b style="text-align:right">+2.2%</b></div><p class="m-note">Bar = years managed on each fund.</p></div><i class="mn">2</i></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>What exists today: name, role and the date they started on each fund, for funds whose house publishes it (10 houses need a hand import, 5 publish nothing). Everything marked Data unavailable is new data (Q19).</li><li>Track record. Needs other funds by manager name: a query by name, because no manager master table exists.</li></ol>
```
