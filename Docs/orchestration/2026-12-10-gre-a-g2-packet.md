# Antigravity packet A-G2: Add gold flow: type, SGB, gold ETF, purchases, review, rough-entry question (G3, G4, G5, G7, G8, V1, W2)

**DRAFT** (10 Dec 2026). **Status: READY for the eight components this card builds** (gates checked 10 Dec 2026 on `batch/gre`): (1) the red test is merged: `frontend/src/features/gold/AddGoldFlow.test.tsx` (H-RT2, five tests); (2) the fixtures are merged in `frontend/src/features/gold/fixtures/` (`sgb_series_search.json`, `gold_holding_sgb.json`, `gold_holding_physical.json` are byte copies of the golden payloads in `backend/tests/fixtures/gre/payloads/`; `gold_etf_search.json` and `gold_rough_prompt.json` are hand-made); (3) the foundation is merged (`lib/format.ts` incl. `formatGrams`, `features/gold/goldCopy.ts`, `features/assets-shared/{SourceBadge,StatusChip}`); (4) the manifest is built; (5) the W2 wording is owner-approved (orchestrator handoff: all W1-W10 mockup wording approved) although the mockup's note 1 still says "needs owner approval". **Important, read before building:** `RoughEntryPrompt` (W2) is built in this card because `AddGoldFlow` shows it, but **its only test, `rough-entry prompt asks ... (W2)`, lives in `PhysicalGoldStep.test.tsx`, which is card A-G3's file and cannot run in your folder** (that file also imports `PhysicalGoldStep` and `LockerList`, which do not exist yet). Build `RoughEntryPrompt` to the contract of section 5 anyway; card A-G3 turns its test green and must not recreate the file. **Not in this card:** the physical-gold details step (`PhysicalGoldStep`), the locker list and quick capture (card A-G3); the fetches, the save call and the mount (modal or page) of the flow (Claude). Before sending: Claude cuts `C:\Users\Dell\ag-gre-g2` from `batch/gre` and copies the git-ignored `.png` and `.tree.json` files named in section 2 into it.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-g2`. Branch: `ag/gre-g2`. New folder and project (git branch `ag/gre-g2`). Cut from `batch/gre`.

## 1. Status and parent
Plan card A-G2 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-G2" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red test is the contract: it fixes component names, files, props, test ids, labels and strings. The handoff `Docs/orchestration/2026-12-10-gre-h-rt2-handoff.md` asked Codex for a "Component contract" list at the end of its report, but that report is not in the repo, so the test file is the only contract (read into section 5). **What this card builds (eight component files, one copy file):** `AddGoldFlow`, `GoldTypeStep`, `SgbStep`, `EtfStep`, `GoldPurchaseStep`, `GoldReviewStep`, `RoughEntryPrompt`, `goldAddCopy.ts`. Data fetching and hooks are **not** built by you: every component takes props and callbacks (`onSearch`, `onChange`, `onSave` ...). The merged gold write routes are only `POST /gold/holdings` and `PATCH /gold/holdings/{id}`; the ETF scheme search, the rough-entry answer and the series search call have **no route yet** (MISSING, Claude wires them), which is why the search steps take an `onSearch` prop. **Foundation to reuse (paths verified 10 Dec):** `frontend/src/lib/format.ts` (`formatRupees`, `formatGrams`, `formatPercent`, `formatDate`, `formatIndianInteger`), `frontend/src/features/gold/goldCopy.ts` (`steps`, `types`, `disclaimer`, `rateTitle`, `todoCopy.roughPrompt`, `todoCopy.extraGold`), `frontend/src/features/assets-shared/assetsSharedCopy.ts` (`steps.back`, `steps.continue`, `steps.review`), `frontend/src/components/Button.tsx` (`primary`, `secondary`), the step-bar pattern in `frontend/src/features/mutual-funds/whatif/StepBar.tsx` (numbered circles, a tick for done steps, `aria-current="step"`; copy the idea, do not import it, it is What-if's). `SourceBadge`, `StatusChip` and `Modal` exist (`frontend/src/features/assets-shared/`, `frontend/src/components/Modal.tsx`) but are **not needed**: the flow is the content of a focus layout and draws no modal chrome (decision below). **Route:** the flow has no route of its own; `paths.gold()` is `/portfolio/gold` (from `frontend/src/shell/nav/paths.ts`, not the plan's `/investments` path) and there is no `/add` route in the registry (A-X1 packet, open point 3): how the flow is mounted is MISSING and is Claude's.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| G3 | 1 | `Docs/orchestration/gre-mockups/G3/01-focus-layout-no-sidebar-like-the-import-flow-the-type-decides-which-fields-appea.html` | `Docs/orchestration/gre-mockups/G3/01-focus-layout-no-sidebar-like-the-import-flow-the-type-decides-which-fields-appea.png` | `Docs/orchestration/gre-mockups/G3/01-focus-layout-no-sidebar-like-the-import-flow-the-type-decides-which-fields-appea.tree.json` |
| G4 | 1 | `Docs/orchestration/gre-mockups/G4/01-the-investor-types-only-the-series-issue-price-dates-and-interest-come-from-the.html` | `Docs/orchestration/gre-mockups/G4/01-the-investor-types-only-the-series-issue-price-dates-and-interest-come-from-the.png` | `Docs/orchestration/gre-mockups/G4/01-the-investor-types-only-the-series-issue-price-dates-and-interest-come-from-the.tree.json` |
| G5 | 1 | `Docs/orchestration/gre-mockups/G5/01-search-by-name-or-isin-fills-the-scheme-code-and-gram-factor-price-will-come-fro.html` | `Docs/orchestration/gre-mockups/G5/01-search-by-name-or-isin-fills-the-scheme-code-and-gram-factor-price-will-come-fro.png` | `Docs/orchestration/gre-mockups/G5/01-search-by-name-or-isin-fills-the-scheme-code-and-gram-factor-price-will-come-fro.tree.json` |
| G7 | 1 | `Docs/orchestration/gre-mockups/G7/01-ask-for-the-two-numbers-on-the-bill-calculate-the-third-several-purchases-are-no.html` | `Docs/orchestration/gre-mockups/G7/01-ask-for-the-two-numbers-on-the-bill-calculate-the-third-several-purchases-are-no.png` | `Docs/orchestration/gre-mockups/G7/01-ask-for-the-two-numbers-on-the-bill-calculate-the-third-several-purchases-are-no.tree.json` |
| G8 | 1 | `Docs/orchestration/gre-mockups/G8/01-shows-what-the-user-will-see-before-saving-today-s-value-profit-xirr-preview-pri.html` | `Docs/orchestration/gre-mockups/G8/01-shows-what-the-user-will-see-before-saving-today-s-value-profit-xirr-preview-pri.png` | `Docs/orchestration/gre-mockups/G8/01-shows-what-the-user-will-see-before-saving-today-s-value-profit-xirr-preview-pri.tree.json` |
| V1 | 1 | `Docs/orchestration/gre-mockups/V1/01-one-search-box-takes-a-series-name-an-isin-or-a-month-the-tranche-master-all-67.html` | `Docs/orchestration/gre-mockups/V1/01-one-search-box-takes-a-series-name-an-isin-or-a-month-the-tranche-master-all-67.png` | `Docs/orchestration/gre-mockups/V1/01-one-search-box-takes-a-series-name-an-isin-or-a-month-the-tranche-master-all-67.tree.json` |
| W2 | 1 | `Docs/orchestration/gre-mockups/W2/01-a-rough-entry-is-replaced-never-duplicated-the-question-appears-on-every-add-loc.html` | `Docs/orchestration/gre-mockups/W2/01-a-rough-entry-is-replaced-never-duplicated-the-question-appears-on-every-add-loc.png` | `Docs/orchestration/gre-mockups/W2/01-a-rough-entry-is-replaced-never-duplicated-the-question-appears-on-every-add-loc.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: No route of its own. The seven frames are the focus layout (narrow, about 780 px column, no sidebar, like the import flow). Mount as a modal or a page: **MISSING (Claude decides)**; build the flow as content that fills the width it is given up to 780 px, with no `Modal`, no backdrop, no close button. Address of the Gold page it returns to: `paths.gold()` = `/portfolio/gold`. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the content of the flow. Everything outside the 780 px column (the shell is not drawn in these focus frames) is not built.

**Flow structure (decision, derived from the drawings and the test; Claude confirms):** one component `AddGoldFlow` owns the step state and the accumulated values (`useState`); it renders the **three-step indicator**, then one of the step components, then (for the steps that have no buttons of their own) the footer. Three steps, named by `goldCopy.steps` = `Type`, `Details`, `Review` (**the drawings G3, G4, G5, G7 and G8 write `Purchase` as step 3; V1 and W2 write `Review`; the test and `goldCopy.steps` say `Review`: use them**). Mapping: step 1 `Type` = `GoldTypeStep`; step 2 `Details` = `SgbStep` for SGB, `EtfStep` then `GoldPurchaseStep` for gold ETF (both inside step 2), the physical details step for physical gold (not this card, see below); step 3 `Review` = `GoldReviewStep`, with `RoughEntryPrompt` above its buttons when a rough prompt is supplied.

**Step indicator (G3 to G8, V1, W2):** an `ol` with test id `gd-add-steps` and three `li`. Each `li` text is a numbered circle (`1`, `2`, `3`) followed by the label; **the test strips a leading digit and compares with `goldCopy.steps`**, so the visible text of an upcoming or current step must be exactly digit + label. A finished step shows the tick (`✓`) instead of the digit (drawn in G4, G5, G7, G8, V1, W2). The current step's `li` has `aria-current="step"`. `initialStep` is **1-based** (`1` is `Type`).

