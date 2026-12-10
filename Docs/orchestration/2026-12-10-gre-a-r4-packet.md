# Antigravity packet A-R4: Loan panel and solve sheet, rent panel, rent check, ownership split, borrower share (R8, R9, V9, V10, W6, R11)

**DRAFT** (10 Dec 2026). **Status: READY once Claude confirms the W6 wording (gate 5) and the plan-versus-test split below.** **Split decision (read first):** the plan's card list gives `OwnershipSplitEditor` and state R11 to card A-R5, but the red test for the editor sits in `LoanRentPanels.test.tsx` (the test `outside co-owner entered as relation, no name field (R11, W6)` imports `OwnershipRelationRow` and `OwnershipSplitEditor` together). This card's file cannot go green without it, so **A-R4 builds `OwnershipSplitEditor` and owns state R11; A-R5 does not** (A-R5 keeps R10, W7, W10). Claude confirms or reverses before sending. Gates (checked 10 Dec 2026 on `batch/gre`): (1) the red tests are merged (H-RT5: `frontend/src/features/real-estate/LoanRentPanels.test.tsx`); (2) fixtures merged in `frontend/src/features/real-estate/fixtures/` (`re_loan.json`, `re_rent.json`, `re_rent_check.json` are byte-identical backend goldens; `re_property_valuation.json` is read for `property.current_value` and `net_value`); (3) the foundation is merged (`formatRupees`, `formatCompactRupees`, `formatPercent`, `formatDate`, `Modal`, `StatusChip`); (4) the manifest is built; (5) **wording**: W6 wording sits under `TODO(copy)` in the mockup notes (`New wording, needs owner approval before any packet`); the orchestrator handoff records the owner approving all W1 to W10 wording, but **Claude confirms before sending**. No other Antigravity card must be merged first. Before sending: Claude cuts `C:\Users\Dell\ag-gre-r4` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-r4`. Branch: `ag/gre-r4`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-R4 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-R4" and the packet standard "Task FM-3"; this card also takes `OwnershipSplitEditor` and R11 from "Card A-R5", see the split decision above). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them; the program file wins where they differ). The red tests are the contract. **What this card creates (seven components and one copy file):** `LoanPanel`, `LoanSolveSheet`, `RentExpensesPanel`, `RentCheckCard`, `OwnershipRelationRow`, `BorrowerShareChips`, `OwnershipSplitEditor`, `realEstateLoanRentCopy.ts`. **Presentational only:** props in, callbacks out; no fetch. The loan solve is `POST /loans/solve` and returns `{ amount, emi, rate, months }`, but the sheet takes it as the `onSolve` prop (wiring is Claude's: MISSING); there is no merged route for the rent check, the rent edit or the ownership save in the front end. **Out of this card:** the property detail page and its tab strip (`Valuation`, `Rent`, `Loan`, `Documents`), the dashboard, `AddPropertyFlow` (A-R2, which draws its own loan and income step), valuation components (A-R3), Ready Reckoner and reminders (A-R5), the Liabilities page (S7, not in the program), any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| R8 | 1 | `Docs/orchestration/gre-mockups/R8/01-more-than-one-loan-per-property-is-allowed-home-loan-plus-top-up-outstanding-is.html` | `Docs/orchestration/gre-mockups/R8/01-more-than-one-loan-per-property-is-allowed-home-loan-plus-top-up-outstanding-is.png` | `Docs/orchestration/gre-mockups/R8/01-more-than-one-loan-per-property-is-allowed-home-loan-plus-top-up-outstanding-is.tree.json` |
| R9 | 1 | `Docs/orchestration/gre-mockups/R9/01-two-yields-because-they-answer-different-questions-family-level-yield-is-always.html` | `Docs/orchestration/gre-mockups/R9/01-two-yields-because-they-answer-different-questions-family-level-yield-is-always.png` | `Docs/orchestration/gre-mockups/R9/01-two-yields-because-they-answer-different-questions-family-level-yield-is-always.tree.json` |
| V9 | 1 | `Docs/orchestration/gre-mockups/V9/01-any-three-of-amount-emi-rate-and-tenure-give-the-fourth-the-balance-is-estimated.html` | `Docs/orchestration/gre-mockups/V9/01-any-three-of-amount-emi-rate-and-tenure-give-the-fourth-the-balance-is-estimated.png` | `Docs/orchestration/gre-mockups/V9/01-any-three-of-amount-emi-rate-and-tenure-give-the-fourth-the-balance-is-estimated.tree.json` |
| V10 | 1 | `Docs/orchestration/gre-mockups/V10/01-rent-once-one-question-every-11-months-the-rent-ledger-and-yields-fill-themselve.html` | `Docs/orchestration/gre-mockups/V10/01-rent-once-one-question-every-11-months-the-rent-ledger-and-yields-fill-themselve.png` | `Docs/orchestration/gre-mockups/V10/01-rent-once-one-question-every-11-months-the-rent-ledger-and-yields-fill-themselve.tree.json` |
| W6 | 1 | `Docs/orchestration/gre-mockups/W6/01-an-outside-co-owner-is-entered-as-a-relation-never-a-full-name-when-one-person-a.html` | `Docs/orchestration/gre-mockups/W6/01-an-outside-co-owner-is-entered-as-a-relation-never-a-full-name-when-one-person-a.png` | `Docs/orchestration/gre-mockups/W6/01-an-outside-co-owner-is-entered-as-a-relation-never-a-full-name-when-one-person-a.tree.json` |
| R11 | 1 | `Docs/orchestration/gre-mockups/R11/01-family-totals-count-only-the-family-s-share-loans-split-by-the-same-percentage-i.html` | `Docs/orchestration/gre-mockups/R11/01-family-totals-count-only-the-family-s-share-loans-split-by-the-same-percentage-i.png` | `Docs/orchestration/gre-mockups/R11/01-family-totals-count-only-the-family-s-share-loans-split-by-the-same-percentage-i.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. R8 and R9 draw the Loan and Rent tabs of the property detail page (the detail page and its route come from the shipped A-R1 and `paths.ts`; how the tabs mount these panels is **not built here: MISSING**). V9 draws the loan sheet (narrow focus layout). V10 draws the rent-renewal card (narrow), shown on the dashboard when a renewal is due. W6 draws the ownership and borrower editor (full frame, focus layout); R11 draws the same ownership table with the family-net line (narrow).. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY the components below. Everything else in the frames (shell, page titles, the property name header, tab strip, the dimmed pages behind sheets) is not built.

