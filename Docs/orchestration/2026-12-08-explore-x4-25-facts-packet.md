# Antigravity packet X4-25: Scheme Details tab: scheme facts, exit load slabs, general tax text (S20)

**READY** (8 Dec 2026). Cut from `batch/x4` at `d649db50` or later. The red tests are merged there (H4-RT3: commit `a6bc0acc`, merge `04952c41`), the copy object `exploreSchemeFactsCopy` exists with an exact-match test, and the owner approved every NEW string on 8 Dec; Q3 (no tax rates) is decided and copied below. Backend merged: X4-13 `GET /explore/funds/{id}/scheme-details`. S20 is a real drawing of this tab, so nothing here is composed. **This card has no dependency on another card** (it does not use `TermTip`). The Scheme Details tab stays hidden (`ready: false` in `fundTabs.ts`) until Claude flips it at integration; **this card mounts its block in the Scheme Details panel and does not touch `fundTabs.ts`.** Read "Open points" at the end of section 6 before you start.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-facts`. Branch: `ag/x4-facts`. New folder and project. Cut from `batch/x4`.

## 1. Status and parent
Plan card X4-25 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-facts-`. Red-test handoff `Docs/orchestration/2026-12-08-explore-h4-rt3-risk-manager-facts-tests-handoff.md` (cases D1 to D9, X1 to X3, T1 to T5, mount M3); if this packet and a test disagree, the test wins and you report it. Backend merged on `batch/x4`: X4-13 `GET /explore/funds/{id}/scheme-details` (service `backend/app/services/explore/scheme_details.py`; golden `scheme_details.json`; facts extracted from the fund's own documents, each fact `known` or `unknown`; the tax block comes from the CA's dated rule table). Foundation (merged, read-only): api `getSchemeDetails(schemeId, signal?)`, types `SchemeDetails`, `Identity`, `FactsReady`, `FactsUnavailable`, `Fact`, `ExitLoadValue`, `ExitLoadSlab`, `LatestSource`, `TaxReady`, `TaxUnavailable`, schema `schemeDetailsSchema`, fixture `fixtures/scheme_details.json` (byte copy of the backend golden), `formatDate`, `formatRupees` and `formatPercent` from `@/lib/format`. **Out of this card:** S20's numbered notes (design commentary), the "Documents" row and its links (no payload carries a document link), the riskometer (the facts band already shows it; the payload's `riskometer` is not used here), tax rates, section numbers and the exemption amount (Q3 decided: none shown), making the tab visible, and any score or rank.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S20 | 1 | `Docs/orchestration/explore-mockups/S20/01-scheme-details-tab-exit-load-and-tax.html` | `Docs/orchestration/explore-mockups/S20/01-scheme-details-tab-exit-load-and-tax.png` | `Docs/orchestration/explore-mockups/S20/01-scheme-details-tab-exit-load-and-tax.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own: the content of the Scheme Details tab (panel `#ex-fund-panel-scheme-details`) of `/explore/funds/:schemeId`, `ExploreFundPage.tsx`. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY these regions of S20 state 1, everything under the tab bar:

| Part | Taken from | How |
|---|---|---|
| Scheme details card | S20: the first `div.m-card` of `div.m-two` (inline `grid-template-columns: 1.2fr 1fr`): `div.m-ch` (`h3` "Scheme details", `span.m-sub` "source: scheme information document"), `div.m-kv` of label and value pairs | `SchemeFacts`: the left card, six rows (Launch date, Benchmark, Min. lumpsum / SIP, Lock-in, Redemption paid in, Objective), the source and "as of" date in the sub-line |
| Exit load card | S20: the first `div.m-card` of the right column (`h3` "Exit load", an empty `span.m-sub`, `table.m-t`: Redeemed and Load) | `ExitLoadSlabs`: one row per slab, plus its effective date |
| Taxation card | S20: the second `div.m-card` of the right column (`h3` "Taxation", `span.m-sub` "general; rates by holding period", `table.m-t`: Held and Treatment, `p.m-note` disclaimer) | `TaxText` |