**`GoldTypeStep` (G3):** heading `What kind of gold is it?`, hint `Pick one. You can add more later.`; **four cards as real buttons**, drawn order `SGB`, `Gold ETF`, `Gold fund`, `Physical gold` (the exact `goldCopy.types` words), each with a one-line description (section 4). **The test finds each card as a button whose accessible name is exactly the type word** (`getByRole("button", { name, exact: true })`): so the button's name must come from the title element only (`aria-labelledby` pointing at the title) and the description must be outside the name (`aria-describedby`). Selected card `aria-pressed="true"`. Clicking `SGB` calls `onChange` with an object containing `gold_type: "sgb"` (merge into the current value). Then the field `Owner *` (a native `select`; its label text contains `Owner`; `getByLabelText(/Owner/)` must find exactly one element and its value must equal the current `member_id`; options are the `members` prop, `{ id, name }`), the hint `Joint? Choose the first holder and add a note later.`; then the field `Held in` (native `select`, optional) with the hint `Optional. Helps with filters.`. Only one option label is drawn, `Locker / home` (value `locker_home`); the other five backend values (`demat`, `rbi_retail_direct`, `bank`, `mf_folio`, `bank_locker`) have **no drawn label: MISSING 3**. Selecting `Gold fund` draws a note and no form (G3 note 1): the note wording is **MISSING 4**. The `Continue` button is the flow's footer (below).

**`SgbStep` (V1 search + G4 fields; the test fixes the labels):** (a) a search box, `input type="search"` (role `searchbox`) labelled `Which SGB? *` (the test matches `/Which SGB/`) with the drawn hint `Search by name or ISIN`; typing calls `onSearch(query)` (it returns a promise of `{ series: [...] }`, shape of `sgb_series_search.json`) and the results list shows **one `button` per series** whose accessible name contains the series `name` (the test matches `new RegExp(series.name)`): show the name in bold and, under it, `issued {formatDate(issue_date)}`, ` · ` and `{formatRupees(issue_price)} / g`, plus `({formatRupees(online_price)} online)` when `online_price` is not null (drawn `· issued 28 Apr 2020 · ₹4,639 / g (₹4,589 online)`); the drawn `Subscribed 20 to 24 Apr 2020` part has **no field: MISSING 5**. (b) After a pick, the **auto fields**, each an editable `input` with its own `label` and a green `auto` badge **outside the label element** (the test uses exact label text): `Investment name` (value = `name`), `Issue date` (value = the ISO `issue_date`), `Issue price` (value = the raw `issue_price` string), `Interest rate` (value = the raw `rate_pct` string), `Maturity` (value = `maturity_date`), `Early redemption from` (value = `first_premature_date`). **The test compares `toHaveValue` with the raw strings** (`2020-04-28`, `4639`, `2.5`), so the input's value is the raw payload string; use `type="date"` for the three dates and `type="text"` with `inputMode="decimal"` for the two numbers; the drawn `28 Apr 2020`, `₹4,639 / g`, `2.50% p.a., half-yearly` become **decorations next to the input** (a `₹` prefix and `/ g` suffix; the suffix `% p.a., half-yearly`), not the input value (named difference, list it). None of the six inputs is `readOnly`. (c) `Grams *` (an input, initial value `value.grams`) with the hint `1 unit = 1 g`. (d) `How did you buy it?` with three real buttons `At issue`, `Applied online` and `Later, on the exchange` (`aria-pressed`); `Applied online` carries the drawn `(₹50 off)` **only when supplied; the amount is a subtraction and no field carries it: MISSING 6, so print `Applied online` alone**. Decision: the `Applied online` button is shown only when the picked series has a non-null `online_price`. Clicking it sets `Purchase price` to `online_price` and calls `onChange` with `bought_online_discount: true` and `purchase_price: online_price` (strings). `Purchase date` and `Purchase price` are labelled `auto` inputs (default: the issue date and issue price; `Later, on the exchange` makes them plain editable fields). **State rule the test forces:** `SgbStep` keeps the picked series in its **own `useState`** (initialised from `value.series`) because the test does not feed the new value back through props. On a pick it calls `onChange` with an object containing `sgb_series_id: series.id`. The interest sentences of G4 and V1 (`12 payments of ₹1,159.75 = ₹13,917`, `Value today 20 g × ₹15,500 = ...`) need data and sums that no payload carries: **not rendered, MISSING 7**; so is G4's `8 years from issue`.

**`EtfStep` (G5):** a search box labelled `Investment name *` (role `searchbox`; the test matches `/Investment name/`); typing calls `onSearch(query)` (resolves `{ schemes: [...] }`, shape of `gold_etf_search.json`); one result `button` per scheme whose accessible name is **exactly** `scheme.name` (the drawn second line `Gold ETF · scheme code and ISIN filled on select` stays outside the name, via `aria-describedby`). After a pick (state in the component's own `useState`, same reason as above): the field `Gram factor per unit` (label text exactly that; an input whose value is the raw `gram_factor` string `0.0088`; the `auto` badge outside the label and **inside an element with test id `gd-etf-gram-factor`**, whose text contains `auto`) with the hint `From the AMC disclosure, as on the date shown. Used only for fine-gold totals.`; the field `Units *` (initial `value.units`); the line `Price used for value` with an element **`gd-etf-price-source`** whose text contains `NAV`, `AMFI`, the date `formatDate(scheme.nav_date)` and `formatRupees(scheme.nav)` (the test builds `formatRupees`, which prints `₹136` for `136.40`; drawn G8 shows `₹136.40`: named difference) and **must not contain the words `closing price`**; the drawn hint `Exchange closing price needs a market-data licence` goes in a **separate element outside** `gd-etf-price-source`. `onChange` is called with an object containing `scheme_id` and `gram_factor` (strings). The drawn `Scheme code` auto field (`Filled from the scheme master`) and the line `Other gold ETFs matching “Gold BeES”: none` have no data (the payload has only the scheme uuid, no code or ISIN; the count text depends on the result list): **not rendered, MISSING 8**.

**`GoldPurchaseStep` (G7):** the segmented control `I know the` with two buttons `Units and price` and `Units and amount` (local `useState`; it only marks which of the Price and Amount columns is the `auto` one; **no calculation: MISSING 9**). A real `table` with column headers named exactly `Date`, `Units`, `Price per unit`, `Amount` (plus one header-less column for the remove control). One row per purchase: a date `input` (`type="date"`, value = the raw ISO date; the test finds it with `getByDisplayValue(row.date)`), units, price, amount inputs (raw strings), the `auto` tag on the calculated column, and a remove button (drawn `✕`; its accessible name is **MISSING 10**; removing calls `onChange` with the row removed). A total block with test id **`gd-purchase-total`** whose text contains `Holding total`, the units from `totals.units` (`6,000`: format with `formatIndianInteger(BigInt(units))`, no `Number`), `formatRupees(totals.average_price)` followed by ` average`, and `formatRupees(totals.amount)` (the formatter prints whole rupees, `₹69` for `68.50`, where the drawing prints `₹68.50`: named difference). The button named exactly `+ Add another purchase` calls `onChange([...purchases, { date: "", units: "", price: "", amount: "" }])` (the plain objects of the test). The note `Charges (brokerage, GST) are optional per row` is drawn text only (no field is drawn). Buttons `Back` (`onBack`) and `Review` (`onReview`) are this step's own footer. A single purchase costs nothing extra: when `purchases` is empty the table still shows one empty row (G7 note 1).

**`GoldReviewStep` (G8, W2):** props `data` (the `GoldHoldingResponse` of `gold_holding_physical.json`: `holding`, `gross_weight_g`, `purity_code`, `purity_factor`, ...), `onSave`, `onBack`, optional children (decision: a slot between the summary and the buttons, where `AddGoldFlow` puts `RoughEntryPrompt`). Top line `{holding.name} · {owners[0].name}` **in one element** (the test uses `getByText(name, { exact: false })` and it must match exactly one element). Rows: `Gold weight` (`{formatGrams(gross_weight_g)} · {purity_code upper-cased}`, only when `gross_weight_g` is not null), `Fine gold` with test id **`gd-review-fine-grams`** = `formatGrams(holding.fine_grams)`, `Value today` with test id **`gd-review-value`** = `formatRupees(holding.value)` (the test uses `formatRupees`: `₹8,51,880`, where W2 draws `₹8.52 L`: named difference), under it `goldCopy.rateTitle` + ` · ` + `formatDate(holding.as_of)` (drawn `Unifolio gold rate · 999 · 30 Sep 2026`), `Invested` (`formatRupees(invested)`), `Profit / loss` (`formatRupees(gain)` + ` · ` + `formatPercent(return_pct, { digits: 2 })`), `XIRR` (`formatPercent(xirr, { digits: 2 })`; `–` when null) and the drawn note `XIRR is hidden for holdings under one year; return % is shown instead.`. The drawn ETF rows `Units` and `Price today ₹136.40 · NAV · AMFI · 30 Sep 2026` need the unit price, source and date, which the holding payload does not carry: **not rendered, MISSING 11**. Then `goldCopy.disclaimer` in **one** element (test `getByText(copy.disclaimer)`), then `Back` (`onBack`) and a primary button named exactly `Save holding` (`onSave`, called once per click).

**`RoughEntryPrompt` (W2):** props `prompt` (`{ asset_id, fine_grams, text }`), `fineGramsAdded` (string), `remainingFineGrams` (string), `onAnswer(yes: boolean)`, `value?: boolean` (default `true`: **Yes is the default answer**). A warning banner (the `--warn-*` tokens) holding: the question, which is `goldCopy.todoCopy.roughPrompt` with `{grams}` replaced by `prompt.fine_grams` (`Is this part of your rough entry of about 175 g?`, one element); **two chip buttons** with `aria-pressed`: the first named by `goldAddCopy.rough.yes` (`Yes, take it out of the rough entry`) and followed in the same button by `(about {formatGrams(remainingFineGrams)} left)`; the second named exactly `goldCopy.todoCopy.extraGold` (`No, this is extra`). Clicking them calls `onAnswer(true)` and `onAnswer(false)`. An element with test id **`gd-rough-reduction`** holds the sentence `Saving as Yes reduces the rough entry by {formatGrams(fineGramsAdded)} of fine gold. When it reaches zero it disappears.` The test builds the remaining grams as `175 - 54.96 = 120.04`, **the drawing says `about 115 g left`** : print the number from the prop (`120.04 g`); the drawing's 115 is wrong (report it). The drawn line `You told us about 175 g of gold for Mrs X after your statement import.` needs the member name, which the prompt payload does not carry: **not rendered, MISSING 12**.

**Footer of `AddGoldFlow` (decision):** steps 1 and 2 (`GoldTypeStep`, `SgbStep`, `EtfStep`) render no buttons of their own; `AddGoldFlow` draws `Back` (secondary; absent on step 1) and `Continue` (primary) under them (the words are `assetsSharedCopy.steps.back` and `.continue`). `Continue` is `disabled` until the step's required values exist: step 1 needs `gold_type` and `member_id`; SGB details need `sgb_series_id` and grams; ETF details need `scheme_id` and units (decision, not drawn). **V1 draws `Back | Save` at the SGB details step, G4 draws `Back | Continue`: a drawing conflict (MISSING 13); build `Continue` and go to Review as the three-step indicator says.** `GoldPurchaseStep` and `GoldReviewStep` draw their own buttons. `AddGoldFlow` props (test): `members`, `initialStep`, `initialValues`, `onSave`, `onCancel`. Optional extras (**decisions, not forced by the test; both optional so the test stays green**): `roughPrompt?` and `onRoughAnswer?: (yes: boolean) => void` (when `roughPrompt` is present the Review step shows `RoughEntryPrompt` with `fineGramsAdded` = the holding's `fine_grams`), and `physicalStep?: ReactNode` (shown as the Details step when `gold_type` is `physical`; **the physical details form is card A-G3's `PhysicalGoldStep`, which does not exist yet and you must not import: MISSING 14, Claude passes it in at wiring**). `onSave` is called with the accumulated values object (what `initialValues` plus every step's `onChange` built); mapping it to the `POST /gold/holdings` body is Claude's. `onCancel` is wired to a visible `Cancel` text button: **no `Cancel` word is drawn in any of the seven states, so the button is MISSING 15: do not draw it; the prop stays unused until Claude gives the wording**.