**(1) `LoanPanel`, from R8:** a button `+ Add another loan` (top right). For each loan with `source` equal to `estimate`: the amber banner `Balance last updated 8 months ago. Estimated now: **₹45.0 L**.` with the action `Use estimated ₹45.0 L?` (the value is `formatCompactRupees(loan.outstanding)`; the first sentence has no field and is **not built**: MISSING; the banner shows `Estimated now:` + the bold value + `.` and the action). Then two panels: `Home loan · bank` with the outlined badge `loan.source_label` (`Estimated from EMI schedule`) and key-value rows `Original` (`formatRupees(amount)`), `Rate · tenure` (`8.5% · 20 years`: `formatPercent(rate)` and the integer `months / 12` followed by `years`; months not divisible by 12 are not drawn: MISSING), `EMI` (`formatRupees(emi)` followed by ` (calculated check)`), `Outstanding` (`re-loan-outstanding`: `formatRupees(outstanding)`); and `Against the property` with `Loan to value` (`re-loan-ltv`: `formatPercent(ltv)`), `Net property value` (`re-loan-net-value`: `formatCompactRupees(netValue)`) and the insight sentence `The principal part of the EMI is not a cost; it already raises net value.` **Not built (no field):** `EMIs paid 63 (Jul 2021 → Sep 2026)`, `Ends Jun 2041 · 14 yrs 9 m left`, the first insight sentence `Rent after loan interest this year: about ₹1.64 L.`. `propertyValue` is accepted as a prop and not rendered (no drawn place).

**(2) `LoanSolveSheet`, from V9:** a `Modal` (`variant="sheet"`, `isOpen={open}`, `onClose={onCancel}`). Four fields: `Loan amount`, `EMI`, `Rate`, `Tenure` (a `₹` adornment on the first two, `% a year` hint on rate is **not** drawn separately: the drawing shows `8.50% a year`; build only the label and the raw input, section 6). The field the server solved carries the green badge `auto` and, under the sheet's fields, the line `Solved from the other three`. A summary line: `outstanding about ₹45,00,648 · estimated from EMI schedule · LTV 33.3%` built from `loan.outstanding`, `loan.source_label`, `loan.ltv` (the drawn lead `After 63 EMIs:` and `· ends Jun 2041` have no field: not built). The green button `Save loan`. Not built: the title `Home loan · Flat · Baner` (needs the property name; no prop: MISSING), `Lender`, `Start *` (the saved payload has only the four loan numbers), the action `I know the balance` (no prop).

**(3) `RentExpensesPanel`, from R9:** when `occupancy` is `rented`: the button `Edit rent`; tiles `Monthly rent` (`re-rent-monthly`: `formatRupees` of the current rent, which is the item with `kind` `rent` and `to_date` null; sub `rented since {date}` with `formatDate(from_date)`), `Annual rent` (`re-rent-annual`: `formatCompactRupees(annual_rent)`, sub `monthly × 12`), `Gross yield` (`re-rent-gross-yield`: `formatPercent(gross_yield)`, sub `on current value`), `Yield on cost` (`re-rent-yield-on-cost`: `formatPercent(yield_on_cost)`; the drawn sub `on ₹83 L invested` has no field: not built). Panel `Yearly expenses`: one row per item whose `kind` is not `rent` (label `Maintenance`, `Property tax`; amount `formatRupees`). The drawn `(₹5,000 × 12)` and the `Annual expenses ₹80,000` total row are not built (client arithmetic, no field). Panel `What you keep`: `Net rental income` (`re-rent-net-income`: `formatRupees(annual_net_rent)`), `Net yield` (`re-rent-net-yield`: `formatPercent(net_yield)`), the hint `Not subtracting EMI: its principal part reduces the loan and already raises net value.`. Panel `Rent history` (`re-rent-history`): one row per `kind: "rent"` item, `formatDate(from_date) – formatDate(to_date)` (or `today` when `to_date` is null) and `formatRupees(amount) / month`. When `occupancy` is `vacant`: nothing of the above; only the button `Not rented · add rent` (calls `onEditRent`).

