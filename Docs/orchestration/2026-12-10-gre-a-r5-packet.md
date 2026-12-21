# Antigravity packet A-R5: Ready Reckoner card (typed rate and Delhi picker), property reminder card, reminders settings block (R10, W10, W7)

**DRAFT** (10 Dec 2026). **Status: DRAFT: the Delhi rate is a placeholder and the fixture is hand-made.** **Split decision (read first):** the plan's card A-R5 also lists `OwnershipSplitEditor` and state R11. The red test for the editor is inside `LoanRentPanels.test.tsx` (card A-R4's file), so **A-R4 builds the editor and owns R11; this card does not** (Claude confirms, see the A-R4 packet). Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged (H-RT5: `frontend/src/features/real-estate/ReadyReckonerCard.test.tsx`); (2) fixtures in `frontend/src/features/real-estate/fixtures/`: `re_property_valuation.json` (its `ready_reckoner` block feeds the typed-rate card; backend golden), **`re_rr_delhi.json` and `re_reminders.json` are HAND-MADE** by Codex (the backend has no payload for either: `re_rr_delhi.json` is shaped by `ReferenceCard` in `backend/app/services/real_estate/rr_card.py` plus the category letters; its rate `140000` and `source_note` `Placeholder until the Delhi table is signed` are placeholders); (3) the foundation is merged (`formatRupees`, `formatCompactRupees`, `formatPercent`, `formatArea`, `realEstateCopy.ts`, `StatusChip`); (4) the manifest is built; (5) **wording**: W7 and W10 wording is marked `New wording, needs owner approval before any packet` in the mockups; the orchestrator handoff records the owner approving all W1 to W10 wording, but **Claude confirms before sending**; (6) **MISSING for Claude: the real shapes**. The Delhi table is not signed (Task M-2), there is no route for the Ready Reckoner card, the reminder card or the reminders settings, and the real payloads will differ from the two hand-made fixtures (the components may need a mapper). The packet stays DRAFT until Claude has the owner's go on W7 and W10 and accepts the placeholder status. Before sending: Claude cuts `C:\Users\Dell\ag-gre-r5` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r5`. Branch: `ag/gre-r5`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R5 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R5" and the packet standard "Task FM-3"; its note: the W10 rate is a placeholder until Task M-2's table is signed). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract: `Docs/orchestration/2026-12-10-gre-h-rt5-handoff.md`. **What this card creates (three components and one copy file):** `ReadyReckonerCard`, `PropertyReminderCard`, `RemindersSettingsBlock`, `realEstateRrReminderCopy.ts`. **Presentational only:** props in, callbacks out; no fetch. The Ready Reckoner has no merged route (the card is built in `rr_card.py`, no endpoint); reminders live in the existing notification system (no route either): wiring is Claude's, MISSING. **Out of this card:** the property detail page and its tabs, `OwnershipSplitEditor` and R11 (A-R4), valuation components (A-R3), the dashboard, notification settings page, any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| R10 | 1 | `Docs/orchestration/gre-mockups/R10/01-a-government-benchmark-shown-beside-the-client-s-value-never-in-place-of-it-v1-i.html` | `Docs/orchestration/gre-mockups/R10/01-a-government-benchmark-shown-beside-the-client-s-value-never-in-place-of-it-v1-i.png` | `Docs/orchestration/gre-mockups/R10/01-a-government-benchmark-shown-beside-the-client-s-value-never-in-place-of-it-v1-i.tree.json` |
| W10 | 1 | `Docs/orchestration/gre-mockups/W10/01-delhi-is-the-one-table-we-key-ourselves-from-the-2014-notification-the-user-pick.html` | `Docs/orchestration/gre-mockups/W10/01-delhi-is-the-one-table-we-key-ourselves-from-the-2014-notification-the-user-pick.png` | `Docs/orchestration/gre-mockups/W10/01-delhi-is-the-one-table-we-key-ourselves-from-the-2014-notification-the-user-pick.tree.json` |
| W7 | 1 | `Docs/orchestration/gre-mockups/W7/01-the-12-month-value-nudge-and-the-index-reminder-are-one-message-a-family-gets-at.html` | `Docs/orchestration/gre-mockups/W7/01-the-12-month-value-nudge-and-the-index-reminder-are-one-message-a-family-gets-at.png` | `Docs/orchestration/gre-mockups/W7/01-the-12-month-value-nudge-and-the-index-reminder-are-one-message-a-family-gets-at.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. R10 and W10 draw a Ready Reckoner page or tab of the property detail page (R10 for a typed-rate state, W10 for Delhi); W7 draws a dashboard panel (the reminder card) and the settings block under Reminders. How they mount is **not built here: MISSING** (Claude; the detail page's route comes from the shipped A-R1 and `paths.ts`).. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the three components below. Everything else in the frames (shell, breadcrumb, page title `Ready Reckoner`, the dashboard heading `Real Estate` and `Add property`, `Family combined`) is not built.

**(1) `ReadyReckonerCard`, `mode="typed"`, from R10:** the outlined badge `Reference only` (`realEstateCopy.referenceOnly`) at the top; panel `Your inputs` with a grid of four fields: `Rate` (a `₹` adornment, the raw rate in the input, the adornment `per sq m`, the hint `Illustrative rate, not an actual RR figure`, shown when `result.rr_source` is `placeholder`), `Year · zone` (read-only text `2026 · Zone 4` built from `year` and `zone_label`), `Area basis` (a select: `Built-up (carpet × 1.2)` and the carpet option, hint `States differ: carpet or built-up`), `Area on RR basis` (read-only `133.8 sq m` from `formatArea(area, "sq_m")` with the green badge `auto`). Panel `Result` with the hint `Reference rate for stamp duty, not market value` (`realEstateCopy.referenceExplanation`, **exactly once on screen**), rows `RR value` (`re-rr-value`: `formatRupees(result.value)`), `Your value` (`formatRupees(currentValue)`), `Difference` (`re-rr-difference`: `formatPercent(result.difference_percent, { digits: 2 })`, `26.14%`; the drawn rupee part `₹27,97,659 · ` has no field: not built), and the button `Use RR as current value`. Panel `Where do I find my state's rate?` with link chips and the hint `Opens the state's own site in a new tab. No state publishes a public API that I could find, so this stays manual.`. **Only the two chips whose address is known are built** (`Maharashtra · IGR Ready Reckoner` to `https://igrmaharashtra.gov.in/Home/asr_about`, `Delhi · e-Circle rate` to `https://revenue.delhi.gov.in/`, both `target="_blank"` with `rel="noopener noreferrer"`); `Karnataka · Kaveri guidance value`, `Tamil Nadu · TNREGINET` and `Other states` have no address in any file: MISSING, not built.