### G3 state 1

```text
Strings:
1
Type
2
Details
3
Purchase
What kind of gold is it?
Pick one. You can add more later.
SGB
Sovereign Gold Bond. Counted in grams. Priced at the Unifolio gold rate.
Gold ETF
Units in your demat account. Priced at the day's NAV.
Gold fund
Fund of funds. Already imported if it is in your statement.
Physical gold
Jewellery, coins, bars. Grams and purity.
Owner *
Mrs X
▾
Joint? Choose the first holder and add a note later.
Held in
Locker / home
▾
Optional. Helps with filters.
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:760px; margin:0 auto
div.steps |
div.st.on |
i |
div.st |
i |
div.st |
i |
h5 | font-family:var(--font-head); font-size:20px; margin:0 0 4px; color:var(--text)
div.hint | margin-bottom:12px
div.tilepick |
div |
b |
span |
div |
b |
span |
div |
b |
span |
div.on |
b |
span |
div.fgrid | margin-top:16px
div.field |
label |
div.in |
span |
span |
div.h |
div.field |
label |
div.in |
span |
span |
div.h |
div | display:flex; justify-content:flex-end; margin-top:18px
span.mb.g |

Notes:
1. Selecting Gold Fund shows a note and no form, because that holding is already in the MF tables (G12).
2. Owner picker is the existing member list. One owner per gold holding.
```

### G4 state 1

```text
Strings:
✓
Type
2
Details
3
Purchase
SGB series *
SGB 2020-21 Series I
▾
Search by name or ISIN
Investment name
SGB 2020-21 Series I
auto
Issue date
28 Apr 2020
auto
Issue price
₹4,639 / g
auto
Maturity
28 Apr 2028
auto
8 years from issue
Interest rate
2.50% p.a., half-yearly
auto
Early redemption from
28 Apr 2025, on interest dates
auto
Grams *
20
1 unit = 1 g
Interest received will be calculated from the schedule: 12 payments of ₹1,159.75 = ₹13,917. You can correct any payment later.
Back
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:760px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.on |
i |
div.st |
i |
div.fgrid |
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
div.field |
label |
div.in |
span |
div.h |
div.banner.i | margin-top:14px
span |
div | display:flex; justify-content:space-between; margin-top:14px
span.mb |
span.mb.g |

Notes:
1. Green fields are auto and editable. Source: sgb_series, loaded by an admin script from RBI notifications.
2. Interest is always on the issue price, even for exchange purchases at a different price.
```

### G5 state 1

```text
Strings:
✓
Type
2
Details
3
Purchase
Investment name *
Gold BeES
⌕
Nippon India ETF Gold BeES
Gold ETF · scheme code and ISIN filled on select
Other gold ETFs matching “Gold BeES”: none
Scheme code
Filled from the scheme master
auto
Gram factor per unit
0.0088 g (illustrative)
auto
From the AMC disclosure, as on the date shown. Used only for fine-gold totals.
Units *
6,000
Price used for value
NAV · AMFI · 30 Sep 2026
auto
Exchange closing price needs a market-data licence
Back
Continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:760px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.on |
i |
div.st |
i |
div.field |
label |
div.in |
span |
span |
div | border:1px solid var(--line); border-radius:10px; margin:6px 0 14px; overflow:hidden
div | padding:9px 12px; background:var(--card); color:var(--text)
b |
div.hint |
div | padding:9px 12px; color:var(--muted)
div.fgrid |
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
div.h |
div.field |
label |
div.in |
span |
div.field |
label |
div.in.auto |
span |
span.badge.ok |
div.h |
div | display:flex; justify-content:space-between; margin-top:14px
span.mb |
span.mb.g |

Notes:
1. Same scheme search that the MF flows use over schemes, filtered to gold categories.
2. Price label says NAV, not "closing price", so the user knows (Q17).
```

### G7 state 1

```text
Strings:
✓
Type
✓
Details
3
Purchase
I know the
Units and price
Units and amount
Date
Units
Price per unit
Amount
12 Mar 2022
2,000
₹46.20
auto
₹92,400
✕
10 Jan 2024
2,000
₹54.80
auto
₹1,09,600
✕
15 Oct 2025
2,000
₹104.50
auto
₹2,09,000
✕
Holding total
6,000
₹68.50 average
₹4,11,000
+ Add another purchase
Charges (brokerage, GST) are optional per row
Back
Review

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:820px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.done |
i |
div.st.on |
i |
div | display:flex; gap:10px; align-items:center; margin-bottom:10px
span.hint |
div.chips |
span.on |
span |
table.mt |
thead |
tr |
th |
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
td | text-align:right
td | text-align:right
td | text-align:right
span.badge.ok |
td.m |
tr |
td |
td | text-align:right
td | text-align:right
td | text-align:right
span.badge.ok |
td.m |
tr |
td |
td | text-align:right
td | text-align:right
td | text-align:right
span.badge.ok |
td.m |
tr.tot |
td |
td | text-align:right
td | text-align:right
td | text-align:right
div | margin:10px 0
span.mb.sm |
span.hint | margin-left:8px
div | display:flex; justify-content:space-between; margin-top:8px
span.mb |
span.mb.g |

Notes:
1. A single purchase costs the user nothing extra: one row is pre-opened.
2. Each row becomes an asset_cash_flows purchase. Average price and total are calculated.
3. Dates in the future are rejected; units and amount must be positive.
```

### G8 state 1

```text
Strings:
✓
Type
✓
Details
3
Purchase
Nippon India ETF Gold BeES · Mr X
Units
6,000
Invested
₹4,11,000
Price today
₹136.40 · NAV · AMFI · 30 Sep 2026
Value today
₹8,18,400
Profit / loss
₹4,07,400 · 99.12%
XIRR
31.16%
XIRR is hidden for holdings under one year; return % is shown instead.
Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.
Back
Save holding

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:640px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.done |
i |
div.st.on |
i |
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b.pos |
div.kv |
b |
div.banner | margin-top:12px
span |
div.mini-disc |
div | display:flex; justify-content:space-between; margin-top:14px
span.mb |
span.mb.g |

Notes:
1. Saving lands on the holding page (G9) with a toast "Added". The Gold page totals and net-worth tiles refresh.
```

### V1 state 1