**(4) `RentCheckCard`, from V10:** a card titled `{propertyName}: rent renewal`; the question `Is the rent still ₹45,000 a month?` (the open rent item's amount); three buttons `Yes`, `It changed`, `Vacant now`; and the muted line `Gross yield today 4.00% · net 3.41%` (from `data.gross_yield` and `data.net_yield`). **Not built:** `Your agreement from Jul 2025 renews this month.` (no month-year formatter; the caller decides when to show the card) and `If it changed we suggest ₹47,250 (your usual 5% increase).` (client arithmetic; needs a `suggested_rent` field: MISSING).

**(5) `OwnershipRelationRow`, from W6 and R11:** one row for an owner who is not a family member: the text `Someone outside the family` with the outlined badge `outside`, a select named `Relation` with seven options `Spouse`, `Parent`, `Child`, `Sibling`, `Relative`, `Business partner`, `Other` (no placeholder option), and the share. **There is no name field anywhere.**

**(6) `BorrowerShareChips`, from W6:** the heading `Home loan · who is the borrower?` and three chips: `Same as ownership` (pressed when `value` is null), `Only {name}` for each owner that has a `member_id` (`Only Mr X`), `Choose shares`. `Choose shares` reveals a container (`re-borrower-shares`) with one percent input per family owner; **this expanded state is not drawn: MISSING**. The drawn lines `Loan outstanding`, `Counted against Mr X`, `Counted against Mrs X and the sibling` and the banner `With “Same as ownership” the family would carry ₹33.75 L of this loan...` need figures no prop carries: not built.

**(7) `OwnershipSplitEditor`, from W6 and R11:** a panel `Owners and share` with the badge `Total 100%` (`re-ownership-total`; green at 100, amber otherwise) and a table `Owner`, `Relation`, `Share`: a family-member row shows the member name, `family member` (muted) and the share; an outside owner uses `OwnershipRelationRow`. Under the table the hint `We never ask for the co-owner’s name. Their share is not counted in your family totals.` (typographic apostrophe). The info banner `Family net real estate for this property:` + bold `formatCompactRupees(familyNetValue)` (`re-ownership-family-net`); the drawn tail `(75% of ₹90.0 L), not ₹90.0 L.` needs the property's net value and a percent: not built (MISSING). Footer: the green `Save`, **disabled unless the shares total 100**, with an accessible description that says what is missing. R11's `Value share` and `Net share` columns and `not counted` cells are not built (no per-owner figures in the props).

### R8 state 1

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
Loan
+ Add another loan
Balance last updated 8 months ago. Estimated now:
₹45.0 L
.
Use estimated ₹45.0 L?
Home loan · bank
Estimated from EMI schedule
Original
₹51,50,000
Rate · tenure
8.5% · 20 years
EMI
₹44,693 (calculated check)
EMIs paid
63 (Jul 2021 → Sep 2026)
Outstanding
₹45,00,648
Ends
Jun 2041 · 14 yrs 9 m left
Against the property
Loan to value
33.3%
Net property value
₹90.0 L
Rent after loan interest this year: about ₹1.64 L. The principal part of the EMI is not a cost; it already raises net value.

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
span.mb |
div.banner.w |
span |
b |
span.x |
div.two |
div.panel |
h6 |
span.badge.o |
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
div.kv |
b |
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.insight |

Notes:
1. Estimate formula and numbers are the PDF's. Staleness nudge at 6 months.
2. Stored as asset_liabilities; the future Liabilities page greys this row as "already netted in Real Estate".
```

### R9 state 1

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
Rent and expenses
Edit rent
Monthly rent
₹45,000
rented since Jul 2021
Annual rent
₹5.40 L
monthly × 12
Gross yield
4.00%
on current value
Yield on cost
6.51%
on ₹83 L invested
Yearly expenses
Maintenance (₹5,000 × 12)
₹60,000
Property tax
₹20,000
Annual expenses
₹80,000
What you keep
Net rental income
₹4,60,000
Net yield
3.41%
Not subtracting EMI: its principal part reduces the loan and already raises net value.
Rent history
Jul 2021 – today
₹45,000 / month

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
span.mb |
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
div.tile |
div.l |
div.v |
div.s |
div.two |
div.panel |
h6 |
table.mt |
tbody |
tr |
td |
td | text-align:right
tr |
td |
td | text-align:right
tr.tot |
td |
td | text-align:right
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.hint | margin-top:6px
div.panel |
h6 |
table.mt |
tbody |
tr |
td |
td | text-align:right

Notes:
1. Vacant or self-occupied properties hide this panel and show "Not rented · add rent".
2. Rent changes close the old row and open a new one (property_recurring_items).
```

### V9 state 1

```text
Strings:
Home loan · Flat · Baner
Lender
HDFC Bank
Start *
July 2021
▾
Loan amount
₹51,50,000
EMI
₹44,693
Rate
8.50% a year
Tenure
20 years
auto
Solved from the other three
After 63 EMIs: outstanding about
₹45,00,648
· estimated from EMI schedule · ends Jun 2041 · LTV 33.3%
I know the balance
Save loan

Elements:
div.mock.narrow |
div.chrome |
span |
div.scrim |
div.sheet |
h5 | font:700 18px var(--font-head); color:var(--text); margin:0 0 10px
div.fgrid |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
span |
div.field |
label |
div.in |
span |
div.field |
label |
div.in |
span |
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
div.insight |
b |
div | display:flex; justify-content:space-between; margin-top:12px
span.mb |
span.mb.g |

Notes:
1. Calls POST /loans/solve as the user types. Figures are the RE PDF §07 worked example.
2. A typed balance with an "as on" date always wins; after 6 months the estimate is offered beside it.
```

### V10 state 1

```text
Strings:
Flat · Baner: rent renewal
Your agreement from Jul 2025 renews this month.
Is the rent still ₹45,000 a month?
Yes
It changed
Vacant now
If it changed we suggest ₹47,250 (your usual 5% increase). Gross yield today 4.00% · net 3.41%.

Elements:
div.mock.narrow |
div.chrome |
span |
div.scrim |
div.sheet |
h5 | font:700 18px var(--font-head); color:var(--text); margin:0 0 6px
div.hint | margin-bottom:10px
div | font:700 22px var(--font-head); color:var(--text)
div | display:flex; gap:8px; margin-top:14px; flex-wrap:wrap
span.mb.g |
span.mb |
span.mb |
div.insight | margin-top:12px

Notes:
1. Each answer closes and opens a property_recurring_items row; the history stays (RE PDF p.17).
2. Escalation % and renewal months are per property, defaulted to 5% and 11.
```

### W6 state 1

```text
Strings:
Owners and share
Total 100%
Owner
Relation
Share
Mr X
family member
50%
Mrs X
family member
25%
Someone outside the family
outside
Sibling ▾
25%
We never ask for the co-owner’s name. Their share is not counted in your family totals.
Home loan · who is the borrower?
Same as ownership
Only Mr X
Choose shares
Loan outstanding
₹45.0 L
Counted against Mr X
₹45.0 L
Counted against Mrs X and the sibling
₹0
With “Same as ownership” the family would carry ₹33.75 L of this loan. Choose the borrower if only one person pays it.
Back
Save

Elements:
div.mock |
div.chrome |
span |
div.inner | padding: 22px; max-width: 780px; margin: 0px auto; zoom: 0.945283
div.panel |
h6 |
span.badge.ok |
table.mt |
thead |
tr |
th |
th |
th | text-align:right
tbody |
tr |
td |
td.m |
td | text-align:right
tr |
td |
td.m |
td | text-align:right
tr |
td |
span.badge.o |
td |
td | text-align:right
div.hint | margin-top:6px
div.panel | margin-top:12px
h6 |
div.chips |
span |
span.on |
span |
div.kv | margin-top:10px
b |
div.kv |
b |
div.kv |
b |
div.banner.i | margin-top:10px
span |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Borrower share is optional and defaults to ownership share (RR-38). New wording, needs owner approval before any packet.
2. Relation list: Spouse, Parent, Child, Sibling, Relative, Business partner, Other. Share columns allow thirds (one row can take the remainder).
```

### R11 state 1

```text
Strings:
Owners and share
Total 100%
Owner
Share
Value share
Net share
Mr X
50%
₹67.5 L
₹45.0 L
Mrs X
25%
₹33.75 L
₹22.5 L
Brother (not in family)
outside
25%
not counted
not counted
Family net real estate for this property:
₹67.5 L
(75% of ₹90.0 L), not ₹90.0 L.

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:760px; margin:0 auto
div.panel |
h6 |
span.badge.ok |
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
tr |
td |
td | text-align:right
td | text-align:right
td | text-align:right
tr |
td |
span.badge.o |
td | text-align:right
td.m | text-align:right
td.m | text-align:right
div.banner.i | margin-top:10px
span |
b |

Notes:
1. Shares must total 100. The Save button explains what is missing instead of failing silently.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these six mockups may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn are illustrative: they come from props or the payload.

**Already keyed and reused (read-only):** `assetsSharedCopy.holding(s)`; the shipped `realEstateCopy.title`. All other strings below are new.

**NEW copy keys, in ONE new file `frontend/src/features/real-estate/realEstateLoanRentCopy.ts`, exporting `export const realEstateLoanRentCopy = { ... } as const;`, exactly these keys and text (mockup in brackets; nothing else goes in the file):**
- `loan.add`: `+ Add another loan` [R8]; `loan.estimatedNow`: `Estimated now:` [R8]; `loan.useEstimated`: `Use estimated {amount}?` [R8]; `loan.title`: `Home loan · bank` [R8]; `loan.original`: `Original`; `loan.rateTenure`: `Rate · tenure`; `loan.years`: `years`; `loan.emi`: `EMI`; `loan.emiCheck`: `(calculated check)`; `loan.outstanding`: `Outstanding` [R8]; `loan.against`: `Against the property`; `loan.ltv`: `Loan to value`; `loan.netValue`: `Net property value`; `loan.principal`: `The principal part of the EMI is not a cost; it already raises net value.` [R8]
- `solve.amount`: `Loan amount`; `solve.emi`: `EMI`; `solve.rate`: `Rate`; `solve.tenure`: `Tenure`; `solve.auto`: `auto`; `solve.solved`: `Solved from the other three`; `solve.outstandingAbout`: `outstanding about`; `solve.ltv`: `LTV`; `solve.save`: `Save loan` [V9]
- `rent.edit`: `Edit rent`; `rent.monthly`: `Monthly rent`; `rent.rentedSince`: `rented since {date}`; `rent.annual`: `Annual rent`; `rent.annualSub`: `monthly × 12`; `rent.gross`: `Gross yield`; `rent.onValue`: `on current value`; `rent.onCost`: `Yield on cost`; `rent.expenses`: `Yearly expenses`; `rent.maintenance`: `Maintenance`; `rent.propertyTax`: `Property tax`; `rent.keep`: `What you keep`; `rent.netIncome`: `Net rental income`; `rent.netYield`: `Net yield`; `rent.emiNote`: `Not subtracting EMI: its principal part reduces the loan and already raises net value.`; `rent.history`: `Rent history`; `rent.today`: `today`; `rent.perMonth`: `/ month`; `rent.notRented`: `Not rented · add rent` [R9]
- `check.titleSuffix`: `: rent renewal`; `check.question`: `Is the rent still {amount} a month?`; `check.yes`: `Yes`; `check.changed`: `It changed`; `check.vacant`: `Vacant now`; `check.yields`: `Gross yield today {gross} · net {net}` [V10]
- `owners.title`: `Owners and share`; `owners.total`: `Total {n}%`; `owners.columns`: `["Owner", "Relation", "Share"]`; `owners.familyMember`: `family member`; `owners.outsider`: `Someone outside the family`; `owners.outside`: `outside`; `owners.relation`: `Relation`; `owners.relations`: `["Spouse", "Parent", "Child", "Sibling", "Relative", "Business partner", "Other"]`; `owners.hint`: `We never ask for the co-owner’s name. Their share is not counted in your family totals.`; `owners.familyNet`: `Family net real estate for this property:`; `owners.save`: `Save` [W6, R11]
- `owners.mustTotal`: **`TODO(copy)` placeholder** `Shares must total 100%` (the test needs an accessible description matching `/100%/`; the only source is R11's note 1, `Shares must total 100`, which is an annotation, not drawn UI: Claude gets the wording approved before merge) [R11 note]
- `borrower.title`: `Home loan · who is the borrower?`; `borrower.same`: `Same as ownership`; `borrower.only`: `Only {name}`; `borrower.choose`: `Choose shares` [W6]

**Drawn but NOT built (do not add keys):** `Balance last updated 8 months ago.`, `EMIs paid`, `Ends`, `Rent after loan interest this year...`; V9's `Lender`, `Start *`, `Home loan · Flat · Baner`, `I know the balance`, `a year`, `years` suffixes, `After 63 EMIs:`; R9's `Annual expenses`, `on ₹83 L invested`, `Maintenance (₹5,000 × 12)`; V10's `Your agreement from Jul 2025 renews this month.`, the `If it changed we suggest...` line; W6's `Loan outstanding`, `Counted against ...`, the `With “Same as ownership”...` banner, `Back`; R11's `Value share`, `Net share`, `not counted`, `Brother (not in family)`, the `(75% of ₹90.0 L), not ₹90.0 L.` tail; the mockup annotations (team notes, never UI).

## 5. DOM, test ids, buttons, roles

**Files, export names and props (fixed by the red tests; invent no other prop; all under `frontend/src/features/real-estate/`):**

| File | Export | Props (from the test's render) |
|---|---|---|
| `LoanPanel.tsx` | `LoanPanel` | `loans: Loan[]` (shape of `re_loan.json`: `amount, emi, rate, months, first_emi_date, borrower_share_pct, outstanding, as_on, source, source_label, ltv`), `propertyValue: string`, `netValue: string`, `onAddLoan()`, `onUseEstimate(loan)` |
| `LoanSolveSheet.tsx` | `LoanSolveSheet` | `open: boolean`, `initialValue: { amount: string; emi: string; rate: string; months: number or null }` (one of the four blank: `""`, or `null` for months), `loan` (a `Loan`), `onSolve(known: Partial<{ amount: string; emi: string; rate: string; months: number }>) => Promise<{ amount: string; emi: string; rate: string; months: number }>`, `onSave(solution)`, `onCancel()` |
| `RentExpensesPanel.tsx` | `RentExpensesPanel` | `data` (shape of `re_rent.json`: `as_of`, `items[]`, `annual_rent`, `annual_net_rent`, `gross_yield`, `yield_on_cost`, `net_yield`), `occupancy: "rented" or "vacant"`, `onEditRent()` |
| `RentCheckCard.tsx` | `RentCheckCard` | `propertyName: string`, `data` (as above), `onKeep()`, `onChanged()`, `onVacant()` |
| `OwnershipRelationRow.tsx` | `OwnershipRelationRow` | `value: Owner`, `onChange(next: Owner)` where `Owner` is `{ member_id: string or null; name: string or null; share_pct: string; relation: string or null }` |
| `BorrowerShareChips.tsx` | `BorrowerShareChips` | `owners: Owner[]`, `value: { member_id: string; share_pct: string }[] or null`, `onChange(next: array or null)` |
| `OwnershipSplitEditor.tsx` | `OwnershipSplitEditor` | `owners: Owner[]`, `familyNetValue: string`, `onChange(next: Owner[])`, `onSave(owners: Owner[])` |
| `realEstateLoanRentCopy.ts` | `realEstateLoanRentCopy` | none |

Declare the types yourself (list any `.props.ts` you add). Decimals stay strings; share percentages are strings too.

**Test ids:** `re-loan-outstanding`, `re-loan-net-value`, `re-loan-ltv`, `re-borrower-shares`, `re-ownership-family-net`, `re-ownership-total`, `re-rent-monthly`, `re-rent-annual`, `re-rent-net-income`, `re-rent-gross-yield`, `re-rent-yield-on-cost`, `re-rent-net-yield`, `re-rent-history`. Add no other `data-testid`.

**Gotchas the tests force (read each against the test file):**
1. `LoanPanel`: `getByText(loan.source_label)` must match exactly one element (the badge). `getByRole("button", { name: /Add another loan/ })` and `{ name: /^Use estimated/ }` must each match one button. `onUseEstimate` receives the `loan` object itself. Money through `formatRupees` for the outstanding (`₹45,00,648`) and `formatCompactRupees` for the net value; `formatPercent(ltv)` for the LTV.
2. `LoanSolveSheet`: for each of the four blank-field cases, `onSolve` is called (after mount, awaited through `waitFor`) with **exactly the three non-blank fields** (`months` as a number, the rest as strings; the blank key is absent). The solved value then appears in the blank field: `getByLabelText("Loan amount", { exact: true })` has value `"5150000"`, `"EMI"` has `"44692.9"`, `"Rate"` has `"8.5"` (all `type="text"` with `inputMode="decimal"`, string values), and **`"Tenure"` has the number `240`, so Tenure is `type="number"`** (the other three must NOT be number inputs). The drawing shows `₹51,50,000`, `₹44,693`, `8.50% a year`, `20 years`; the tests need the raw values and months: the tests win (section 6). `getByText("Solved from the other three")` is unique (one solved field per case). `Save loan` calls `onSave` with exactly `{ amount, emi, rate, months }`, `months` a number. `getByRole("dialog")` must be unique. When the user later edits a field, re-solve for the field last marked `auto` (undrawn: MISSING, report) and never loop on your own result.
3. `RentExpensesPanel`: the current rent is the `kind: "rent"` item whose `to_date` is null (in `re_rent_check.json` that is the second item, `₹50,000`); `re-rent-history` contains the closed row `₹45,000`. `getByText("Not subtracting EMI: ...")` is unique. Vacant: `queryByTestId("re-rent-net-yield")` is null and the button `Not rented · add rent` exists. `Edit rent` calls `onEditRent` once.
4. `RentCheckCard`: `getByText("Is the rent still ₹45,000 a month?")` matches one element whose own text is the whole sentence (write the amount inside the same text, not in a `b` or `span`). The three buttons are exact names and each calls its callback once with no argument.
5. `OwnershipRelationRow`: `getByRole("combobox", { name: "Relation" })` with options in exactly the listed order and **no empty option**; `fireEvent.change` to `Parent` calls `onChange({ ...value, relation: "Parent" })`. `queryByLabelText(/name/i)` must be null: no label, `aria-label` or placeholder of any control on screen may contain the word `name`. Render the row as a `div` with `role="row"` (it is mounted alone in the test, outside any table); the editor lays its rows out as a `div role="table"` grid so the drawing is reproduced without invalid nesting (decision, section 6).
6. `BorrowerShareChips`: `Same as ownership` is `aria-pressed="true"` when `value` is null; clicking `Only Mr X` calls `onChange([{ member_id: owners[0].member_id, share_pct: "100" }])`; with that value the chip is pressed; `Choose shares` shows `re-borrower-shares` (local state); a click on `Same as ownership` calls `onChange(null)`. The `Only {name}` chips come only from owners with a `member_id`.
7. `OwnershipSplitEditor`: `getByText("Total 100%")` matches one element exactly; with shares totalling 95, `re-ownership-total` contains `95%`, `Save` is `disabled` and `toHaveAccessibleDescription(/100%/)` (use `aria-describedby` to an element holding `owners.mustTotal`). Share totals are decimal strings: add them without floats (scale to integers); never `Number`/`parseFloat`. `Save` calls `onSave(owners)` with the prop array itself. The hint is matched with the typographic apostrophe, once.
8. A share input is labelled `Share of {member name}` or `Share of outside co-owner`: never with the word `name` before or after (the member's own name such as `Mr X` is fine).

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| loan panel, estimated balance | `re_loan.json` (`source` estimate) | banner, two panels | R8 |
| loan panel, typed balance | `source` not `estimate` | no banner (not drawn: MISSING how the badge reads) | none |
| loan panel, two loans | `loans` of length 2 | one panel pair per loan; outstanding is the sum (R8 caption): **MISSING: no total prop, no drawing** | R8 caption |
| loan panel, no loans, loading, error | **MISSING: not drawn** | the page decides | none |
| solve sheet, one field blank | each case of the test | solved field filled, `auto`, `Solved from the other three` | V9 |
| solve sheet, solving, error, all four typed | **MISSING: not drawn** | none | none |
| rent panel, rented | `re_rent.json`, `rented` | tiles, expenses, keep, history | R9 |
| rent panel, rent changed | `re_rent_check.json` | current rent is the open item; history lists the closed one | R9, V10 |
| rent panel, vacant | `occupancy` vacant | only `Not rented · add rent` | R9 note 1 |
| rent panel, self-occupied | **MISSING: the `occupancy` type has no such value in the test** (note 1 says self-occupied hides it too) | none | R9 note 1 |
| rent check, due | `re_rent.json` | question and three buttons | V10 |
| ownership, total 100 | owners of the test | green `Total 100%`, `Save` enabled | W6, R11 |
| ownership, total not 100 | share 20 | amber `Total 95%`, `Save` disabled and described | R11 note 1 |
| borrower, same as ownership, only one, choose shares | the three chips | as W6; the expanded state is undrawn | W6 |

**Open points for Claude (conflicts and MISSING). Antigravity reports, never decides:**
1. **Plan versus test split**: `OwnershipSplitEditor` and R11 are moved from A-R5 to this card (see the draft note).
2. **Raw input values**: V9 draws formatted money, percent and `20 years` in the sheet fields; the test needs `"5150000"`, `"44692.9"`, `"8.5"` and the number `240` (months). The test wins; the unit of Tenure is months, the drawing says years, and `months` has no drawn suffix: MISSING (a suffix would be a new string).
3. **Fields the payload cannot supply** (EMIs paid, end date, balance age, rent after interest, the rent suggestion, the yield-on-cost basis, the expenses total, the per-owner value and net shares, the loan figures per borrower choice, the property name for the sheet title, `Lender`, `Start`): not built; Claude asks the backend for them or approves dropping them.
4. **Row element for `OwnershipRelationRow`**: it is mounted alone in the test, so a `tr` would be invalid DOM; the packet uses `div role="row"` and a `div role="table"` grid in the editor. If the repo's test setup fails on React DOM-nesting warnings Claude decides otherwise.
5. **`Choose shares` expanded state, per-row cost of a second loan, borrower chips for a loan with `borrower_share_pct`**: undrawn.
6. **`Other` and the relation list**: the options and their order are fixed by the test and W6's note 2.
7. **Formatters**: `formatPercent` shows `4.0%` where the drawing shows `4.00%` (digits default 1); the foundation wins; report.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below the generated sections). R8 and R9 are full frames in `div.inner` with `zoom: 0.945283` (read sizes as proportions): R8 is a banner (`banner w`, the action at the right as `.x`) above `div.two` with two panels of `kv` rows; R9 is a tile row (four tiles), then `div.two` (a `table.mt` panel and a `kv` panel), then the history panel. V9, V10, W6 and R11 are narrow frames (`div.inner`, `max-width 760px` to 780px, `padding 22px`). W6: the ownership panel (`table.mt` with a muted `Relation` column, the outside row marked by the outlined `outside` badge, the relation select drawn as `Sibling ▾`), then a second panel with `chips` and three `kv` rows and a banner, footer `Back` and green `Save` with `space-between` and `margin-top 16px`. R11: one panel, four columns, the banner `banner i` with `margin-top 10px`. Radius 18 px, 10 px, 11 px and 14 px have no token (tokens are 8, 12 and 20 px): named fidelity differences, do not add a token. Paddings of 5, 9, 11 and 22 px are named differences; use `--space-*` where equal (4, 8, 12, 16, 24). The primary green button is the repo's existing green primary button (`components/Button.tsx` or `components/ui/button.tsx`, whichever the shipped A-R1 and A-X1 cards use; MISSING: Claude names it before sending); never write its gradient as hex. Plan colours map as in `token-map.md` (`--accent` is `--pos`, `--accent-ink` is `--pos-text`, `--info` has no exact live tint: use `--info-bg` and report).

### R8 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 736 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 415 | 752 | 227 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 415 | 448 | 227 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 759 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 705 | 415 | 289 | 227 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 41 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner w | 242 | 359 | 752 | 41 | 13px 400 | rgb(180, 83, 9) | rgb(254, 243, 226) | 14px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| insight | 725 | 526 | 249 | 72 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| kv | 262 | 461 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 488 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 515 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 542 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 570 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 262 | 597 | 408 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| kv | 725 | 460 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 725 | 487 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

### R9 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 778 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 147 | 1408 | 638 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1002 | 595 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 189 | 1002 | 595 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 189 | 802 | 595 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| two | 242 | 447 | 752 | 191 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 189 | 200 | 595 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 447 | 448 | 191 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 242 | 652 | 752 | 105 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tiles | 242 | 335 | 752 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 801 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| panel | 705 | 447 | 289 | 191 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 262 | 492 | 408 | 127 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 206 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 275 | 752 | 41 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 262 | 698 | 713 | 42 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tot | 262 | 577 | 408 | 42 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| tile  | 816 | 335 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 242 | 335 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 433 | 335 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| tile  | 625 | 335 | 178 | 92 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 725 | 552 | 249 | 33 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 215 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| kv | 725 | 492 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 725 | 519 | 249 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |

### V9 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 678 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| scrim | -9 | 213 | 1458 | 500 | 13.5px 400 | rgb(75, 75, 75) | rgba(8, 16, 12, 0.34) | 0px |
| mock narrow | 16 | 171 | 1408 | 514 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| sheet | 490 | 243 | 460 | 440 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 22px |
| fgrid | 513 | 300 | 414 | 246 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 701 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| insight | 513 | 558 | 414 | 58 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| field | 513 | 460 | 197 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 460 | 197 | 86 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 513 | 300 | 197 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 300 | 197 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 513 | 380 | 197 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| field | 730 | 380 | 197 | 62 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| in    | 513 | 320 | 197 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 320 | 197 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 513 | 400 | 197 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 730 | 400 | 197 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in    | 513 | 480 | 197 | 42 | 13.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 12px |
| in auto   | 730 | 480 | 197 | 42 | 13.5px 400 | rgb(21, 128, 61) | rgb(234, 251, 240) | 12px |
| mb | 513 | 627 | 143 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| h | 730 | 528 | 197 | 17 | 11.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb g | 837 | 627 | 90 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| id | 16 | 74 | 40 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |
| badge ok | 871 | 492 | 42 | 18 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |

### V10 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 464 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 324 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| scrim | -9 | 189 | 1458 | 309 | 13.5px 400 | rgb(75, 75, 75) | rgba(8, 16, 12, 0.34) | 0px |
| sheet | 490 | 219 | 460 | 249 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 22px |
| mock-annot | 16 | 487 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| insight | 513 | 387 | 414 | 58 | 12.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 12px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 513 | 272 | 414 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mb | 677 | 343 | 101 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| mb | 575 | 343 | 95 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| mb g | 513 | 343 | 54 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| id | 16 | 74 | 45 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

### W6 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 826 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 642 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 351 | 213 | 737 | 599 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 372 | 479 | 696 | 265 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 372 | 233 | 696 | 235 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mock-annot | 16 | 829 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 392 | 279 | 656 | 149 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| banner i | 392 | 652 | 656 | 60 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| chips | 392 | 525 | 656 | 27 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| kv | 392 | 561 | 656 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 392 | 588 | 656 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 392 | 616 | 656 | 27 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 392 | 434 | 656 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 782 | 299 | 173 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 782 | 342 | 173 | 43 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| on | 526 | 525 | 79 | 27 | 12.5px 600 | rgb(252, 252, 252) | rgb(17, 17, 17) | 999px |
| mb | 372 | 760 | 59 | 31 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| mb g | 1010 | 760 | 58 | 31 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| badge ok | 980 | 251 | 68 | 17 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |
| id | 16 | 74 | 44 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |
| badge o | 562 | 400 | 54 | 17 | 10.5px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 999px |

### R11 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 521 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 381 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 340 | 189 | 760 | 338 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 362 | 211 | 716 | 294 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mt | 383 | 260 | 674 | 156 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 544 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| banner i | 383 | 427 | 674 | 44 | 13px 400 | rgb(37, 99, 235) | rgb(232, 240, 254) | 14px |
| mocknote | 16 | 108 | 625 | 23 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 777 | 371 | 145 | 46 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| m | 922 | 371 | 135 | 46 | 13.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| badge ok | 985 | 230 | 72 | 18 | 10.5px 700 | rgb(21, 128, 61) | rgb(234, 251, 240) | 999px |
| id | 16 | 74 | 43 | 24 | 12px 500 | rgb(99, 102, 241) | rgb(238, 240, 255) | 99px |
| badge o | 527 | 387 | 57 | 18 | 10.5px 700 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 999px |

## 9. Accessibility and keyboard

`LoanPanel`: the banner action is a native button; key-value rows are a definition list or a table, not free divs. `LoanSolveSheet`: the `Modal` traps focus and closes on `Escape`; each field has a real label; the solved field is announced (`aria-describedby` to the `Solved from the other three` line, a status that appears after the async solve is `role="status"`). `RentExpensesPanel`: real tables for expenses and history. `RentCheckCard`: the three answers are native buttons in drawn order, the question is the card's accessible description. `OwnershipRelationRow` and the editor: the relation select has the accessible name `Relation`; the share inputs have names built from the owner; the total badge is `role="status"`; `Save` has `aria-describedby` when disabled. `BorrowerShareChips`: chips are buttons with `aria-pressed`, in a `role="group"` named by the heading. Visible focus ring `--ui-focus` everywhere; respect `prefers-reduced-motion`.

## 10. Red tests and fixtures

**Red tests: handoff H-RT5** (`Docs/orchestration/2026-12-10-gre-h-rt5-handoff.md`; merged on `batch/gre`; read the file before you build: it is the contract).

| Test file | Test name (exact) | Components under test | Status when you start |
|---|---|---|---|
| `frontend/src/features/real-estate/LoanRentPanels.test.tsx` | `loan panel solves any three of four (V9, R8)` | `LoanPanel`, `LoanSolveSheet` | red: modules missing |
| same | `borrower share chips (W6)` | `BorrowerShareChips` | red |
| same | `outside co-owner entered as relation, no name field (R11, W6)` | `OwnershipRelationRow`, `OwnershipSplitEditor` | red |
| same | `rent panel and rent check (R9, V10)` | `RentExpensesPanel`, `RentCheckCard` | red |

The file imports **all seven components at the top**, so it fails to load until every one of the seven exists: create all seven (even as the smallest working version) before the first run. **Fixtures (merged, read-only, in `frontend/src/features/real-estate/fixtures/`):** `re_loan.json`, `re_rent.json`, `re_rent_check.json` (byte-identical backend goldens), `re_property_valuation.json` (`property.current_value "13500000"`, `net_value "9000000"`). The `owners` array of the ownership tests is inline in the test file. Show each of the four tests failing for the stated reason (the component file is missing), build only the allowed files until they pass, run the commands in section 12. **You make the red tests green and add no test the packet does not name.** If a test and the mockup disagree, build to the test and list the difference in your report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these), all under `frontend/src/features/real-estate/`:** `LoanPanel.tsx`, `LoanSolveSheet.tsx`, `RentExpensesPanel.tsx`, `RentCheckCard.tsx`, `OwnershipRelationRow.tsx`, `BorrowerShareChips.tsx`, `OwnershipSplitEditor.tsx`, `realEstateLoanRentCopy.ts` (exactly the NEW keys of section 4). A `<Component>.props.ts` only if you need a shared type file (for example the `Owner` and `Loan` types; list it in the report). Styling uses the repo's Tailwind class pattern with token variables; **no new stylesheet and no CSS module.** **Allowed to edit: none.**

**Forbidden (read and import only):** `backend/**`; `frontend/src/shell/**`; `frontend/src/lib/**` (`format.ts`, `dataDates.ts`, `featureFlags.ts`); `frontend/src/components/**` (`Modal`, `Button`, `LineAreaChart`); `frontend/src/features/assets-shared/**` (`SourceBadge`, `StatusChip`, the copy files); `goldCopy.ts`, `realEstateCopy.ts` (imported, never edited); every red-test file and fixture; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited. Also forbidden: every other component of `features/real-estate` (cards A-R1, A-R2, A-R3, A-R5) and `features/real-estate/{api.ts,types.ts,hooks.ts}` if present.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-r4 test src/features/real-estate/LoanRentPanels.test.tsx src/features/real-estate/realEstateCopy.test.ts`, then `... ag-gre-r4 types`, `... ag-gre-r4 lint src/features/real-estate`, and `... ag-gre-r4 build` at the end. Do not pass the directory `src/features/real-estate` to the test command. No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-R4
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-R4. Folder to open: C:\Users\Dell\ag-gre-r4. Branch: ag/gre-r4. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-r4-packet.md), then the red tests listed in section 10 and their fixtures. Show the tests failing for the stated reason, build only the files allowed in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the seven components of section 3 (LoanPanel, LoanSolveSheet, RentExpensesPanel, RentCheckCard, OwnershipRelationRow, BorrowerShareChips, OwnershipSplitEditor) plus realEstateLoanRentCopy.ts; the test file imports all seven, so create all of them. Build no row, tile or line that the payload cannot supply (section 3 lists them); report each. OwnershipSplitEditor is yours, not A-R5's. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then the test wins and you report the difference; never edit a test. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through the new copy file and the existing keys; any other string goes under strings flagged NEW and stays out of the code. Components are presentational: props in, callbacks out, no fetch, no hooks that fetch (Claude wires them). Money is a decimal string end to end: never toFixed, Number or float arithmetic (the only exception is a chart's plotting values). No literal colours, sizes, radii or spacing: tokens only. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/** or the shell.
```

## Appendix A. Reference markup (verbatim, light)

### R8 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R8</span><h3>Loan panel with EMI estimate</h3></div><p class="mocknote">More than one loan per property is allowed (home loan plus top-up). Outstanding is the sum. Net value is value minus outstanding, counted once.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R8</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Baner Flat · Pune</div><h5>Loan</h5></div><span class="mb">+ Add another loan</span></div><div class="banner w"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l10 18H2z"></path><path d="M12 10v5M12 18h.01"></path></svg><span>Balance last updated 8 months ago. Estimated now: <b>₹45.0 L</b>.</span><span class="x">Use estimated ₹45.0 L?</span></div><div class="two"><div class="panel"><h6>Home loan · bank <span class="badge o">Estimated from EMI schedule</span></h6><div class="kv">Original<b>₹51,50,000</b></div><div class="kv">Rate · tenure<b>8.5% · 20 years</b></div><div class="kv">EMI<b>₹44,693 (calculated check)</b></div><div class="kv">EMIs paid<b>63 (Jul 2021 → Sep 2026)</b></div><div class="kv">Outstanding<b>₹45,00,648</b></div><div class="kv">Ends<b>Jun 2041 · 14 yrs 9 m left</b></div></div><div class="panel"><h6>Against the property</h6><div class="kv">Loan to value<b>33.3%</b></div><div class="kv">Net property value<b>₹90.0 L</b></div><div class="insight">Rent after loan interest this year: about ₹1.64 L. The principal part of the EMI is not a cost; it already raises net value.</div></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Estimate formula and numbers are the PDF's. Staleness nudge at 6 months.</span></div><div><i>2</i><span>Stored as <code>asset_liabilities</code>; the future Liabilities page greys this row as "already netted in Real Estate".</span></div></div></div>
```

### R9 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R9</span><h3>Rent and expenses panel</h3></div><p class="mocknote">Two yields because they answer different questions. Family-level yield is always weighted.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup R9</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="new">Live</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><div class="hint">Baner Flat · Pune</div><h5>Rent and expenses</h5></div><span class="mb">Edit rent</span></div><div class="tiles"><div class="tile "><div class="l">Monthly rent</div><div class="v ">₹45,000</div><div class="s">rented since Jul 2021</div></div><div class="tile "><div class="l">Annual rent</div><div class="v ">₹5.40 L</div><div class="s">monthly × 12</div></div><div class="tile "><div class="l">Gross yield</div><div class="v ">4.00%</div><div class="s">on current value</div></div><div class="tile "><div class="l">Yield on cost</div><div class="v ">6.51%</div><div class="s">on ₹83 L invested</div></div></div><div class="two"><div class="panel"><h6>Yearly expenses</h6><table class="mt"><tbody><tr><td>Maintenance (₹5,000 × 12)</td><td style="text-align:right">₹60,000</td></tr><tr><td>Property tax</td><td style="text-align:right">₹20,000</td></tr><tr class="tot"><td>Annual expenses</td><td style="text-align:right">₹80,000</td></tr></tbody></table></div><div class="panel"><h6>What you keep</h6><div class="kv">Net rental income<b>₹4,60,000</b></div><div class="kv">Net yield<b>3.41%</b></div><div class="hint" style="margin-top:6px">Not subtracting EMI: its principal part reduces the loan and already raises net value.</div></div></div><div class="panel"><h6>Rent history</h6><table class="mt"><tbody><tr><td>Jul 2021 – today</td><td style="text-align:right">₹45,000 / month</td></tr></tbody></table></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Vacant or self-occupied properties hide this panel and show "Not rented · add rent".</span></div><div><i>2</i><span>Rent changes close the old row and open a new one (<code>property_recurring_items</code>).</span></div></div></div>
```

### V9 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V9</span><h3>Loan: type what is on the sanction letter</h3></div><p class="mocknote">Any three of amount, EMI, rate and tenure give the fourth. The balance is estimated until the user types one.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V9</span></div><div class="scrim"><div class="sheet"><h5 style="font:700 18px var(--font-head);color:var(--text);margin:0 0 10px">Home loan · Flat · Baner</h5><div class="fgrid"><div class="field"><label>Lender</label><div class="in   "><span>HDFC Bank</span></div></div><div class="field"><label>Start *</label><div class="in   "><span>July 2021</span><span>▾</span></div></div><div class="field"><label>Loan amount</label><div class="in   "><span>₹51,50,000</span></div></div><div class="field"><label>EMI</label><div class="in   "><span>₹44,693</span></div></div><div class="field"><label>Rate</label><div class="in   "><span>8.50% a year</span></div></div><div class="field"><label>Tenure</label><div class="in auto  "><span>20 years</span><span class="badge ok">auto</span></div><div class="h">Solved from the other three</div></div></div>
  <div class="insight">After 63 EMIs: outstanding about <b>₹45,00,648</b> · estimated from EMI schedule · ends Jun 2041 · LTV 33.3%</div><div style="display:flex;justify-content:space-between;margin-top:12px"><span class="mb">I know the balance</span><span class="mb g">Save loan</span></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Calls <code>POST /loans/solve</code> as the user types. Figures are the RE PDF §07 worked example.</span></div><div><i>2</i><span>A typed balance with an "as on" date always wins; after 6 months the estimate is offered beside it.</span></div></div></div>
```

### V10 state 1

```html
<div id="v2mocks" class="mkroot"><div class="mockhead"><span class="id">V10</span><h3>Rent check at renewal</h3></div><p class="mocknote">Rent once; one question every 11 months. The rent ledger and yields fill themselves.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup V10</span></div><div class="scrim"><div class="sheet"><h5 style="font:700 18px var(--font-head);color:var(--text);margin:0 0 6px">Flat · Baner: rent renewal</h5><div class="hint" style="margin-bottom:10px">Your agreement from Jul 2025 renews this month.</div><div style="font:700 22px var(--font-head);color:var(--text)">Is the rent still ₹45,000 a month?</div>
  <div style="display:flex;gap:8px;margin-top:14px;flex-wrap:wrap"><span class="mb g">Yes</span><span class="mb">It changed</span><span class="mb">Vacant now</span></div><div class="insight" style="margin-top:12px">If it changed we suggest ₹47,250 (your usual 5% increase). Gross yield today 4.00% · net 3.41%.</div></div></div></div><div class="mock-annot"><div><i>1</i><span>Each answer closes and opens a <code>property_recurring_items</code> row; the history stays (RE PDF p.17).</span></div><div><i>2</i><span>Escalation % and renewal months are per property, defaulted to 5% and 11.</span></div></div></div>
```

### W6 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W6</span><h3>Ownership and loans: a relation instead of a name, and a borrower share</h3></div><p class="mocknote">An outside co-owner is entered as a relation, never a full name. When one person alone took the loan, the loan can be assigned to that person instead of following ownership.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup W6</span></div><div class="inner" style="padding: 22px; max-width: 780px; margin: 0px auto; zoom: 0.945283;"><div class="panel"><h6>Owners and share <span class="badge ok">Total 100%</span></h6><table class="mt"><thead><tr><th>Owner</th><th>Relation</th><th style="text-align:right">Share</th></tr></thead><tbody><tr><td>Mr X</td><td class="m">family member</td><td style="text-align:right">50%</td></tr><tr><td>Mrs X</td><td class="m">family member</td><td style="text-align:right">25%</td></tr><tr><td>Someone outside the family <span class="badge o">outside</span></td><td>Sibling ▾</td><td style="text-align:right">25%</td></tr></tbody></table><div class="hint" style="margin-top:6px">We never ask for the co-owner’s name. Their share is not counted in your family totals.</div></div>
  <div class="panel" style="margin-top:12px"><h6>Home loan · who is the borrower?</h6><div class="chips"><span class="">Same as ownership</span><span class="on">Only Mr X</span><span class="">Choose shares</span></div><div class="kv" style="margin-top:10px">Loan outstanding<b>₹45.0 L</b></div><div class="kv">Counted against Mr X<b>₹45.0 L</b></div><div class="kv">Counted against Mrs X and the sibling<b>₹0</b></div><div class="banner i" style="margin-top:10px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>With “Same as ownership” the family would carry ₹33.75 L of this loan. Choose the borrower if only one person pays it.</span></div></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Back</span><span class="mb g">Save</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Borrower share is optional and defaults to ownership share (RR-38). <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>Relation list: Spouse, Parent, Child, Sibling, Relative, Business partner, Other. Share columns allow thirds (one row can take the remainder).</span></div></div></div>
```

### R11 state 1

```html
<div id="mk-estate" class="mkroot"><div class="mockhead"><span class="id">R11</span><h3>Ownership split with an outside co-owner</h3></div><p class="mocknote">Family totals count only the family's share. Loans split by the same percentage in v1.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup R11</span></div><div class="inner" style="padding:22px;max-width:760px;margin:0 auto"><div class="panel"><h6>Owners and share <span class="badge ok">Total 100%</span></h6><table class="mt"><thead><tr><th>Owner</th><th style="text-align:right">Share</th><th style="text-align:right">Value share</th><th style="text-align:right">Net share</th></tr></thead><tbody><tr><td>Mr X</td><td style="text-align:right">50%</td><td style="text-align:right">₹67.5 L</td><td style="text-align:right">₹45.0 L</td></tr><tr><td>Mrs X</td><td style="text-align:right">25%</td><td style="text-align:right">₹33.75 L</td><td style="text-align:right">₹22.5 L</td></tr><tr><td>Brother (not in family) <span class="badge o">outside</span></td><td style="text-align:right">25%</td><td style="text-align:right" class="m">not counted</td><td style="text-align:right" class="m">not counted</td></tr></tbody></table><div class="banner i" style="margin-top:10px"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M12 11v5M12 8h.01"></path></svg><span>Family net real estate for this property: <b>₹67.5 L</b> (75% of ₹90.0 L), not ₹90.0 L.</span></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Shares must total 100. The Save button explains what is missing instead of failing silently.</span></div></div></div>
```