**`ReadyReckonerCard`, `mode="delhi"`, from W10:** the same `Reference only` badge; panel `Pick your area`: `PIN` (read-only `110017` with the green `auto` badge), `Colony category *` (a select, `Category D` is shown for value `D`, options `A` to `H` from `categories`, hint `A to H. Not sure? Ask your registry office or check the Delhi e-Circle site.`); the drawn `Use Residential auto` and `Area on RR basis 133.8 sq m auto` fields have no prop and are **not built**. Panel `Result` with the hint (`referenceExplanation`, once), rows `Rate (2014 notification)` (`re-rr-rate`: `formatRupees(result.rate)` then `per sq m`, followed by the outlined badge `illustrative` when `result.source_note` is not null), `RR value` (`re-rr-value`: `formatRupees(result.reference_value)`), `Your value` (`formatRupees(currentValue)`), `Difference` (`formatPercent(result.difference_pct)`, `20.1%`; the rupee part is not built). Footer hint `Delhi’s table was keyed by hand from the 2014 notification and checked by the Unifolio team. Rates may have changed since.` (typographic apostrophe). **No `Use RR as current value` button and no state-links panel in this mode** (not drawn in W10).

**(2) `PropertyReminderCard`, from W7:** a panel headed with `data.property_name` and the outlined chip `Estimated` (`StatusChip` kind `estimated`); three tiles `Value used` (`re-reminder-value`: `formatCompactRupees(value_used)`, sub `data.source_label`), `Your last value` (`re-reminder-typed-value`: `formatCompactRupees(typed_value)`), `Net value` (`re-reminder-net-value`: `formatCompactRupees(net_value)`); the drawn subs `Self-estimated · 30 Sep 2025` and `after ₹45.0 L loan` have no field: not built. The amber banner (`re-reminder-message`) holds the whole of `data.message` in ONE element (the drawing bolds the first sentence; one element means no bold: named difference). Three buttons: `Update value` (green), `Keep this value`, `Snooze for 3 months`.

**(3) `RemindersSettingsBlock`, from W7:** a panel headed `Reminders` with the hint `for the whole family`; rows (label left, value right): `At most` / `data.family_limit`, `Property value` / `data.property_value`, `Loan balance` / `data.loan_balance`, `SGB maturity` / `data.sgb_maturity`, `SGB early-redemption window` / `Off` followed by the muted hint `turn on if you want a nudge` (when `early_redemption_enabled` is false; the on state is not drawn: MISSING); last the hint `data.privacy_note`.

### R10 state 1