```text
Strings:
✓
Type
2
Details
3
Review
Which SGB? *
april 2020
⌕
SGB 2020-21 Series I
Subscribed 20 to 24 Apr 2020 · issued 28 Apr 2020 · ₹4,639 / g (₹4,589 online)
SGB 2019-20 Series XII · issued 3 Mar 2020
Grams *
20
1 unit = 1 g
How did you buy it?
At issue
Applied online (₹50 off)
Later, on the exchange
Purchase date
28 Apr 2020
auto
Purchase price
₹4,639 / g
auto
Maturity
28 Apr 2028 · early exit from Apr 2025
auto
Interest
2.50% a year on ₹4,639, every 28 Apr and 28 Oct
auto
12 interest payments so far, ₹1,159.75 each =
₹13,917
. Value today 20 g × ₹15,500 =
₹3,10,000
· Unifolio gold rate 999 · 30 Sep 2026.
Back
Save

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:780px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.on |
i |
div.st |
i |
div.field |
label |
div.in |
span |
span |
div | border:1px solid var(--line); border-radius:12px; margin:6px 0 14px; overflow:hidden
div | padding:9px 12px; background:var(--card); color:var(--text)
b |
div.hint |
div | padding:9px 12px; color:var(--muted)
div.fgrid |
div.field |
label |
div.in |
span |
div.h |
div.field |
label |
div.chips |
span.on |
span |
span |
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
div.banner.i | margin-top:14px
span |
b |
b |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Typed: the search and the grams. Everything green comes from sgb_series.
2. "Later, on the exchange" reveals a date and price field; interest stays on the issue price (PDF §06).
3. When RBI publishes this series' final redemption price (Apr 2028), the holding closes itself at that price and moves to Past holdings.
```

### W2 state 1

```text
Strings:
✓
Type
✓
Details
3
Review
22K necklace set · Mrs X
Gold weight
60 g · 22K
Fine gold
54.96 g
Value today
₹8.52 L
Unifolio gold rate · 999 · 30 Sep 2026
Is this part of your rough entry of about 175 g?
You told us about 175 g of gold for Mrs X after your statement import.
Yes, take it out of the rough entry (about 115 g left)
No, this is extra
Saving as Yes reduces the rough entry by 54.96 g of fine gold. When it reaches zero it disappears.
Back
Save holding

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:780px; margin:0 auto
div.steps |
div.st.done |
i |
div.st.done |
i |
div.st.on |
i |
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.kv |
b |
span.hint |
div.banner.w | margin-top:12px
span |
b |
div.chips |
span.on |
span |
div.hint | margin-top:8px
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Default answer is Yes when the rough entry is for the same member. New wording, needs owner approval before any packet.
2. Quick-capture “500 g+” is stored as 600 g. A rough property is created as “keep my value fixed”.
3. Tested both ways: replaced when answered Yes, untouched when No (spec 12.A.2).
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these seven mockups, plus the strings the red test itself asserts, are used, verbatim, through keys. A string you need that is not listed goes under "strings flagged NEW" and stays out of the code.** W2's wording is owner-approved, and only its mockup-drawn strings are used. Names, numbers and dates drawn are illustrative: they come from props.

**Already keyed and reused (exact text, files read-only):** `goldCopy.steps` (`Type`, `Details`, `Review`), `goldCopy.types` (`SGB`, `Gold ETF`, `Gold fund`, `Physical gold`), `goldCopy.disclaimer`, `goldCopy.rateTitle` (`Unifolio gold rate · 999`), `goldCopy.todoCopy.roughPrompt` (`Is this part of your rough entry of about {grams} g?`), `goldCopy.todoCopy.extraGold` (`No, this is extra`), `assetsSharedCopy.steps.back` (`Back`), `.continue` (`Continue`), `.review` (`Review`).

**NEW copy keys, created by you in ONE new file `frontend/src/features/gold/goldAddCopy.ts`, exporting `export const goldAddCopy = { ... } as const;` (do NOT edit `goldCopy.ts`; card A-G1 and card A-G3 add their own files). Exactly these keys:**
- `type.title`: `What kind of gold is it?`; `type.hint`: `Pick one. You can add more later.` [G3]
- `type.desc.sgb`: `Sovereign Gold Bond. Counted in grams. Priced at the Unifolio gold rate.`; `type.desc.etf`: `Units in your demat account. Priced at the day's NAV.`; `type.desc.fund`: `Fund of funds. Already imported if it is in your statement.`; `type.desc.physical`: `Jewellery, coins, bars. Grams and purity.` [G3]
- `owner.label`: `Owner *`; `owner.hint`: `Joint? Choose the first holder and add a note later.` [G3]
- `heldIn.label`: `Held in`; `heldIn.hint`: `Optional. Helps with filters.`; `heldIn.lockerHome`: `Locker / home` [G3]
- `auto`: `auto` [G4, G5, G7, V1]
- `sgb.which`: `Which SGB? *`; `sgb.searchHint`: `Search by name or ISIN`; `sgb.issued`: `issued`; `sgb.online`: `online` [V1, G4]
- `sgb.name`: `Investment name`; `sgb.issueDate`: `Issue date`; `sgb.issuePrice`: `Issue price`; `sgb.rate`: `Interest rate`; `sgb.maturity`: `Maturity`; `sgb.earlyFrom`: `Early redemption from` [G4]
- `sgb.rateSuffix`: `% p.a., half-yearly`; `sgb.perGram`: `/ g` [G4]
- `sgb.grams`: `Grams *`; `sgb.gramsHint`: `1 unit = 1 g` [G4, V1]
- `sgb.howBought`: `How did you buy it?`; `sgb.atIssue`: `At issue`; `sgb.appliedOnline`: `Applied online`; `sgb.laterExchange`: `Later, on the exchange`; `sgb.purchaseDate`: `Purchase date`; `sgb.purchasePrice`: `Purchase price` [V1]
- `etf.name`: `Investment name *`; `etf.gramFactor`: `Gram factor per unit`; `etf.gramFactorHint`: `From the AMC disclosure, as on the date shown. Used only for fine-gold totals.`; `etf.units`: `Units *`; `etf.priceLabel`: `Price used for value`; `etf.priceSource`: `NAV · AMFI`; `etf.licenceHint`: `Exchange closing price needs a market-data licence` [G5] (`etf.resultHint`: `Gold ETF · scheme code and ISIN filled on select` [G5])
- `purchase.iKnow`: `I know the`; `purchase.unitsPrice`: `Units and price`; `purchase.unitsAmount`: `Units and amount`; `purchase.date`: `Date`; `purchase.units`: `Units`; `purchase.price`: `Price per unit`; `purchase.amount`: `Amount`; `purchase.total`: `Holding total`; `purchase.average`: `average`; `purchase.add`: `+ Add another purchase`; `purchase.charges`: `Charges (brokerage, GST) are optional per row` [G7]
- `review.weight`: `Gold weight`; `review.fine`: `Fine gold`; `review.value`: `Value today`; `review.invested`: `Invested`; `review.profit`: `Profit / loss`; `review.xirr`: `XIRR`; `review.xirrNote`: `XIRR is hidden for holdings under one year; return % is shown instead.`; `review.save`: `Save holding` [G8, W2]
- `rough.yes`: `Yes, take it out of the rough entry`; `rough.left`: `(about {grams} left)`; `rough.reduction`: `Saving as Yes reduces the rough entry by {grams} of fine gold. When it reaches zero it disappears.` [W2]
- `dash`: one en dash, U+2013

**Drawn but NOT built (add no keys):** the shell and the plan's page chrome; `Subscribed 20 to 24 Apr 2020`; `(₹50 off)`; `8 years from issue`; `Interest received will be calculated from the schedule ...`; `12 interest payments so far ...`; `Value today 20 g × ₹15,500 = ...`; `Scheme code`, `Filled from the scheme master`; `Other gold ETFs matching “Gold BeES”: none`; the `(illustrative)` after `0.0088 g` (a drawing marker, never UI); `Price today ...`; `Units` row of G8; `You told us about 175 g of gold for Mrs X after your statement import.`; the mockup annotations (team notes). `Continue`, `Back` and `Review` are reused from `assetsSharedCopy.steps`.

**The `✓` and the digits of the step circles are not copy** (characters of the indicator). Strings the test asserts that are not above: none beyond `goldCopy`.

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by `frontend/src/features/gold/AddGoldFlow.test.tsx` unless marked decision):**

| File (all under `frontend/src/features/gold/`) | Export | Props the test passes |
|---|---|---|
| `AddGoldFlow.tsx` | `AddGoldFlow` | `members` (`{ id: string; name: string }[]`), `initialStep` (1-based number), `initialValues` (an object, `{}` in the test), `onSave`, `onCancel`; decision, optional: `roughPrompt?`, `onRoughAnswer?`, `physicalStep?` |
| `GoldTypeStep.tsx` | `GoldTypeStep` | `members`, `value` (`{ gold_type, member_id, held_in }`, `held_in` is `"locker_home"` in the test), `onChange(next)` |
| `SgbStep.tsx` | `SgbStep` | `value` (`{ grams: string; series?: SeriesRow }`), `onSearch(query) => Promise<{ series: SeriesRow[] }>`, `onChange(next)` |
| `EtfStep.tsx` | `EtfStep` | `value` (`{ units: string }`), `onSearch(query) => Promise<{ schemes: EtfScheme[] }>`, `onChange(next)` |
| `GoldPurchaseStep.tsx` | `GoldPurchaseStep` | `purchases` (`{ date, units, price, amount }[]`, all strings), `totals` (`{ units, average_price, amount }`), `onChange(purchases)`, `onBack`, `onReview` |
| `GoldReviewStep.tsx` | `GoldReviewStep` | `data` (the holding response), `onSave`, `onBack`; decision: `children?` |
| `RoughEntryPrompt.tsx` | `RoughEntryPrompt` | `prompt`, `fineGramsAdded`, `remainingFineGrams`, `onAnswer(yes)`, `value?` (test file: `PhysicalGoldStep.test.tsx`, card A-G3) |
| `goldAddCopy.ts` | `goldAddCopy` | the NEW keys of section 4 |
| `goldAdd.types.ts` | types | below |