**Not built, render nothing for:** the "Documents" row (`SID · KIM · Factsheet`: no payload carries a link), a riskometer row, tax rates, section numbers and the exemption amount (Q3), the tab bar and the Simple/Detailed switch, the shell, the numbered note markers, any score or rank, any advice about tax, the payload's `identity`, `tax_class`, `tax_year` and `rule_version`.

### S20 state 1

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
Scheme details
source: scheme information document
Launch date
01 Jan 2013
Benchmark
Nifty 500 TRI
Min. lumpsum / SIP
₹500 / ₹100
Lock-in
None
Redemption paid in
3 working days
Objective
Long-term capital growth
Documents
SID · KIM · Factsheet
1
Exit load
Redeemed
Load
Within 1 year
1%
After 1 year
Nil
Taxation
general; rates by holding period
Held
Treatment
Up to 12 months
Short term, as per current rules
Over 12 months
Long term, as per current rules
Tax depends on your situation. Consult a tax adviser. Rules as of 21 Nov 2026.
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
span.m-tp |
span.m-tp |
span.m-tp |
span.m-tp.on |
span.m-seg |
span.on |
span |
div.m-two | grid-template-columns:1.2fr 1fr
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-kv |
span |
span |
span |
span |
span |
span |
span |
span |
span |
span |
span |
span |
span |
span | color:var(--a-postext)
i.mn |
div |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th.r |
tr |
td |
td.r |
tr |
td |
td.r |
div.m-card |
div.m-ch |
h3 |
span.m-sub |
div.m-tw |
table.m-t |
tr |
th |
th.r |
tr |
td |
td.r |
tr |
td |
td.r |
p.m-note |
i.mn |

Notes:
1. None of these fields is stored today (launch date, exit load, lock-in, minimums, objective, links). They need a one-time extraction from scheme documents and a yearly check (Q21).
2. Tax is general text by fund type, reviewed by a tax adviser, with the date of the rules shown. Not computed for the user.
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). **The strings come from the exported object `exploreSchemeFactsCopy` at the end of the file (not a namespace of `exploreCopy`), merged by H4-RT3 with an exact-match test; read the file for the exact text. Never type a string literal into a component.** The only literal allowed is the dash `—` where a rule below says so. A placeholder is a brace name filled with `.replace("{x}", value)`.