```text
Strings:
Back
Investments
Mutual Funds
Equity
Soon
Debt
Soon
Gold
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Baner Flat · Pune
Ready Reckoner
Reference only
Your inputs
Rate
₹80,000 per sq m
Illustrative rate, not an actual RR figure
Year · zone
2026 · Zone 4
Area basis
Built-up (carpet × 1.2)
▾
States differ: carpet or built-up
Area on RR basis
133.8 sq m
auto
Result
Reference rate for stamp duty, not market value
RR value
₹1,07,02,341
Your value
₹1,35,00,000
Difference
₹27,97,659 · 26.14%
Use RR as current value
Where do I find my state's rate?
Maharashtra · IGR Ready Reckoner
Karnataka · Kaveri guidance value
Tamil Nadu · TNREGINET
Delhi · e-Circle rate
Other states
Opens the state's own site in a new tab. No state publishes a public API that I could find, so this stays manual.

Elements:
div.mock |
div.chrome |
span |
div.inner | zoom: 0.945283
div.app |
aside.side |
div.nv.back |
span |
div.nv | color:var(--text); font-weight:700
span |
div.nv |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv.on |
span |
span.new |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
div.main |
div.topbar |
span.ask |
span.mb.sm |
span.sel |
div.bar |
div |
div.hint |
h5 |
span.badge.o |
div.two |
div.panel |
h6 |
div.fgrid |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
span |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.panel |
h6 |
span.hint |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div | margin-top:8px
span.mb.sm |
div.panel |
h6 |
div.chips |
span |
span |
span |
span |
span |
div.hint | margin-top:6px

Notes:
1. Choosing "Use RR as current value" saves a valuation row with source "Ready Reckoner" (outlined badge).
2. Stored in property_reference_values: rate, unit, area basis, year, zone.
```

### W10 state 1

```text
Strings:
Back
Investments
Mutual Funds
Equity
Soon
Debt
Soon
Gold
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Saket Flat · Delhi
Ready Reckoner
Reference only
Pick your area
PIN
110017
auto
Colony category *
Category D
▾
A to H. Not sure? Ask your registry office or check the Delhi e-Circle site.
Use
Residential
auto
Area on RR basis
133.8 sq m
auto
Result
Reference rate for stamp duty, not market value
Rate (2014 notification)
₹1,40,000 per sq m
illustrative
RR value
₹1,87,32,000
Your value
₹2,25,00,000
Difference
₹37,68,000 · 20.1%
Delhi’s table was keyed by hand from the 2014 notification and checked by the Unifolio team. Rates may have changed since.

Elements:
div.mock |
div.chrome |
span |
div.inner | zoom: 0.945283
div.app |
aside.side |
div.nv.back |
span |
div.nv | color:var(--text); font-weight:700
span |
div.nv |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv.on |
span |
span.new |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
div.main |
div.topbar |
span.ask |
span.mb.sm |
span.sel |
div.bar |
div |
div.hint |
h5 |
span.badge.o |
div.two |
div.panel |
h6 |
div.fgrid |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.field |
label |
div.in |
span |
span |
div.h |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.panel |
h6 |
span.hint |
div.kv |
b |
span.badge.o |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.hint |

Notes:
1. Zone picker pre-narrowed by PIN; PIN and city fill from the PIN directory (R3-lite). The rate shown is a placeholder until the real table is transcribed and spot-checked. New wording, needs owner approval before any packet.
2. Other states keep the typed-rate card with a deep link to the state’s own site; nothing is scraped. Never replaces the user’s value unless they choose it.
```

### W7 state 1