**Types (decision: one new file `goldAdd.types.ts`, mirroring the fixtures; the foundation types are not merged):** `SeriesRow { id, name, isin, issue_date, issue_date_derived, issue_price, online_price: string | null, rate_pct, maturity_date, first_premature_date }` (shape of `backend/app/api/gold.py::SeriesView`, fixture `sgb_series_search.json`); `EtfScheme { scheme_id, name, gram_factor, nav, nav_date }` (fixture `gold_etf_search.json`, hand-made by Codex, the backend has no route: MISSING); `RoughPromptData { asset_id, fine_grams, text }` (fixture `gold_rough_prompt.json`, hand-made); `GoldHoldingResponse { holding: Holding, gross_weight_g, purity_code, purity_factor, honest_number, pledged, ... }` with `Holding` as in `gold_holding_physical.json` (`id, name, gold_type, owners[{member_id,name,share_pct}], quantity, fine_grams, invested, value, gain, return_pct, xirr, status, as_of, source, cost_basis_kind, entry_precision, ...`). **Money is a decimal string end to end.** The values the steps pass to `onChange` use the backend `HoldingIn` names where one exists (`gold_type`, `member_id`, `held_in`, `sgb_series_id`, `scheme_id`, `bought_online_discount`, `cost_basis_kind`) plus the test's `gram_factor`, `purchase_price`, `grams`, `units`.

**Test ids (exact):** `gd-add-steps`, `gd-etf-gram-factor`, `gd-etf-price-source`, `gd-purchase-total`, `gd-review-fine-grams`, `gd-review-value`, `gd-rough-reduction`. Add no other `data-testid`.

**Gotchas the test forces (read each against the test file):**
1. **Exact accessible names.** `getByRole("button", { name: <type word>, exact: true })` in `GoldTypeStep`: name only from the title (`aria-labelledby`), description via `aria-describedby`. `getByLabelText("Investment name" | "Issue date" | "Issue price" | "Interest rate" | "Maturity" | "Early redemption from" | "Purchase price" | "Gram factor per unit")` are exact: the label element contains only that text (no `*`, no `auto` badge inside it). `getByRole("columnheader", { name: "Date" | "Units" | "Price per unit" | "Amount" })` exact. The ETF result button is named exactly the scheme name.
2. **Raw strings in inputs.** `toHaveValue(first.issue_date)` etc. compare with the fixture's strings (`2020-04-28`, `4639`, `2.5`, `0.0088`), not formatted text.
3. **Own state.** The test never re-renders with the new value, so `SgbStep` and `EtfStep` keep the picked series or scheme in their own `useState` (start from `value`).
4. `getByLabelText(/Owner/)` finds one element (the select); do not put the word `Owner` in any other label.
5. `getByRole("searchbox", { name: /Which SGB/ })` and `{ name: /Investment name/ }`: `type="search"` inputs. In the ETF step no other element is labelled `Investment name`.
6. Search is called as typed: `onSearch("april 2020")` (the full string, the test waits for it with `waitFor`); do not debounce it beyond what `waitFor`'s default timeout allows (no debounce is the safe choice).
7. After a pick `getByRole("button", { name: /<series name>/ })` is no longer required; but before it, every series appears as one button whose name contains its name and the two series names must not match each other's regex.
8. `gd-etf-price-source` must not contain `closing price`; `gd-etf-gram-factor` contains `auto`.
9. `gd-add-steps`: three `li`; first has `aria-current="step"` when `initialStep` is 1.
10. `getByText(copy.disclaimer)` and the name text in `GoldReviewStep` each match **one** element.
11. `fireEvent.click` on `+ Add another purchase` must call `onChange` **once** with the array of the test (plain objects, no ids or extra keys).
12. **No hook, no fetch, no router, no context** in any of the files: the test mounts them bare.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| step 1, nothing chosen | `initialValues = {}` | four type cards, none pressed; `Continue` disabled | G3 |
| step 1, type chosen | click `SGB` | card pressed, `onChange({ gold_type: "sgb", ... })` | G3 |
| step 1, Gold fund chosen | click `Gold fund` | **MISSING 4: a note and no form; wording not drawn** | G3 note 1 |
| step 2, SGB, before search | `value = { grams }` | search box, grams, no auto fields | V1 |
| step 2, SGB, results | `onSearch` resolves `sgb_series_search.json` | one button per series | V1 |
| step 2, SGB, no results or search error | | **MISSING: not drawn, no wording; render nothing under the box** | none |
| step 2, SGB, picked | click the first series | six auto fields filled, purchase block shown | G4, V1 |
| step 2, SGB, applied online | `series.online_price` set, click `Applied online` | `Purchase price` = online price, `onChange` with `bought_online_discount: true` | V1 |
| step 2, ETF, picked | `onSearch` resolves `gold_etf_search.json`, click the scheme | gram factor with `auto`, units, price source line | G5 |
| step 2, ETF, no results | | **MISSING: drawn text depends on the count (`Other gold ETFs matching ... none`); not rendered** | G5 |
| purchase rows | `purchases` of three rows | table, `Holding total`, `+ Add another purchase` | G7 |
| purchase rows, none yet | `purchases = []` | one empty row | G7 note 1 |
| purchase, invalid (future date, non-positive) | | **MISSING: drawn only as a note (G7 note 3), no message wording; build no validation message** | G7 note 3 |
| review | `gold_holding_physical.json` | summary, disclaimer, `Save holding` | G8 |
| review with rough entry | `roughPrompt` supplied | `RoughEntryPrompt` above the buttons, Yes pressed | W2 |
| rough prompt answered No | `value={false}` | `No, this is extra` pressed, Yes not | W2 |
| saving, save error | | **MISSING: not drawn, no prop: Claude's wiring** | none |
| loading, flag off, consent missing | | not this component | none |

**MISSING list (report each; do not decide):**
3. **`Held in` options:** only `Locker / home` is drawn; five backend values have no drawn label (`demat`, `rbi_retail_direct`, `bank`, `mf_folio`, `bank_locker`). Render the options for which a label is drawn and report.
4. **Gold fund selection:** the drawn note wording.
5. **Series result line:** `Subscribed 20 to 24 Apr 2020` has no field (the series payload has no subscription window).
6. **`(₹50 off)`:** a subtraction of two money strings, not allowed on the client and not in the payload.
7. **Interest and value sentences** of G4 and V1 and `8 years from issue`: need the schedule or sums.
8. **ETF `Scheme code`, `Other gold ETFs matching ...`:** no data in the scheme payload.
9. **Calculating the third purchase number (price or amount):** a multiplication of money; the endpoint does not exist. The step shows the values it is given.
10. **Accessible name of the row remove button (`✕`).**
11. **ETF `Units` and `Price today` rows of the review step:** not in the holding response.
12. **Member name in the rough-entry sentence.**
13. **SGB details footer:** V1 `Back | Save` versus G4 `Back | Continue`.
14. **Physical details step** is card A-G3's `PhysicalGoldStep`.
15. **`Cancel` control and wording.**
16. **Units formatter:** no `formatUnits` in `lib/format.ts`. Units are integers in the tests (`6000`); use `formatIndianInteger(BigInt(units))` when the string has no decimal point, and print any other string as given; list it in your report so Claude can promote a helper.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px from the rendered trees (tables below). The seven frames are narrow focus frames: one centred column, `max-width` 780 px, panel padding 22 px (a named difference where no `--space-*` equals it). Roles, not pixels: **step indicator** a horizontal row of three circles joined by lines, 24 px circles, the current one filled with the green primary tint, finished ones with a tick, upcoming ones outlined; labels 12.5 px bold. **Type cards (G3)** a 2x2 grid, each card a bordered 14 px radius block (no 14 px token: named difference), title 14 px bold, description 12 px muted, the selected card has the green tint and border; **fields** label 12 px bold above a 36 px high input, border `--line`, radius 11 px (named difference), hint 11.5 px muted below; **auto fields** (`.auto`) carry a green tint background (`--pos-bg`) and a small green `auto` pill at the right of the label row; **search results** a bordered list under the box, 13 px, hover tint; **purchase table (G7)** header 10 px bold uppercase muted, body 13 px, inputs inside cells, total row bold with a top border; **review rows (G8, W2)** label muted left, value bold right, 12.5 px, row height about 29 px; **rough banner (W2)** warning tint background (`--warn-bg`, text `--warn-text`), 14 px radius, the two chips are pills 12.5 px bold, the pressed one filled; **buttons** 32 px high, radius 11 px, `Back` secondary (surface, `--line` border), `Continue`, `Review` and `Save holding` the green primary (use `Button variant="primary"` from `frontend/src/components/Button.tsx`; MISSING: confirm it is the green primary other Gold and Real Estate cards use; never write the gradient as a hex). Radius 11, 14 and 18 px have no token; padding 5, 9, 11 and 22 px have none: list each as a named difference, add no token. Fonts: headings `--font-display`, body `--font-body`.

### G3 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 642 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 479 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 340 | 213 | 760 | 436 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tilepick | 362 | 337 | 716 | 138 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 665 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 362 | 491 | 716 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 491 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 491 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| on | 908 | 337 | 170 | 138 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 16px |
| steps | 362 | 235 | 716 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 362 | 511 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 511 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| hint | 362 | 308 | 716 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 362 | 559 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 730 | 559 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 992 | 594 | 86 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| st  | 643 | 235 | 83 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| st  | 497 | 235 | 71 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| st on | 362 | 235 | 59 | 24 | 12.5px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 41 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