**Mockup strings, in `exploreSchemeFactsCopy` (import as `copy`):** `title` "Scheme details"; `sourceKinds.sid` "source: scheme information document" (S20's sub-line); `rows.launch|benchmark|minimum|lock_in|redemption|objective` ("Launch date", "Benchmark", "Min. lumpsum / SIP", "Lock-in", "Redemption paid in", "Objective"); `minimumValue` "{lumpsum} / {sip}" (S20 "₹500 / ₹100"); `lockInNone` "None"; `redemptionDays` "{n} working days"; `exitTitle` "Exit load"; `exitColumns.redeemed|load` ("Redeemed", "Load"); `withinYear` "Within 1 year"; `afterYear` "After 1 year"; `exitNil` "Nil"; `taxTitle` "Taxation"; `taxSub` "general; rates by holding period"; `taxColumns.held|treatment` ("Held", "Treatment"); `heldUpTo` "Up to {n} months"; `heldOver` "Over {n} months"; `shortTerm` "Short term, as per current rules"; `longTerm` "Long term, as per current rules"; `taxDisclaimer` "Tax depends on your situation. Consult a tax adviser. Rules as of {date}."

**NEW strings, owner-approved 8 Dec (all exist in `exploreSchemeFactsCopy`; no drawing contains them):** `sourceKinds.kim` and `sourceKinds.factsheet`; `asOf` "as of {date}"; `lockInMonths` "{n} months"; `factsReasons.no_source|nothing_extracted`; `withinYears` "Within {n} years", `withinDays` "Within {n} days", `afterYears`, `afterDays`, `anyTime` "Any time"; `effective` "Effective from {date}"; `exitUnknown`; `slabBased`; `taxUnavailable`.

**Existing keys elsewhere:** `exploreCopy.tabs.schemeDetails` ("Scheme Details"), used only as the `label` of the shared `SectionState` ("Loading Scheme Details", "Couldn't load Scheme Details."). The Retry button text comes from `SectionState`.

**NEW key requests: none.** A string you need that has no key is left out and listed under "strings flagged NEW" in your report.

Formats: dates `formatDate` (`@/lib/format`, `01 Jan 2013` style); money `formatRupees` (`₹5,000`, `₹500`: S20's `₹500 / ₹100` is illustrative); percent `formatPercent(pct, { digits: 2 })` (the golden's `1.00` prints `1.00%`: formatter digits win over S20's `1%`, so that `0.50` is never shown as `1%`). Names, objectives and numbers come from the API, never from copy. **A fact whose `state` is `unknown` (or whose value is null) is a dash, never `0`.**

## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): `components/SchemeFacts.tsx` (named export `SchemeFacts`, props exactly `SchemeFactsProps` from the read-only `SchemeFacts.props.ts`: `{ schemeId: string }`), `components/ExitLoadSlabs.tsx` (named export `ExitLoadSlabs`, props exactly `ExitLoadSlabsProps`: `{ exitLoad: Fact<ExitLoadValue> }`) and `components/TaxText.tsx` (named export `TaxText`, props exactly `TaxTextProps`: `{ tax: TaxReady | TaxUnavailable }`); the types come from `../types`. Edit `ExploreFundPage.tsx` for the mount only (end of this section). Use the inline-style pattern of `components/FundFactsBand.tsx` (read it; titles `h2` as there).

### SchemeFacts (the Scheme Details tab's content)
**Fetching.** `useFundSection<SchemeDetails>(signal => getSchemeDetails(schemeId, signal), [schemeId])` from `@/features/individual-fund/useFundSection` (import `getSchemeDetails` by name from `../api`: the tests spy on the module and check the call is exactly `(schemeId, AbortSignal)`). It aborts on a new `schemeId`, refetches, and its `retry` refetches. The answer has no top-level `status`, so a delivered answer is always `ready`; the facts and the tax each carry their own `status`. Import the data type as `import type { SchemeDetails }`.

**Root.** `div` `data-testid="ex-facts-card"`, **always rendered**, `display: grid`, gap `--space-3`, holding exactly one of:
- Loading: `div` `ex-facts-loading` wrapping `<SectionState status="loading" label={exploreCopy.tabs.schemeDetails}>` (from `@/features/individual-fund/components/SectionState`). No card, no figure.
- Failure: `div` `ex-facts-error` wrapping `<SectionState status="error" label=... onRetry={section.retry}>`; Retry refetches. The rest of the panel is unaffected.
- Ready: a two-column grid (`1.2fr 1fr` from 1024 px, stacked below, gap `--space-3`): on the left the facts card, on the right a column (gap `--space-3`) with, in this order, `<ExitLoadSlabs exitLoad={data.facts.exit_load} />` **only when `data.facts.status` is `"ready"`** and then `<TaxText tax={data.tax} />` **always** (the tax block stays even when the facts are unavailable).

**Facts card** (a card; `section`), always shown in the ready state: header with an `h2` of exactly `copy.title` and a sub-line holding, side by side with a gap of `--space-2`, only those that apply: a `span` `ex-facts-source` with exactly `copy.sourceKinds[latest_source.kind]` (`sid`, `kim` or `factsheet`; **no element when `latest_source` is null**), and a `span` `ex-facts-asof` with exactly `copy.asOf` with `{date}` = `formatDate(facts_as_of)` (**no element when `facts_as_of` is null**). Then:
- Facts ready: a `dl` of **six** rows, each a `div` `data-testid="ex-facts-row"` with `data-key` `launch`, `benchmark`, `minimum`, `lock_in`, `redemption`, `objective` **in that order**, holding a `dt` with exactly `copy.rows[key]` and a `dd` that is the value `span` `ex-facts-value` (two columns: label left muted caption, value right body-medium weight, as the drawing's `m-kv`). The value text, exactly:
  - `launch`: `formatDate(launch_date.value)` when `launch_date.state` is `known`, else `—`;
  - `benchmark`: `benchmark_name.value` as sent, else `—`;
  - `minimum`: when both `min_lumpsum` and `min_sip` are unknown `—`; otherwise `copy.minimumValue` with `{lumpsum}` = `formatRupees(min_lumpsum.value)` and `{sip}` = `formatRupees(min_sip.value)` (an unknown half prints as the formatter's dash, Open point 5);
  - `lock_in`: `—` when unknown; `copy.lockInNone` when known and `0`; otherwise `copy.lockInMonths` with `{n}`;
  - `redemption`: `copy.redemptionDays` with `{n}` = `redemption_days.value` when known, else `—`;
  - `objective`: `objective.value` as sent, else `—`.
  **No `riskometer` row, no "Documents" row, no link anywhere in the card.**
- Facts unavailable (`facts.status` `unavailable`, reason `no_source` or `nothing_extracted`): no rows; one `p` `ex-facts-unavailable` (caption, muted) with exactly `copy.factsReasons[reason]`.

### ExitLoadSlabs (a card, `section`, `data-testid="ex-facts-exit"`)
- Header: an `h2` of exactly `copy.exitTitle`; the effective date: a sub-line `span` `ex-facts-exit-effective` with exactly `copy.effective` with `{date}` = `formatDate(effective)` **only when the known value's `effective` is not null**.
- `exitLoad.state` `known` with at least one slab: one real `table` with a header row of two `th scope="col"` (`copy.exitColumns.redeemed`, `.load`) and one body row `tr` `ex-facts-exit-row` per slab **in the API's order**, each with **exactly two `td`** (the first cell is a `td`, not a `th`; the test reads both cells): the redeemed wording, then the load (right-aligned).
  - **Load:** `copy.exitNil` when `pct` is zero (compare the decimal string, e.g. `0.00`; never convert it to a float), otherwise `formatPercent(pct, { digits: 2 })`.
  - **Redeemed wording** (decided 8 Dec): a slab whose `days_max` is a whole multiple of 365 is written in years (365 is "Within 1 year" = `copy.withinYear`; 730 is `copy.withinYears` with `{n}` = 2); any other `days_max` in days (`copy.withinDays` with `{n}`). The last slab (`days_max` null) mirrors the **previous** row's wording with "After": `copy.afterYear`, `copy.afterYears` or `copy.afterDays` with the same `{n}`. **A single open slab** (one slab, `days_max` null) is `copy.anyTime`.
- `exitLoad.state` `unknown`, or known with no slabs: no table; one `p` `ex-facts-exit-unknown` with exactly `copy.exitUnknown`. Never invent a row.

### TaxText (a card, `section`, `data-testid="ex-facts-tax"`)
- Header: an `h2` of exactly `copy.taxTitle` and a sub-line `span` of exactly `copy.taxSub`.
- `tax.status` `ready`:
  - when `slab_based` is false and `long_term_after_months` is not null: one real `table` with a header row of two `th scope="col"` (`copy.taxColumns.held`, `.treatment`) and **two** body rows `tr` `ex-facts-tax-row`, each with exactly two `td`: [`copy.heldUpTo` with `{n}` = `long_term_after_months`, `copy.shortTerm`] then [`copy.heldOver` with the same `{n}`, `copy.longTerm`]; the second column right-aligned;
  - when `slab_based` is true: **one** body row `tr` `ex-facts-tax-row` holding a single `td` (`colSpan` 2) whose text is exactly `copy.slabBased` and nothing else (the row's `textContent` is the sentence; `shortTerm` and `longTerm` do not appear);
  - when `slab_based` is false and `long_term_after_months` is null: no table (Open point 6);
  - in every ready case a caption `p` `ex-facts-tax-disclaimer` (muted) with exactly `copy.taxDisclaimer` with `{date}` = `formatDate(effective_from)` (the rule table's own effective date, **not today's date**).
- `tax.status` `unavailable` (reason `no_tax_rule`): no table, no disclaimer; one `p` `ex-facts-tax-unavailable` with exactly `copy.taxUnavailable`.
- **Never print** a tax rate, a percent figure, a section number or the exemption amount: the card's text has no `%` figure, no "section N" and none of the payload's `stcg_section` or `ltcg_section` values. **No advice wording:** nothing says should, best, save tax or recommend.

### Mount (this card edits `ExploreFundPage.tsx`, nothing else outside the three new files)
In the panel loop (`READY_TABS.map((tab) => ...)`), add one import (`SchemeFacts`) and one branch next to the existing `overview` branch:
`{tab.key === "scheme-details" && activeTab === "scheme-details" && <SchemeFacts schemeId={schemeId} />}`
(`schemeId` comes from `useParams`.) The card mounts only while its tab is active, as the News card does (Open point 8). Do not change `READY_TABS`, the tab bar, the `hidden` rule, the overview branch or `fundTabs.ts`. Other cards edit this file too: one import and one branch, nothing else.

**Test ids (all):** `ex-facts-card`, `ex-facts-source`, `ex-facts-asof`, `ex-facts-row`, `ex-facts-value`, `ex-facts-unavailable`, `ex-facts-loading`, `ex-facts-error`, `ex-facts-exit`, `ex-facts-exit-row`, `ex-facts-exit-effective`, `ex-facts-exit-unknown`, `ex-facts-tax`, `ex-facts-tax-row`, `ex-facts-tax-disclaimer`, `ex-facts-tax-unavailable`.

**Payload** (`SchemeDetails`, golden `backend/tests/golden/explore/scheme_details.json`, byte copy in `fixtures/scheme_details.json`): `scheme_id`, `as_of`, `identity`, `facts` (`ready`: `latest_source { kind, month } | null`, `facts_as_of`, and nine facts each `{ state: "known" | "unknown", value }`: `launch_date`, `objective`, `min_lumpsum`, `min_sip`, `lock_in_months`, `exit_load` (value `{ slabs: [{ days_max, pct }], effective }`), `redemption_days`, `riskometer`, `benchmark_name`; or `unavailable` with a reason) and `tax` (`ready`: `tax_class`, `tax_year`, `rule_version`, `effective_from`, `long_term_after_months`, `slab_based`, the rates, exemption and sections that this card never prints; or `unavailable`, `no_tax_rule`). The golden: source `sid`, facts as of 30 Nov 2026, lock-in `unknown`, exit load `1.00` within 365 days then `0.00`, effective 1 Apr 2026, tax rules effective 1 Apr 2026 with 12 months. A field this packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| call | `fixtures/scheme_details.json` (golden) | one call `getSchemeDetails(id, AbortSignal)` | none |
| ready, facts | the golden | "Scheme details", "source: scheme information document", "as of 30 Nov 2026", six rows in order | S20 |
| values | the golden | launch "02 Jan 2013", benchmark "Example Large Cap TRI", minimum "₹5,000 / ₹500", lock-in `—`, "3 working days", the objective as sent | S20 |
| lock-in | variants known `0` and known `36` | "None"; "36 months" | NEW wording |
| unknown facts | variant: every fact `unknown` | every row `—`, never `0` | none |
| other sources | variants `kim`, `factsheet`, `latest_source: null` | "source: key information memorandum"; "source: factsheet"; no source element | NEW wording |
| not built | the golden | no "Documents" row, no riskometer row, no link | S20 row dropped |
| no scheme documents | facts `{ status: "unavailable", reason: "no_source" }` and `nothing_extracted` | one sentence in the facts card, **no exit-load card**, the tax card still shown | NEW wording |
| exit load | the golden | "Exit load", rows "Within 1 year 1.00%" and "After 1 year Nil", "Effective from 01 Apr 2026" | S20 |
| slab wording | variants 730 days; 90 days; one open slab | "Within 2 years" then "After 2 years"; "Within 90 days" then "After 90 days"; "Any time" with "Nil" | NEW wording |
| exit load unknown | `{ state: "unknown", value: null }` | one sentence, no row | NEW wording |
| tax, equity | the golden | "Taxation", "general; rates by holding period", rows "Up to 12 months, Short term, as per current rules" and "Over 12 months, Long term, as per current rules", "Tax depends on your situation. Consult a tax adviser. Rules as of 01 Apr 2026." | S20 |
| tax, slab-based | variant `slab_based: true`, `long_term_after_months: null` | one row "Taxed at your income-tax slab rate, whatever the holding period."; the disclaimer stays | NEW wording |
| tax, no rule | `{ status: "unavailable", reason: "no_tax_rule" }` | one sentence, no row, no disclaimer | NEW wording |
| no rates, no advice | the golden | no `%` figure, no section number, none of should, best, save tax, recommend | S20 (Q3) |
| loading | pending call | skeleton inside the card (`ex-facts-loading`), a sibling stays | none |
| failed | rejected call | error with Retry inside the card (`ex-facts-error`); Retry calls again; a new scheme id calls again | none |
| no score or rank | any | the card text has neither word and no `ex-score-` element | none |
| stale, no disclosure, month not held | the "no scheme documents" row above is the no-disclosure state; stale and month-not-held do not apply (the source month is shown only through the "as of" date) | none | none |

**Open points (regions the mockup draws that have no data, and decisions of this packet; nothing here blocks the card):**
1. **The "Documents" row is not built.** S20 draws `SID · KIM · Factsheet` as links; no payload carries a document link (test D7). Hidden, no dash.
2. **The riskometer is not built here.** The payload carries it, but the facts band already shows it, and test D7 forbids the row and the word.
3. **No tax rates, sections or exemption** (Q3 decided, owner 8 Dec): the treatment column says "as per current rules", as drawn.
4. **S20's `1%` exit load** prints `1.00%`: the formatter's two digits win so that `0.50` is never shown as `1%` (decided 8 Dec). Slab wording rules are in section 5.
5. **One-sided minimums.** When only one of the two minimums is known the row shows the known figure and a dash for the other ("₹5,000 / —"); both unknown is a single dash (test D5).
6. **A rule with neither `slab_based` nor a holding-period month count** shows only the title, the sub-line and the disclaimer (no invented row).
7. **Hidden, no copy:** the payload's `identity`, `tax_class`, `tax_year`, `rule_version`, the facts' `riskometer`, the source `month` (the "as of" date stands for it), and the S20 empty exit-load sub-line.
8. **Lazy mount (for Claude).** The card mounts only while the Scheme Details tab is active (as X4-24's News card). The mount test passes either way. If Claude prefers every panel to mount at once, change one condition at integration.

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below). The drawing's facts card is 732 x 173 px (its `m-kv` grid 700 x 122 px: two columns, gap 4 px by 10 px, `--space-1` by `--space-3`); the exit-load card 732 x 119 px and the taxation card 732 x 132 px (tables 700 px wide, 68 px high, rows of about 25 px). The drawing stacks all three cards in one column only because of its numbered note markers; the declared grid is `1.2fr 1fr` with the two right-hand cards stacked in their own column, which is what is built from 1024 px, everything stacked below. Cards: `--ui-elevated` background, `1px solid var(--ui-border)`, radius `--radius-lg` (drawing 18 px), padding `--space-4`; the card header is a title and a sub-line on one baseline with `--space-2` between them; gap between the cards `--space-3`. Tables (`table.m-t`): caption size, rows divided by `--ui-divider`, the second column right-aligned; header cells bold, `--ui-text-muted`, as the drawing renders them (uppercase is a style only: the DOM text is the copy as written). The disclaimer is the drawing's `p.m-note`: caption role, `--ui-text-muted`, inside the tax card under the table.

Type by role, never by size: row labels, sub-lines, notes and table text are the caption role (`--ui-text-muted` for labels, sub-lines and notes); fact values are body-medium weight; card titles are `h2` as in `FundFactsBand`. All sizes, colours, radii and spacing map through the token map (section 7); no pill or circle is used here.

### S20 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-two | 175 | 244 | 1232 | 480 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 244 | 732 | 173 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 566 | 732 | 132 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 665 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-card | 175 | 437 | 732 | 119 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-kv | 191 | 281 | 700 | 122 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tw | 191 | 474 | 700 | 68 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 474 | 700 | 68 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tw | 191 | 603 | 700 | 68 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-t | 191 | 603 | 700 | 68 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 601 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 448 | 621 | 443 | 25 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 448 | 646 | 443 | 24 | 10px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 258 | 700 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 451 | 700 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-ch | 191 | 580 | 700 | 15 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| r | 448 | 603 | 443 | 18 | 8.5px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| c | 293 | 17 | 314 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |

## 9. Accessibility and keyboard

Every control is a real element with a visible label; the focus ring is the live token `--ui-focus` (this card has no control except Retry in the error state); the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. The facts are a `dl` of `dt` and `dd` pairs; the two tables are real `table` elements with `th scope="col"` headers (their first body column is a `td`, because the tests read both cells of a row); the single slab-based tax row spans both columns. The loading region is `role="status"` and the error region `role="alert"` (the shared `SectionState`). Colour is never the only carrier of meaning: every state is words, an unknown fact is a real `—`, and the unavailable reasons are full sentences. This card draws no chart and no icon, so it has no `figure` and no `role="img"`. Any element you give a `data-tone` attribute must contain one of `+ - − ▲ ▼ = ≠` in its text (the tests check it): this card uses none.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT3, **merged on `batch/x4`**, commit `a6bc0acc`, merge `04952c41`; read-only for you): `components/SchemeFacts.test.tsx` (D1 to D9), `components/ExitLoadSlabs.test.tsx` (X1 to X3), `components/TaxText.test.tsx` (T1 to T5) and mount case M3 of `ExploreFundPage.x4rt3.mount.test.tsx`; the `exploreSchemeFactsCopy` copy test already passes. Fixture (read-only): `fixtures/scheme_details.json`; every variant (known lock-in, unknown facts, other sources, facts unavailable, other slab wordings, unknown exit load, slab-based tax, no tax rule) is built inside the test from a `structuredClone` of the golden and checked with `schemeDetailsSchema`.

Named proofs (read the tests for the exact assertions): the call is `(id, AbortSignal)`; the title, the source line and the dated "as of" line with six rows in order; the formatted values and the dash for an unknown lock-in; "None" for a known `0` and "{n} months" for a known `36`; every unknown fact a dash and no `0`; the three source wordings and no source element when absent; no "Documents" text, no riskometer, no link; both "no documents" reasons with the exit-load card gone and the tax card kept; the exit-load table (title, headers, two rows with two decimals and "Nil", the effective date), the year, day and open-slab wordings, the unknown sentence with no row; the tax table (title, sub-line, headers, two rows with the month count, the dated disclaimer), no rate and no section number, the one slab-based row with the disclaimer kept, the no-rule sentence, no advice words; loading and failure stay inside the card and keep a sibling (no `figure`), Retry calls again, a new scheme id calls again; no "score" or "rank". Mount M3: pressing the tab named `exploreCopy.tabs.schemeDetails` puts `ex-facts-card`, `ex-facts-exit` and `ex-facts-tax` inside `#ex-fund-panel-scheme-details`.

**In your branch only M3 of the mount file can pass** (M1 needs X4-20, M2 needs X4-23, M4 needs both): report them, never fake the siblings. The other cards' red tests are on your branch too and fail because their components do not exist: ignore them, never fix them. `ExploreFundPage.test.tsx` must stay green after your mount edit.

## 11. Allowed and forbidden files

Allowed to create (under `frontend/src/features/explore/components/`): `SchemeFacts.tsx`, `ExitLoadSlabs.tsx`, `TaxText.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and one branch). Allowed to import, read-only: `@/features/individual-fund/components/SectionState`, `@/features/individual-fund/useFundSection`, `../api`, `../types`, `../exploreCopy`, `@/lib/format`. Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract**, `ExploreFundPage.x4rt3.mount.test.tsx`, `exploreCopy.test.ts`, `exploreCopy.ts` (the copy objects are there: import them, never edit them), `exploreTerms.ts`, `types.ts`, `api.ts`, `exploreFormat.ts`, `fundTabs.ts` (the tabs' `ready` flags are Claude's flip at integration; the mount test mocks them), `components/SortableTable.tsx` and the other shared table pieces, `components/MonthPicker.tsx` (import `monthLabel` only), `components/OverviewTab.tsx`, `useExploreSection.ts` and the other foundation files, the fixtures (`fixtures/**`), `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import `SectionState` and `useFundSection` only; never edit), `frontend/src/components/info/**` (import `InfoPopover` only), `backend/**`, every other card's component and any existing screen. A string, type, helper or file you need and cannot find is reported, not added; a file you need outside the list is reported, not edited.

## 12. Commands

Only these, in the lane `ag-explore-x4-facts`: `wave-fe-check.sh ag-explore-x4-facts test src/features/explore/components/SchemeFacts.test.tsx src/features/explore/components/ExitLoadSlabs.test.tsx src/features/explore/components/TaxText.test.tsx src/features/explore/ExploreFundPage.x4rt3.mount.test.tsx src/features/explore/ExploreFundPage.test.tsx` (first run it before you write code to show the red tests; expected at the end: green except mount cases M1, M2 and M4); `wave-fe-check.sh ag-explore-x4-facts types` (the only errors allowed are TS2307 "cannot find module" in test files of **other** cards; none in your files); `wave-fe-check.sh ag-explore-x4-facts lint src/features/explore/components/SchemeFacts.tsx src/features/explore/components/ExitLoadSlabs.tsx src/features/explore/components/TaxText.tsx src/features/explore/ExploreFundPage.tsx`; and `wave-fe-check.sh ag-explore-x4-facts build` at the end. Do not run the whole `src/features/explore` folder: your branch holds the other cards' red tests. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-25
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-facts (branch ag/x4-facts, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass (TaxText.tsx and ExitLoadSlabs.tsx first, then SchemeFacts.tsx, then in ExploreFundPage.tsx only the one import and one branch in section 5; never touch fundTabs.ts), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet, but a red test wins over the mockup (the packet names where); if the mockup and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only (map every value through token-map.md). Every visible string comes from exploreSchemeFactsCopy (and exploreCopy.tabs.schemeDetails) by key: never type a string literal into a component; a string with no key is left out and reported. Never print a tax rate, a section number or any advice wording; never convert a percentage or a rupee amount through a float; show a dash (never 0) for an unknown fact; keep each filled string as one text node in its own element; never re-order the API's lists.
```

## Appendix A. Reference markup (verbatim, light)

### S20 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp">News</span><span class="m-tp on">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div class="m-two" style="grid-template-columns:1.2fr 1fr"><div class="m-card" ><div class="m-ch"><h3>Scheme details</h3><span class="m-sub">source: scheme information document</span></div><div class="m-kv"><span>Launch date</span><span>01 Jan 2013</span><span>Benchmark</span><span>Nifty 500 TRI</span><span>Min. lumpsum / SIP</span><span>&#8377;500 / &#8377;100</span><span>Lock-in</span><span>None</span><span>Redemption paid in</span><span>3 working days</span><span>Objective</span><span>Long-term capital growth</span><span>Documents</span><span style="color:var(--a-postext)">SID &middot; KIM &middot; Factsheet</span></div></div><i class="mn">1</i><div><div class="m-card" ><div class="m-ch"><h3>Exit load</h3><span class="m-sub"></span></div><div class="m-tw"><table class="m-t"><tr><th>Redeemed</th><th class="r">Load</th></tr><tr><td>Within 1 year</td><td class="r">1%</td></tr><tr><td>After 1 year</td><td class="r">Nil</td></tr></table></div></div><div class="m-card" ><div class="m-ch"><h3>Taxation</h3><span class="m-sub">general; rates by holding period</span></div><div class="m-tw"><table class="m-t"><tr><th>Held</th><th class="r">Treatment</th></tr><tr><td>Up to 12 months</td><td class="r">Short term, as per current rules</td></tr><tr><td>Over 12 months</td><td class="r">Long term, as per current rules</td></tr></table></div><p class="m-note">Tax depends on your situation. Consult a tax adviser. Rules as of 21 Nov 2026.</p></div><i class="mn">2</i></div></div></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>None of these fields is stored today (launch date, exit load, lock-in, minimums, objective, links). They need a one-time extraction from scheme documents and a yearly check (Q21).</li><li>Tax is general text by fund type, reviewed by a tax adviser, with the date of the rules shown. Not computed for the user.</li></ol>
```