```text
Strings:
Back
Investments
Mutual Funds
Equity
Soon
Debt
Soon
Gold
Real Estate
Live
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Real Estate
Family combined
Add property
Flat · Baner
Estimated
Value used
₹1.40 Cr
Estimated from the NHB Pune index · Jun 2026
Your last value
₹1.35 Cr
Self-estimated · 30 Sep 2025
Net value
₹0.95 Cr
after ₹45.0 L loan
We are estimating this value from the NHB city index.
Update it for a more accurate net worth.
Update value
Keep this value
Snooze for 3 months
Reminders
for the whole family
At most
one prompt a week, plus a monthly digest
Property value
at 12 months, then every 6 months
Loan balance
every 6 months
SGB maturity
60 days before
SGB early-redemption window
Off
turn on if you want a nudge
Quiet hours and the weekly limit follow your notification settings. Locker items are never named in a notification or email.

Elements:
div.mock |
div.chrome |
span |
div.inner | zoom: 0.945283
div.app |
aside.side |
div.nv.back |
span |
div.nv | color:var(--text); font-weight:700
span |
div.nv |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv.on |
span |
span.new |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
div.main |
div.topbar |
span.ask |
span.mb.sm |
span.sel |
div.bar |
div |
h5 |
div.sub |
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
span.mb.g |
div.panel |
h6 |
span.badge.o |
div.tiles |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.tile |
div.l |
div.v |
div.s |
div.banner.w | margin-top:12px
span |
b |
div | display:flex; gap:8px; margin-top:10px; flex-wrap:wrap
span.mb.g |
span.mb |
span.mb |
div.panel |
h6 |
span.hint |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
span.hint |
div.hint | margin-top:8px

Notes:
1. Sent through the existing notification system as new kinds; state lives there, no new table. New wording, needs owner approval before any packet.
2. “Keep this value” clears the reminder until the next 6 months; entering a value clears it at once (RR-13a, RR-40).
3. Wording is neutral: “Early redemption window opens 21 Feb”, never “decide”.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these three mockups may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn are illustrative: they come from props or the payload. The reminder message, the family limit lines and the privacy note come from `data`, not from copy.

**Already keyed and reused (exact text, read-only):** `realEstateCopy.referenceOnly` (`Reference only`), `realEstateCopy.referenceExplanation` (`Reference rate for stamp duty, not market value`), `assetsSharedCopy.status.estimated` (through `StatusChip`).

**NEW copy keys, in ONE new file `frontend/src/features/real-estate/realEstateRrReminderCopy.ts`, exporting `export const realEstateRrReminderCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `rr.inputs`: `Your inputs`; `rr.rate`: `Rate`; `rr.perSqm`: `per sq m`; `rr.illustrativeRate`: `Illustrative rate, not an actual RR figure`; `rr.yearZone`: `Year · zone`; `rr.areaBasis`: `Area basis`; `rr.builtUp`: `Built-up (carpet × 1.2)`; `rr.basisHint`: `States differ: carpet or built-up`; `rr.areaOnBasis`: `Area on RR basis`; `rr.auto`: `auto` [R10]
- `rr.carpet`: **`TODO(copy)` placeholder** `Carpet` (the second option of the select has no drawn label; the word comes from the drawn hint) [R10]
- `rr.result`: `Result`; `rr.value`: `RR value`; `rr.yourValue`: `Your value`; `rr.difference`: `Difference`; `rr.use`: `Use RR as current value` [R10]
- `rr.find`: `Where do I find my state's rate?` (straight apostrophe); `rr.links`: `["Maharashtra · IGR Ready Reckoner", "Delhi · e-Circle rate"]`; `rr.findHint`: `Opens the state's own site in a new tab. No state publishes a public API that I could find, so this stays manual.` [R10]
- `delhi.pick`: `Pick your area`; `delhi.pin`: `PIN`; `delhi.category`: `Colony category *`; `delhi.categoryOption`: `Category {letter}`; `delhi.categoryHint`: `A to H. Not sure? Ask your registry office or check the Delhi e-Circle site.`; `delhi.rate`: `Rate (2014 notification)`; `delhi.illustrative`: `illustrative`; `delhi.footer`: `Delhi’s table was keyed by hand from the 2014 notification and checked by the Unifolio team. Rates may have changed since.` [W10]
- `reminder.valueUsed`: `Value used`; `reminder.lastValue`: `Your last value`; `reminder.netValue`: `Net value`; `reminder.update`: `Update value`; `reminder.keep`: `Keep this value`; `reminder.snooze`: `Snooze for 3 months` [W7]
- `settings.title`: `Reminders`; `settings.scope`: `for the whole family`; `settings.atMost`: `At most`; `settings.propertyValue`: `Property value`; `settings.loanBalance`: `Loan balance`; `settings.sgbMaturity`: `SGB maturity`; `settings.sgbWindow`: `SGB early-redemption window`; `settings.off`: `Off`; `settings.offHint`: `turn on if you want a nudge` [W7]

**Drawn but NOT built (do not add keys):** the page title `Ready Reckoner`; `Karnataka · Kaveri guidance value`, `Tamil Nadu · TNREGINET`, `Other states` (no address); W10's `Use`, `Residential`, `Area on RR basis` for Delhi; the rupee parts of `Difference`; W7's tile subs; the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests; invent no other prop; all under `frontend/src/features/real-estate/`):**