### G4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 771 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 631 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 340 | 189 | 760 | 588 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 362 | 257 | 716 | 373 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 794 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| banner i | 362 | 644 | 716 | 63 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 257 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 257 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 441 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 441 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 544 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 544 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 361 | 348 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 361 | 348 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 362 | 211 | 716 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 362 | 277 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 730 | 277 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 362 | 381 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 730 | 381 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 362 | 461 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 730 | 461 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 362 | 564 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in    | 730 | 564 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 362 | 325 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 362 | 509 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### G5 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 703 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 563 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 340 | 189 | 760 | 520 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 362 | 435 | 716 | 206 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 726 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| field | 362 | 257 | 716 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 362 | 435 | 348 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 435 | 348 | 103 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in | 362 | 277 | 716 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| field | 362 | 556 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 556 | 348 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 362 | 211 | 716 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in auto   | 362 | 455 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 730 | 455 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in    | 362 | 576 | 348 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 730 | 576 | 348 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 730 | 503 | 348 | 34 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 375 | 356 | 690 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 730 | 624 | 348 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 992 | 655 | 86 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| st  | 643 | 211 | 83 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb | 362 | 655 | 62 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| st on | 497 | 211 | 71 | 24 | 12.5px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| st done | 362 | 211 | 59 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 41 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

### G7 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 636 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 451 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 310 | 213 | 820 | 408 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 332 | 319 | 776 | 203 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 638 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tot | 332 | 478 | 776 | 45 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| steps | 332 | 235 | 776 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 397 | 281 | 246 | 29 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| hint | 499 | 536 | 245 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb sm | 332 | 533 | 156 | 24 | 11.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| on | 397 | 281 | 111 | 29 | 12.5px 600 | rgb(252, 252, 252) | rgb(17, 17, 17) | 999px |
| mb g | 1033 | 567 | 75 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| m | 1057 | 340 | 51 | 46 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1057 | 386 | 51 | 46 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 1057 | 432 | 51 | 46 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| st on | 613 | 235 | 83 | 24 | 12.5px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| mb | 332 | 567 | 62 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| st done | 467 | 235 | 71 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| st done | 332 | 235 | 59 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 41 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |
| hint | 332 | 286 | 55 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| badge ok | 955 | 355 | 42 | 18 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |
| badge ok | 945 | 401 | 42 | 18 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |
| badge ok | 945 | 447 | 42 | 18 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |

### G8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 720 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 556 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 400 | 213 | 640 | 514 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 422 | 281 | 596 | 240 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 743 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mini-disc | 422 | 596 | 596 | 62 | 11px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| banner | 422 | 532 | 596 | 44 | 13px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 14px |
| kv | 443 | 329 | 554 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 443 | 357 | 554 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 443 | 386 | 554 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 443 | 415 | 554 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 443 | 444 | 554 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 443 | 472 | 554 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| steps | 422 | 235 | 596 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 908 | 672 | 110 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| st on | 703 | 235 | 83 | 24 | 12.5px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| mb | 422 | 672 | 62 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| pos | 891 | 449 | 106 | 19 | 12.5px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| st done | 557 | 235 | 71 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| st done | 422 | 235 | 59 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 41 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

### V1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 887 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 702 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 330 | 213 | 780 | 659 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| fgrid | 352 | 459 | 736 | 266 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 889 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| banner i | 352 | 739 | 736 | 63 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| field | 352 | 281 | 736 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in | 352 | 301 | 736 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| field | 352 | 459 | 358 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 459 | 358 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 642 | 358 | 82 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 642 | 358 | 82 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 730 | 479 | 358 | 64 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in auto   | 730 | 662 | 358 | 62 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| field | 352 | 562 | 358 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 562 | 358 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| steps | 352 | 235 | 736 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| in    | 352 | 479 | 358 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 352 | 582 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 730 | 582 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| in auto   | 352 | 662 | 358 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| hint | 365 | 379 | 710 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| h | 352 | 527 | 358 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| on | 730 | 479 | 70 | 29 | 12.5px 600 | rgb(252, 252, 252) | rgb(17, 17, 17) | 999px |
| mb | 352 | 818 | 62 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |

### W2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 686 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 171 | 1408 | 479 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 330 | 213 | 780 | 436 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 666 | 1408 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 352 | 281 | 736 | 153 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| banner w | 352 | 446 | 736 | 63 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 352 | 525 | 736 | 29 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 329 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 357 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 386 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| steps | 352 | 235 | 736 | 24 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 352 | 562 | 736 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| on | 352 | 525 | 319 | 29 | 12.5px 600 | rgb(252, 252, 252) | rgb(17, 17, 17) | 999px |
| hint | 871 | 391 | 196 | 19 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 978 | 595 | 110 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| mb | 352 | 595 | 62 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| st on | 633 | 235 | 72 | 24 | 12.5px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| st done | 487 | 235 | 71 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| st done | 352 | 235 | 59 | 24 | 12.5px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| id | 16 | 74 | 44 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

## 9. Accessibility and keyboard

The flow is one form-like region: the step indicator is an `ol` with `aria-current="step"`; on each step change focus moves to the step's heading (give each step heading `tabIndex={-1}` and focus it). Type cards are native buttons with `aria-pressed`, named by their title and described by their description. Every input has a visible `label`; required fields add `aria-required`; the `auto` badge is `aria-hidden` and the fact that the value is filled in automatically is conveyed by the `aria-describedby` hint (do not invent a string: if no drawn hint exists, add none). Search: `role="searchbox"`; the results list is a `ul` of buttons placed right after the input, the count is not announced (no drawn wording: MISSING). The purchase table is a real `table` with `th scope="col"`; the remove control is a native button. The rough-entry chips are native buttons with `aria-pressed`, Tab then Enter or Space. `Save holding`, `Continue`, `Review` and `Back` are native buttons with a visible focus ring (`--ui-focus`); a disabled `Continue` is a real `disabled` button. Errors, once the wiring supplies wording, use `role="alert"`. Motion respects `prefers-reduced-motion`; none is required.

## 10. Red tests and fixtures

**Red tests: handoff H-RT2** (`Docs/orchestration/2026-12-10-gre-h-rt2-handoff.md`; the files are merged on `batch/gre`; each test fails today only because the component files are missing). **Read each file before you build; it is the contract.**

| Test file | Test name (exact) | Components under test | Yours? |
|---|---|---|---|
| `frontend/src/features/gold/AddGoldFlow.test.tsx` | `step indicator shows Type, Details, Review` | `GoldTypeStep`, `AddGoldFlow` | yes |
| same | `SGB search box fills series, issue date, price, rate (V1)` | `SgbStep` | yes |
| same | `ETF step shows grams-per-unit auto field` | `EtfStep` | yes |
| same | `purchase step supports more than one purchase` | `GoldPurchaseStep` | yes |
| same | `review step shows fine grams and value` | `GoldReviewStep` | yes |
| `frontend/src/features/gold/PhysicalGoldStep.test.tsx` | `rough-entry prompt asks "Is this part of your rough entry of about 175 g?" with Yes default (W2)` | `RoughEntryPrompt` | **file belongs to card A-G3; you build the component, you cannot run this test (the file also imports `PhysicalGoldStep` and `LockerList`, which do not exist). Do not run it, do not edit it.** |
| same file | `physical step shows purity list and the three "how do you know the cost" options (V2)`, `locker list saves many pieces (V3)` | `PhysicalGoldStep`, `LockerList` | **card A-G3. Not yours. Stays red.** |
| `frontend/src/features/gold/QuickCapture.test.tsx` | `quick capture chips 1, 2, 5, 8, 10, 20, 50, 100 g (V4)`, `split row "Units adjusted for 10:1 split on 6 Feb" is visible (W3)` | `QuickCapture`, `UnitSplitRow` | **card A-G3. Not yours. Stays red.** |

**The files each card must create (from what the tests import):** `AddGoldFlow.test.tsx` imports `AddGoldFlow`, `GoldTypeStep`, `SgbStep`, `EtfStep`, `GoldPurchaseStep`, `GoldReviewStep`: **this card creates these six.** `PhysicalGoldStep.test.tsx` imports `PhysicalGoldStep`, `RoughEntryPrompt`, `LockerList`; `QuickCapture.test.tsx` imports `QuickCapture`, `UnitSplitRow`: **card A-G3 creates `PhysicalGoldStep`, `LockerList`, `QuickCapture`, `UnitSplitRow`; `RoughEntryPrompt` is created by this card (W2 is one of its states and `AddGoldFlow` shows it) and A-G3's test turns it green.** `AddGoldFlow.test.tsx` itself never mounts `RoughEntryPrompt`.

**Fixtures (merged, read-only, `frontend/src/features/gold/fixtures/`):** `sgb_series_search.json` (golden copy of `backend/tests/fixtures/gre/payloads/sgb_series_search.json`: two series, `online_price` null), `gold_holding_sgb.json` (golden: `holding.quantity` `20`, owner Mr X), `gold_holding_physical.json` (golden: `22K necklace set`, `fine_grams` `54.96`, `value` `851880`, owner Mrs X), `gold_etf_search.json` (**hand-made**: one scheme, `gram_factor` `0.0088`, `nav` `136.40`, `nav_date` `2026-09-30`), `gold_rough_prompt.json` (**hand-made**, shaped like the backend `RoughPrompt`: `fine_grams` `175`). Golden payloads: `backend/tests/fixtures/gre/payloads/gold_holding_sgb.json`, `gold_holding_physical.json`, `sgb_series_search.json`. A field you need that a fixture lacks: report it.

**Other tests that read names you touch (run them; they must stay green):** `frontend/src/features/gold/goldCopy.test.ts`, `frontend/src/features/assets-shared/assetsSharedCopy.test.ts`, `frontend/src/lib/format.test.ts`. Show each of the five tests failing for the stated reason, build until they pass, and add no test the packet does not name. If a test and the mockup disagree the test wins: list it.

**Test-versus-mockup conflicts already found (the test wins; list them in your report, do not stop):** (a) step 3 is `Purchase` in G3, G4, G5, G7, G8 and `Review` in V1, W2; the test and `goldCopy.steps` say `Review`. (b) The inputs hold raw strings (`2020-04-28`, `4639`, `2.5`, `0.0088`), the drawings show `28 Apr 2020`, `₹4,639 / g`, `2.50% p.a., half-yearly`, `0.0088 g (illustrative)`. (c) `formatRupees` rounds to whole rupees: the test builds `₹136` for NAV `136.40` (drawn `₹136.40`) and `₹69` for average `68.50` (drawn `₹68.50`), and the review value `₹8,51,880` (W2 draws `₹8.52 L`). (d) W2 draws `about 115 g left`; 175 minus 54.96 is 120.04, so the number printed from the prop is `120.04 g`. (e) G3 and G4 draw the SGB picker as a `SGB series *` select with a caret; V1 and the test make it a search box labelled `Which SGB? *`. (f) V1 ends the SGB details with `Save`, G4 with `Continue`.

## 11. Allowed and forbidden files

**Allowed to create (only these nine files), all under `frontend/src/features/gold/`:**
- `AddGoldFlow.tsx`, `GoldTypeStep.tsx`, `SgbStep.tsx`, `EtfStep.tsx`, `GoldPurchaseStep.tsx`, `GoldReviewStep.tsx`, `RoughEntryPrompt.tsx`
- `goldAddCopy.ts` (exactly the NEW keys of section 4, nothing more)
- `goldAdd.types.ts` (the types of section 5, nothing else)

Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `PriceSourceLine.tsx` do; **no new stylesheet, no CSS module, no new colour token.** **Allowed to edit: none.**

**Forbidden (read and import only):** `backend/**`; `frontend/src/features/gold/goldCopy.ts`, `goldCopy.test.ts`, every `*.test.tsx` and every file in `frontend/src/features/gold/fixtures/`; the files of card A-G1 (`GoldDashboardPage`, `GoldTiles`, `GoldHoldingsTable`, `GoldAllocationDonut`, `GoldEmptyState`, `GoldFilters`, `GoldDisclaimer`, `goldDashboardCopy.ts`) and of card A-G3 (`PhysicalGoldStep`, `LockerList`, `QuickCapture`, `UnitSplitRow`): never import them, never create them; `frontend/src/features/assets-shared/**` (imported, never edited); `frontend/src/lib/**` (a missing helper is reported, not added); `frontend/src/shell/**` (including `paths.ts`, the registry and the routes); `frontend/src/components/**`; `frontend/src/features/mutual-funds/**` (the step bar there is a pattern to copy, not to import); `frontend/src/features/real-estate/**`; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-g2 test src/features/gold/AddGoldFlow.test.tsx src/features/gold/goldCopy.test.ts src/features/assets-shared/assetsSharedCopy.test.ts src/lib/format.test.ts`, then `... ag-gre-g2 types`, `... ag-gre-g2 lint src/features/gold`, and `... ag-gre-g2 build` at the end. **Do not pass the directory `src/features/gold` to the test command**: it would also run `GoldDashboardPage.test.tsx` (card A-G1), `PhysicalGoldStep.test.tsx` and `QuickCapture.test.tsx` (card A-G3), which stay red here. **`types` and `build` will report the missing imports of those red test files; that is expected: list the exact errors that come from files other than yours and fix none of them.** No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-G2
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-G2, the Add gold flow (type, SGB, gold ETF, purchases, review and the rough-entry question). Folder to open: C:\Users\Dell\ag-gre-g2. Branch: ag/gre-g2. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-g2-packet.md), then the red test frontend/src/features/gold/AddGoldFlow.test.tsx and the fixtures in frontend/src/features/gold/fixtures/. Show the five tests failing (the component files are missing), build only the nine allowed files in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. The components are presentational: props in, callbacks out, no fetch, no hook, no router. RoughEntryPrompt is yours to build but its test sits in PhysicalGoldStep.test.tsx (card A-G3): do not run or edit that file, and leave PhysicalGoldStep, LockerList, QuickCapture and UnitSplitRow to card A-G3. Where a red test and the mockup differ the test wins (section 10 lists the known cases); otherwise the mockup wins over every sentence of this packet. If a field, string or file is missing (every item marked MISSING), report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through goldAddCopy and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Money is a decimal string end to end: never toFixed, Number, parseFloat or arithmetic; never calculate the third purchase number. No literal colours, sizes or radii: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/**, the shell, goldCopy.ts or the fixtures.
```

## Appendix A. Reference markup (verbatim, light)

### G3 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G3</span><h3>Add gold · step 1 of 3: what and whose</h3></div><p class="mocknote">Focus layout (no sidebar), like the import flow. The type decides which fields appear next, so nobody sees a field that does not apply.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup G3</span></div><div class="inner" style="padding:22px;max-width:760px;margin:0 auto"><div class="steps"><div class="st on"><i>1</i>Type</div><div class="ln"></div><div class="st "><i>2</i>Details</div><div class="ln"></div><div class="st "><i>3</i>Purchase</div></div><h5 style="font-family:var(--font-head);font-size:20px;margin:0 0 4px;color:var(--text)">What kind of gold is it?</h5><div class="hint" style="margin-bottom:12px">Pick one. You can add more later.</div><div class="tilepick"><div><b>SGB</b><span>Sovereign Gold Bond. Counted in grams. Priced at the Unifolio gold rate.</span></div><div><b>Gold ETF</b><span>Units in your demat account. Priced at the day's NAV.</span></div><div><b>Gold fund</b><span>Fund of funds. Already imported if it is in your statement.</span></div><div class="on"><b>Physical gold</b><span>Jewellery, coins, bars. Grams and purity.</span></div></div><div class="fgrid" style="margin-top:16px"><div class="field"><label>Owner *</label><div class="in   "><span>Mrs X</span><span>▾</span></div><div class="h">Joint? Choose the first holder and add a note later.</div></div><div class="field"><label>Held in</label><div class="in   "><span>Locker / home</span><span>▾</span></div><div class="h">Optional. Helps with filters.</div></div></div><div style="display:flex;justify-content:flex-end;margin-top:18px"><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Selecting Gold Fund shows a note and no form, because that holding is already in the MF tables (G12).</span></div><div><i>2</i><span>Owner picker is the existing member list. One owner per gold holding.</span></div></div></div>
```

### G4 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G4</span><h3>Add gold · step 2: SGB</h3></div><p class="mocknote">The investor types only the series. Issue price, dates and interest come from the series master.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup G4</span></div><div class="inner" style="padding:22px;max-width:760px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st on"><i>2</i>Details</div><div class="ln"></div><div class="st "><i>3</i>Purchase</div></div><div class="fgrid"><div class="field"><label>SGB series *</label><div class="in   "><span>SGB 2020-21 Series I</span><span>▾</span></div><div class="h">Search by name or ISIN</div></div><div class="field"><label>Investment name</label><div class="in auto  "><span>SGB 2020-21 Series I</span><span class="badge ok">auto</span></div></div><div class="field"><label>Issue date</label><div class="in auto  "><span>28 Apr 2020</span><span class="badge ok">auto</span></div></div><div class="field"><label>Issue price</label><div class="in auto  "><span>₹4,639 / g</span><span class="badge ok">auto</span></div></div><div class="field"><label>Maturity</label><div class="in auto  "><span>28 Apr 2028</span><span class="badge ok">auto</span></div><div class="h">8 years from issue</div></div><div class="field"><label>Interest rate</label><div class="in auto  "><span>2.50% p.a., half-yearly</span><span class="badge ok">auto</span></div></div><div class="field"><label>Early redemption from</label><div class="in auto  "><span>28 Apr 2025, on interest dates</span><span class="badge ok">auto</span></div></div><div class="field"><label>Grams *</label><div class="in   "><span>20</span></div><div class="h">1 unit = 1 g</div></div></div><div class="banner i" style="margin-top:14px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Interest received will be calculated from the schedule: 12 payments of ₹1,159.75 = ₹13,917. You can correct any payment later.</span></div><div style="display:flex;justify-content:space-between;margin-top:14px"><span class="mb">Back</span><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Green fields are auto and editable. Source: <code>sgb_series</code>, loaded by an admin script from RBI notifications.</span></div><div><i>2</i><span>Interest is always on the issue price, even for exchange purchases at a different price.</span></div></div></div>
```