| File | Export | Props (from the test's render) |
|---|---|---|
| `ReadyReckonerCard.tsx` | `ReadyReckonerCard` | a union on `mode`. **Typed:** `mode="typed"`, `initialInputs: { rate: string; unit: "sqm"; area_basis: "built_up" or "carpet"; year: number; zone_label: string; area: string }`, `result: { rr_source; value: string; difference_percent: string; label: string }` (the `ready_reckoner` block of `re_property_valuation.json`), `currentValue: string`, `onCalculate(inputs)`, `onUse({ value: string; source: "ready_reckoner" })`. **Delhi:** `mode="delhi"`, `pin: string`, `category: string`, `categories: string[]`, `result` (shape of `re_rr_delhi.json`: `label, disclaimer, rate, unit, area_basis, reference_value, difference_pct, source_url, source_note, zone_ref, categories`), `currentValue: string`, `onCategoryChange(letter: string)`, `onUse(...)` (accepted, never called in this mode) |
| `PropertyReminderCard.tsx` | `PropertyReminderCard` | `data` (shape of `re_reminders.json`: `property_name, value_used, typed_value, net_value, source_label, message, ...`), `onUpdateValue()`, `onKeep()`, `onSnooze(months: number)` |
| `RemindersSettingsBlock.tsx` | `RemindersSettingsBlock` | `data` (same shape: `family_limit, property_value, loan_balance, sgb_maturity, early_redemption_enabled, privacy_note`) |
| `realEstateRrReminderCopy.ts` | `realEstateRrReminderCopy` | none |

Declare the types yourself (list any `.props.ts` you add). Decimals stay strings. **The test file imports all three components at the top**: create all three before the first run.

**Test ids:** `re-rr-value`, `re-rr-difference`, `re-rr-rate`, `re-reminder-message`, `re-reminder-value`, `re-reminder-typed-value`, `re-reminder-net-value`. Add no other `data-testid`.

**Gotchas the tests force (read each against the test file):**
1. Typed mode: `getByLabelText("Rate", { exact: true })` has the string value `"80000"` (`type="text"`, `inputMode="decimal"`; the drawing's `₹80,000 per sq m` is a named difference: the `₹` and `per sq m` are adornments outside the input) and `getByLabelText("Area basis", { exact: true })` (a `select`) has value `"built_up"` (the option values are `built_up` and `carpet`). Changing the rate to `81000` calls `onCalculate` with **the whole inputs object**, `{ ...initialInputs, rate: "81000" }`, keep local state seeded from `initialInputs`.
2. `getByText(copy.referenceOnly)` and `getByText(copy.referenceExplanation)` must each match **one** element: `result.label` carries the same sentence in the data, **do not render `result.label`**; render the copy key once. The text `Illustrative rate, not an actual RR figure` appears once (exact match).
3. `re-rr-difference` contains `formatPercent(difference_percent, { digits: 2 })` (`26.14%`); `re-rr-value` contains `formatRupees(value)`. `Use RR as current value` calls `onUse({ value: result.value, source: "ready_reckoner" })` only on click.
4. Links: `getByRole("link", { name: "Maharashtra · IGR Ready Reckoner" })` has `href` `https://igrmaharashtra.gov.in/Home/asr_about`; `"Delhi · e-Circle rate"` has the `source_url` of the fixture (`https://revenue.delhi.gov.in/`, equal to the backend constant `PORTALS['DL']`); both `target="_blank"`. `getByText("Where do I find my state's rate?")` is exact (straight apostrophe).
5. Delhi mode: `getByLabelText("PIN", { exact: true })` has value `"110017"` (a read-only input); `getByRole("combobox", { name: /Colony category/ })` has value `"D"` and its options' `value` attributes equal `categories` in order (`A` to `H`); `fireEvent.change` to `E` calls `onCategoryChange("E")` once. `re-rr-rate` contains `formatRupees(rate)` (`₹1,40,000`), `re-rr-value` contains `formatRupees(reference_value)`, `getByText("illustrative", { exact: true })` is unique. The `onUse` mock is shared by both halves of the test and is expected to have been called exactly once overall (by the typed click), so **Delhi mode must never call it and renders no button for it**.
6. `PropertyReminderCard`: exactly one `re-reminder-message` element whose text is `data.message` (write the whole message as a single text node of one element); the three tiles contain the compact rupees; the three buttons are exact names; `onSnooze` is called with the number `3`.
7. `RemindersSettingsBlock`: each of `family_limit`, `property_value`, `loan_balance`, `sgb_maturity`, `privacy_note` must be found with `getByText(value, { exact: true })` as the **whole text of its own element** (do not put the label in the same text node; the privacy note in its own element); `getByText("for the whole family")`, `getByText("SGB early-redemption window")` and `getByText("Off", { exact: true })` each match one element (put `Off` in its own `span`, the hint in another).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| typed card, placeholder | `ready_reckoner` block, `rr_source` placeholder | as R10, with the illustrative hint | R10 |
| typed card, a real source | `rr_source` other than `placeholder` | no illustrative hint (only `placeholder` exists in the backend type: MISSING) | none |
| typed card, no result yet | `result` absent | **MISSING: not drawn**; the props require `result` | none |
| Delhi card, placeholder | `re_rr_delhi.json`, `source_note` not null | as W10 with the `illustrative` badge | W10 |
| Delhi card, signed table | `source_note` null | no badge (not drawn) | none |
| Delhi card, no category yet, PIN not in Delhi | **MISSING: not drawn** | none | none |
| reminder card | `re_reminders.json` | as W7 top panel | W7 |
| reminders settings, early redemption off | `early_redemption_enabled` false | `Off` and the hint | W7 |
| reminders settings, early redemption on | true | **MISSING: not drawn** | none |
| loading, error, flag off, consent missing | **MISSING: not drawn**; the page decides | none | none |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **Placeholder data**: the Delhi table is not signed (Task M-2) and the Delhi rate `140000` and typed rate `80000` are placeholders; the drawn `illustrative` badges show that. The real shapes of the Delhi card, the Ready Reckoner card payload and the reminder payload are not in the backend: the two fixtures are hand-made guesses (MISSING).
2. **When `illustrative` shows**: the packet ties it to `source_note` being present (Delhi) and `rr_source === "placeholder"` (typed). Confirm.
3. **Carpet option**, the three state links without addresses, the rupee difference, the `Area on RR basis` and `Use` fields for Delhi, the tile subs of W7: not drawn or not suppliable.
4. **Wording**: `No state publishes a public API that I could find` is first person; owner may reword. The bold lead of the reminder message cannot be drawn (single element).
5. **Typed input versus drawing**: the rate input shows `"80000"`; the drawing shows `₹80,000 per sq m` in one field. The test wins.
6. **`OwnershipSplitEditor` and R11** moved to A-R4 (see the draft note).

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). R10 and W10 are full frames in `div.inner` with `zoom: 0.945283` (read sizes as proportions): a header row with the title and the outlined `Reference only` badge, a two-column row (`div.two`) with the inputs panel (`fgrid`, fields with `.in`, the `auto` fields use `.in.auto` with the green badge) and the result panel (`h6` with an inline hint, `kv` rows, a small button `mb sm`), then a full-width panel with `chips` (R10) or a hint (W10). W7: a panel with `h6` and an outlined badge, a three-tile row, an amber banner (`banner w`, `margin-top 12px`), a button row (`gap 8px`, `margin-top 10px`, wrapping), then a second panel `Reminders` with `kv` rows and a closing hint (`margin-top 8px`). Radius 18 px, 10 px, 11 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). The primary green button is the repo's existing green primary button (`components/Button.tsx` or `components/ui/button.tsx`, whichever the shipped A-R1 and A-X1 cards use; MISSING: Claude names it before sending); never write its gradient as hex. Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### R10 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 780 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 617 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 574 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 574 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 574 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 359 | 752 | 240 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 574 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 613 | 752 | 146 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 242 | 359 | 448 | 240 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| fgrid | 262 | 404 | 408 | 176 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 705 | 359 | 289 | 240 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 803 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| chips | 262 | 659 | 713 | 61 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 41 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 262 | 404 | 195 | 80 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 476 | 404 | 195 | 80 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 262 | 501 | 195 | 80 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 476 | 501 | 195 | 80 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hint | 262 | 725 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| in    | 262 | 422 | 195 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 476 | 422 | 195 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 262 | 518 | 195 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 476 | 518 | 195 | 40 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |

### W10 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 778 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 359 | 752 | 234 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 359 | 448 | 234 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| fgrid | 262 | 404 | 408 | 171 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 705 | 359 | 289 | 234 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 41 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 262 | 404 | 195 | 96 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 476 | 404 | 195 | 96 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hint | 242 | 608 | 752 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 262 | 517 | 195 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 476 | 517 | 195 | 58 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| kv | 725 | 430 | 249 | 45 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| in auto   | 262 | 422 | 195 | 40 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in    | 476 | 422 | 195 | 40 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 262 | 535 | 195 | 40 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 476 | 535 | 195 | 40 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| kv | 725 | 475 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### W7 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 932 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 725 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 682 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 682 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 682 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 365 | 752 | 280 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 242 | 645 | 752 | 224 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| side | 17 | 213 | 200 | 682 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 912 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tiles | 262 | 411 | 713 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| banner w | 262 | 540 | 713 | 41 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| kv | 262 | 691 | 713 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 718 | 713 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 745 | 713 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 772 | 713 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 799 | 713 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| tile  | 443 | 411 | 168 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 625 | 411 | 168 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 262 | 411 | 168 | 109 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| hint | 262 | 834 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

## 9. Accessibility and keyboard

`ReadyReckonerCard`: every input has a real label (`htmlFor` and `useId`); read-only fields use `readOnly`, not `disabled`; the category select announces its hint through `aria-describedby`; links open in a new tab and say so in the hint (do not add words); the result values are in a definition list. `PropertyReminderCard`: the message is a `role="status"`-free static banner (no live region on mount); the three actions are native buttons in drawn order. `RemindersSettingsBlock`: a definition list (`dl`), label then value; the `Off` state is text, not colour. Visible focus ring `--ui-focus`; respect `prefers-reduced-motion`.