### G5 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G5</span><h3>Add gold · step 2: Gold ETF</h3></div><p class="mocknote">Search by name or ISIN fills the scheme code and gram factor. Price will come from AMFI NAV.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup G5</span></div><div class="inner" style="padding:22px;max-width:760px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st on"><i>2</i>Details</div><div class="ln"></div><div class="st "><i>3</i>Purchase</div></div><div class="field"><label>Investment name *</label><div class="in"><span>Gold BeES</span><span>⌕</span></div></div><div style="border:1px solid var(--line);border-radius:10px;margin:6px 0 14px;overflow:hidden"><div style="padding:9px 12px;background:var(--card);color:var(--text)"><b>Nippon India ETF Gold BeES</b><div class="hint">Gold ETF · scheme code and ISIN filled on select</div></div><div style="padding:9px 12px;color:var(--muted)">Other gold ETFs matching “Gold BeES”: none</div></div><div class="fgrid"><div class="field"><label>Scheme code</label><div class="in auto  "><span>Filled from the scheme master</span><span class="badge ok">auto</span></div></div><div class="field"><label>Gram factor per unit</label><div class="in auto  "><span>0.0088 g (illustrative)</span><span class="badge ok">auto</span></div><div class="h">From the AMC disclosure, as on the date shown. Used only for fine-gold totals.</div></div><div class="field"><label>Units *</label><div class="in   "><span>6,000</span></div></div><div class="field"><label>Price used for value</label><div class="in auto  "><span>NAV · AMFI · 30 Sep 2026</span><span class="badge ok">auto</span></div><div class="h">Exchange closing price needs a market-data licence</div></div></div><div style="display:flex;justify-content:space-between;margin-top:14px"><span class="mb">Back</span><span class="mb g">Continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Same scheme search that the MF flows use over <code>schemes</code>, filtered to gold categories.</span></div><div><i>2</i><span>Price label says NAV, not "closing price", so the user knows (Q17).</span></div></div></div>
```

### G7 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G7</span><h3>Add gold · step 3: the purchase (and more than one)</h3></div><p class="mocknote">Ask for the two numbers on the bill; calculate the third. Several purchases are normal (SIPs, top-ups), so every purchase is a dated row and XIRR works.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup G7</span></div><div class="inner" style="padding:22px;max-width:820px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st done"><i>✓</i>Details</div><div class="ln"></div><div class="st on"><i>3</i>Purchase</div></div><div style="display:flex;gap:10px;align-items:center;margin-bottom:10px"><span class="hint">I know the</span><div class="chips"><span class="on">Units and price</span><span class="">Units and amount</span></div></div><table class="mt"><thead><tr><th>Date</th><th style="text-align:right">Units</th><th style="text-align:right">Price per unit</th><th style="text-align:right">Amount</th><th></th></tr></thead><tbody><tr><td>12 Mar 2022</td><td style="text-align:right">2,000</td><td style="text-align:right">₹46.20</td><td style="text-align:right"><span class="badge ok">auto</span> ₹92,400</td><td class="m">✕</td></tr><tr><td>10 Jan 2024</td><td style="text-align:right">2,000</td><td style="text-align:right">₹54.80</td><td style="text-align:right"><span class="badge ok">auto</span> ₹1,09,600</td><td class="m">✕</td></tr><tr><td>15 Oct 2025</td><td style="text-align:right">2,000</td><td style="text-align:right">₹104.50</td><td style="text-align:right"><span class="badge ok">auto</span> ₹2,09,000</td><td class="m">✕</td></tr><tr class="tot"><td>Holding total</td><td style="text-align:right">6,000</td><td style="text-align:right">₹68.50 average</td><td style="text-align:right">₹4,11,000</td><td></td></tr></tbody></table><div style="margin:10px 0"><span class="mb sm">+ Add another purchase</span> <span class="hint" style="margin-left:8px">Charges (brokerage, GST) are optional per row</span></div><div style="display:flex;justify-content:space-between;margin-top:8px"><span class="mb">Back</span><span class="mb g">Review</span></div></div></div><div class="mock-annot"><div><i>1</i><span>A single purchase costs the user nothing extra: one row is pre-opened.</span></div><div><i>2</i><span>Each row becomes an <code>asset_cash_flows</code> purchase. Average price and total are calculated.</span></div><div><i>3</i><span>Dates in the future are rejected; units and amount must be positive.</span></div></div></div>
```

### G8 state 1

```html
<div id="mk-gold" class="mkroot"><div class="mockhead"><span class="id">G8</span><h3>Add gold · review and save</h3></div><p class="mocknote">Shows what the user will see before saving: today's value, profit, XIRR preview. Price always carries source and date.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup G8</span></div><div class="inner" style="padding:22px;max-width:640px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st done"><i>✓</i>Details</div><div class="ln"></div><div class="st on"><i>3</i>Purchase</div></div><div class="panel"><h6>Nippon India ETF Gold BeES · Mr X</h6><div class="kv">Units<b>6,000</b></div><div class="kv">Invested<b>₹4,11,000</b></div><div class="kv">Price today<b>₹136.40 · NAV · AMFI · 30 Sep 2026</b></div><div class="kv">Value today<b>₹8,18,400</b></div><div class="kv">Profit / loss<b class="pos">₹4,07,400 · 99.12%</b></div><div class="kv">XIRR<b>31.16%</b></div></div><div class="banner" style="margin-top:12px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>XIRR is hidden for holdings under one year; return % is shown instead.</span></div><div class="mini-disc">Values use the price, source and date shown and may differ from what you receive on sale. Physical gold is valued on gold content only; jewellers may deduct further on resale. SGB interest is estimated from the issue schedule unless updated. Past gold returns do not indicate future returns.</div><div style="display:flex;justify-content:space-between;margin-top:14px"><span class="mb">Back</span><span class="mb g">Save holding</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Saving lands on the holding page (G9) with a toast "Added". The Gold page totals and net-worth tiles refresh.</span></div></div></div>
```

### V1 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V1</span><h3>SGB in two typed fields</h3></div><p class="mocknote">One search box takes a series name, an ISIN or a month. The tranche master (all 67 tranches, seeded from RBI press releases) fills the rest.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V1</span></div><div class="inner" style="padding:22px;max-width:780px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st on"><i>2</i>Details</div><div class="ln"></div><div class="st "><i>3</i>Review</div></div><div class="field"><label>Which SGB? *</label><div class="in"><span>april 2020</span><span>⌕</span></div></div>
  <div style="border:1px solid var(--line);border-radius:12px;margin:6px 0 14px;overflow:hidden"><div style="padding:9px 12px;background:var(--card);color:var(--text)"><b>SGB 2020-21 Series I</b><div class="hint">Subscribed 20 to 24 Apr 2020 · issued 28 Apr 2020 · ₹4,639 / g (₹4,589 online)</div></div><div style="padding:9px 12px;color:var(--muted)">SGB 2019-20 Series XII · issued 3 Mar 2020</div></div>
  <div class="fgrid"><div class="field"><label>Grams *</label><div class="in   "><span>20</span></div><div class="h">1 unit = 1 g</div></div><div class="field"><label>How did you buy it?</label><div class="chips"><span class="on">At issue</span><span class="">Applied online (₹50 off)</span><span class="">Later, on the exchange</span></div></div><div class="field"><label>Purchase date</label><div class="in auto  "><span>28 Apr 2020</span><span class="badge ok">auto</span></div></div><div class="field"><label>Purchase price</label><div class="in auto  "><span>₹4,639 / g</span><span class="badge ok">auto</span></div></div><div class="field"><label>Maturity</label><div class="in auto  "><span>28 Apr 2028 · early exit from Apr 2025</span><span class="badge ok">auto</span></div></div><div class="field"><label>Interest</label><div class="in auto  "><span>2.50% a year on ₹4,639, every 28 Apr and 28 Oct</span><span class="badge ok">auto</span></div></div></div>
  <div class="banner i" style="margin-top:14px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>12 interest payments so far, ₹1,159.75 each = <b>₹13,917</b>. Value today 20 g × ₹15,500 = <b>₹3,10,000</b> · Unifolio gold rate 999 · 30 Sep 2026.</span></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Back</span><span class="mb g">Save</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Typed: the search and the grams. Everything green comes from <code>sgb_series</code>.</span></div><div><i>2</i><span>"Later, on the exchange" reveals a date and price field; interest stays on the issue price (PDF §06).</span></div><div><i>3</i><span>When RBI publishes this series' final redemption price (Apr 2028), the holding closes itself at that price and moves to Past holdings.</span></div></div></div>
```

### W2 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W2</span><h3>Adding gold when a rough entry already exists</h3></div><p class="mocknote">A rough entry is replaced, never duplicated. The question appears on every add, locker-list save and new property while a rough entry exists.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup W2</span></div><div class="inner" style="padding:22px;max-width:780px;margin:0 auto"><div class="steps"><div class="st done"><i>✓</i>Type</div><div class="ln"></div><div class="st done"><i>✓</i>Details</div><div class="ln"></div><div class="st on"><i>3</i>Review</div></div><div class="panel"><h6>22K necklace set · Mrs X</h6><div class="kv">Gold weight<b>60 g · 22K</b></div><div class="kv">Fine gold<b>54.96 g</b></div><div class="kv">Value today<b>₹8.52 L</b> <span class="hint">Unifolio gold rate · 999 · 30 Sep 2026</span></div></div><div class="banner w" style="margin-top:12px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v5M12 18h.01"></path></svg><span><b>Is this part of your rough entry of about 175 g?</b><br>You told us about 175 g of gold for Mrs X after your statement import.</span></div><div class="chips"><span class="on">Yes, take it out of the rough entry (about 115 g left)</span><span>No, this is extra</span></div><div class="hint" style="margin-top:8px">Saving as Yes reduces the rough entry by 54.96 g of fine gold. When it reaches zero it disappears.</div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Back</span><span class="mb g">Save holding</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Default answer is Yes when the rough entry is for the same member. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>Quick-capture “500 g+” is stored as 600 g. A rough property is created as “keep my value fixed”.</span></div><div><i>3</i><span>Tested both ways: replaced when answered Yes, untouched when No (spec 12.A.2).</span></div></div></div>
```