## 10. Red tests and fixtures

**Red tests: handoff H-RT5** (`Docs/orchestration/2026-12-10-gre-h-rt5-handoff.md`; merged on `batch/gre`; read the file before you build: it is the contract).

| Test file | Test name (exact) | Components under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/real-estate/ReadyReckonerCard.test.tsx` | `Ready Reckoner typed-rate card and Delhi category picker, result text "Reference rate for stamp duty, not market value" (R10, W10)` | `ReadyReckonerCard` | red: module missing |
| same | `combined reminder message and family limit (W7)` | `PropertyReminderCard`, `RemindersSettingsBlock` | red: modules missing |

**Fixtures (merged, read-only, in `frontend/src/features/real-estate/fixtures/`):** `re_property_valuation.json` (backend golden; the `ready_reckoner` block: `rr_source "placeholder"`, `value "10702341"`, `difference_percent "26.14"`, `label`), `re_rr_delhi.json` (**hand-made**: `rate "140000"`, `reference_value "18732000"`, `difference_pct "20.115..."`, `source_url "https://revenue.delhi.gov.in/"`, `source_note "Placeholder until the Delhi table is signed"`, `categories` A to H), `re_reminders.json` (**hand-made**: `message`, `value_used "14000000"`, `typed_value "13500000"`, `net_value "9500000"`, `family_limit`, `property_value`, `loan_balance`, `sgb_maturity`, `early_redemption_enabled false`, `privacy_note`). The test file imports all three components at the top, so all three must exist before the first run. Show both tests failing for the stated reason (the component file is missing), build only the allowed files until they pass, run the commands in section 12. **You make the red tests green and add no test the packet does not name.** If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/real-estate/`:** `ReadyReckonerCard.tsx`, `PropertyReminderCard.tsx`, `RemindersSettingsBlock.tsx`, `realEstateRrReminderCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` only if you need a shared type file (list it in the report). Styling uses the repo's Tailwind class pattern with token variables; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`, `LineAreaChart`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, the copy files); `goldCopy.ts`, `realEstateCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: every other component of `features/real-estate` (cards A-R1 to A-R4, including `OwnershipSplitEditor`) and `features/real-estate/{api.ts,types.ts,hooks.ts}` if present.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r5 test src/features/real-estate/ReadyReckonerCard.test.tsx src/features/real-estate/realEstateCopy.test.ts`, then `... ag-gre-r5 types`, `... ag-gre-r5 lint src/features/real-estate`, and `... ag-gre-r5 build` at the end. Do not pass the directory `src/features/real-estate` to the test command. No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-R5
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-R5. Folder to open: C:\Users\Dell\ag-gre-r5. Branch: ag/gre-r5. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-r5-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the three components of section 3 (ReadyReckonerCard in both modes, PropertyReminderCard, RemindersSettingsBlock) plus realEstateRrReminderCopy.ts; the test file imports all three, so create all of them. OwnershipSplitEditor is not yours (A-R4). The rates and the two hand-made fixtures are placeholders: say so in the report. Build no field, link or line that the payload cannot supply (section 3 lists them); report each. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic (the only exception is a chart's plotting values). No literal colours, sizes, radii or spacing: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### R10 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R10</span><h3>Ready Reckoner reference, and where to find it</h3></div><p class="mocknote">A government benchmark shown beside the client's value, never in place of it. v1 is manual: the system only does the arithmetic.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R10</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Baner Flat · Pune</div><h5>Ready Reckoner</h5></div><span class="badge o">Reference only</span></div><div class="two"><div class="panel"><h6>Your inputs</h6><div class="fgrid"><div class="field"><label>Rate</label><div class="in   "><span>₹80,000 per sq m</span></div><div class="h">Illustrative rate, not an actual RR figure</div></div><div class="field"><label>Year · zone</label><div class="in   "><span>2026 · Zone 4</span></div></div><div class="field"><label>Area basis</label><div class="in   "><span>Built-up (carpet × 1.2)</span><span>▾</span></div><div class="h">States differ: carpet or built-up</div></div><div class="field"><label>Area on RR basis</label><div class="in auto  "><span>133.8 sq m</span><span class="badge ok">auto</span></div></div></div></div><div class="panel"><h6>Result <span class="hint">Reference rate for stamp duty, not market value</span></h6><div class="kv">RR value<b>₹1,07,02,341</b></div><div class="kv">Your value<b>₹1,35,00,000</b></div><div class="kv">Difference<b>₹27,97,659 · 26.14%</b></div><div style="margin-top:8px"><span class="mb sm">Use RR as current value</span></div></div></div><div class="panel"><h6>Where do I find my state's rate?</h6><div class="chips"><span>Maharashtra · IGR Ready Reckoner</span><span>Karnataka · Kaveri guidance value</span><span>Tamil Nadu · TNREGINET</span><span>Delhi · e-Circle rate</span><span>Other states</span></div><div class="hint" style="margin-top:6px">Opens the state's own site in a new tab. No state publishes a public API that I could find, so this stays manual.</div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Choosing "Use RR as current value" saves a valuation row with source "Ready Reckoner" (outlined badge).</span></div><div><i>2</i><span>Stored in <code>property_reference_values</code>: rate, unit, area basis, year, zone.</span></div></div></div>
```

### W10 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W10</span><h3>Ready Reckoner for Delhi: pick the category, see the reference value</h3></div><p class="mocknote">Delhi is the one table we key ourselves from the 2014 notification. The user picks the colony category; everywhere else the card stays the typed-rate version.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup W10</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Saket Flat · Delhi</div><h5>Ready Reckoner</h5></div><span class="badge o">Reference only</span></div><div class="two"><div class="panel"><h6>Pick your area</h6><div class="fgrid"><div class="field"><label>PIN</label><div class="in auto  "><span>110017</span><span class="badge ok">auto</span></div></div><div class="field"><label>Colony category *</label><div class="in   "><span>Category D</span><span>▾</span></div><div class="h">A to H. Not sure? Ask your registry office or check the Delhi e-Circle site.</div></div><div class="field"><label>Use</label><div class="in auto  "><span>Residential</span><span class="badge ok">auto</span></div></div><div class="field"><label>Area on RR basis</label><div class="in auto  "><span>133.8 sq m</span><span class="badge ok">auto</span></div></div></div></div><div class="panel"><h6>Result <span class="hint">Reference rate for stamp duty, not market value</span></h6><div class="kv">Rate (2014 notification)<b>₹1,40,000 per sq m <span class="badge o">illustrative</span></b></div><div class="kv">RR value<b>₹1,87,32,000</b></div><div class="kv">Your value<b>₹2,25,00,000</b></div><div class="kv">Difference<b>₹37,68,000 · 20.1%</b></div></div></div><div class="hint">Delhi’s table was keyed by hand from the 2014 notification and checked by the Unifolio team. Rates may have changed since.</div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Zone picker pre-narrowed by PIN; PIN and city fill from the PIN directory (R3-lite). The rate shown is a placeholder until the real table is transcribed and spot-checked. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>Other states keep the typed-rate card with a deep link to the state’s own site; nothing is scraped. Never replaces the user’s value unless they choose it.</span></div></div></div>
```

### W7 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W7</span><h3>Reminders: one message, and a family-wide limit</h3></div><p class="mocknote">The 12-month value nudge and the index reminder are one message. A family gets at most one prompt a week and a monthly digest, so a typical household is not nagged 10 to 15 times a year.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup W7</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Real Estate</h5><div class="sub">Family combined</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="mb g"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add property</span></div></div><div class="panel"><h6>Flat · Baner <span class="badge o">Estimated</span></h6><div class="tiles"><div class="tile "><div class="l">Value used</div><div class="v ">₹1.40 Cr</div><div class="s">Estimated from the NHB Pune index · Jun 2026</div></div><div class="tile "><div class="l">Your last value</div><div class="v ">₹1.35 Cr</div><div class="s">Self-estimated · 30 Sep 2025</div></div><div class="tile "><div class="l">Net value</div><div class="v ">₹0.95 Cr</div><div class="s">after ₹45.0 L loan</div></div></div><div class="banner w" style="margin-top:12px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span><b>We are estimating this value from the NHB city index.</b> Update it for a more accurate net worth.</span></div><div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="mb g">Update value</span><span class="mb">Keep this value</span><span class="mb">Snooze for 3 months</span></div></div>
  <div class="panel"><h6>Reminders <span class="hint">for the whole family</span></h6><div class="kv">At most<b>one prompt a week, plus a monthly digest</b></div><div class="kv">Property value<b>at 12 months, then every 6 months</b></div><div class="kv">Loan balance<b>every 6 months</b></div><div class="kv">SGB maturity<b>60 days before</b></div><div class="kv">SGB early-redemption window<b>Off <span class="hint">turn on if you want a nudge</span></b></div><div class="hint" style="margin-top:8px">Quiet hours and the weekly limit follow your notification settings. Locker items are never named in a notification or email.</div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Sent through the existing notification system as new kinds; state lives there, no new table. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>“Keep this value” clears the reminder until the next 6 months; entering a value clears it at once (RR-13a, RR-40).</span></div><div><i>3</i><span>Wording is neutral: “Early redemption window opens 21 Feb”, never “decide”.</span></div></div></div>
```
