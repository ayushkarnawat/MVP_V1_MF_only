# Antigravity packet A-X1: Sidebar rows, Investments rows, Add data menu items, feature consent screen (S1, S2, S4, W4)

**DRAFT** (10 Dec 2026). **Status: READY for the three components this card builds.** The four gates hold on `batch/gre` (checked 10 Dec 2026): (1) the red tests are merged and committed: `frontend/src/shell/Sidebar.assets.test.tsx`, `frontend/src/shell/InvestmentsClassRows.test.tsx`, `frontend/src/shell/AddDataMenuItems.test.tsx`, `frontend/src/features/assets-shared/AssetConsentScreen.test.tsx` (H-RT6a); (2) the fixture is merged: `frontend/src/features/assets-shared/consent_state.json` (`data_sources.json` is there too, for card A-X2); (3) the shell and foundation are merged (H-FE1a: flag-aware sidebar rows, `withAssetFlags`, `useFeatureFlag`); (4) the owner approved the W4 wording (the orchestrator handoff records "all W1-W10 mockup wording" approved, and the delegation log of 10 Dec records the H-X2 consent wording and the A-X1 pull-forward as approved), although the mockup's own note 1 still says "needs owner approval" (open point 5). The manifest is built. **Not in this card, and MISSING (section 6):** the Investments table shell and its payload (waits for H-X1), the Add data menu container in the top bar, the `/add` routes, the consent fetch and post wiring, the Profile withdraw control. Before sending: Claude cuts `C:\Users\Dell\ag-gre-x1` from `batch/gre`, copies the git-ignored `.png` and `.tree.json` files named in section 2 into it, and answers the open points in section 6 it wants decided before the build (none blocks the three components).

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-gre-x1`. Branch: `ag/gre-x1`. New folder and project. Cut from `batch/gre`.

## 1. Status and parent
Plan card A-X1 (`Docs/superpowers/plans/2026-12-10-gold-real-estate-frontend-packets-plan.md`, "Card A-X1" and the packet standard "Task FM-3"). Standing rules: `Docs/orchestration/ui-common-rules-antigravity.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (this packet adds to them and the program file wins where they differ). The red tests are the contract: they fix the component names, files, props and strings, and the plan card's names agree with them. **What this card builds, from the four states:** `InvestmentsClassRows` (S2), `AddDataMenuItems` (S4), `AssetConsentScreen` (W4), and **nothing for S1** (the flag-aware sidebar rows already exist, see section 3). **What already exists on `batch/gre` from H-FE1a (read, do not rebuild):** `frontend/src/shell/layout/SidebarItem.tsx` (a `Soon` badge from `assetsSharedCopy.soon` on a disabled `portfolio-gold` or `portfolio-real-estate` row, plus the "Coming soon" tooltip), `frontend/src/shell/nav/AppLink.tsx` (a placeholder route renders `span role="link" aria-disabled="true"`), `frontend/src/shell/registry/buildRegistry.ts::withAssetFlags` (flag on: `status: "live"`; flag off: placeholder with a redirect to the Investments page), `frontend/src/shell/ShellRoot.tsx` (calls `withAssetFlags` with `useFeatureFlag("gold")` and `useFeatureFlag("real_estate")`), `frontend/src/features/assets-shared/useFeatureFlag.ts`, `frontend/src/lib/featureFlags.ts::flagEnabled`, `frontend/src/shell/nav/paths.ts` (`paths.gold()`, `paths.realEstate()`, `paths.import(memberId?)`, `paths.portfolio()`), `frontend/src/features/assets-shared/assetsSharedCopy.ts` (`soon`). **API (merged, `backend/app/api/assets.py`):** `GET /assets/consent` answers `{document_type: "asset_tracking", document_version, content, accepted}` (`Cache-Control: no-store`; **403 `{code: "asset_consent_required"}` when no notice is published**); `POST /assets/consent` answers 204 and records GIVEN; `DELETE /assets/consent` answers 204, records WITHDRAWN and erases the asset data; all three use `get_data_user`. The notice text is admin-published (`content`, lines separated by a newline). **The components here are presentational and call no API.** The fetch, the post and the 403 handling are named by no red test and are MISSING (open point 7). **Out of this card:** `DataSourcesPage` and its test `frontend/src/features/assets-shared/DataSourcesPage.test.tsx` (**card A-X2**; that test stays red in your folder and is not yours; do not create `DataSourcesPage`), the Home donut dialog and share tiles (S3, S5: A-X2), the Gold and Real estate pages and their add flows (A-G1, A-G2, A-R1, A-R2), the top bar (`frontend/src/shell/layout/TopBar.tsx`), the Investments page (`frontend/src/features/portfolio/**`), the route flip, and any backend file.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S1 | 1 | `Docs/orchestration/gre-mockups/S1/01-the-two-route-files-flip-from-placeholder-to-live-nothing-else-in-the-sidebar-ch.html` | `Docs/orchestration/gre-mockups/S1/01-the-two-route-files-flip-from-placeholder-to-live-nothing-else-in-the-sidebar-ch.png` | `Docs/orchestration/gre-mockups/S1/01-the-two-route-files-flip-from-placeholder-to-live-nothing-else-in-the-sidebar-ch.tree.json` |
| S2 | 1 | `Docs/orchestration/gre-mockups/S2/01-the-instrument-allocation-table-already-lists-these-as-coming-soon-they-get-numb.html` | `Docs/orchestration/gre-mockups/S2/01-the-instrument-allocation-table-already-lists-these-as-coming-soon-they-get-numb.png` | `Docs/orchestration/gre-mockups/S2/01-the-instrument-allocation-table-already-lists-these-as-coming-soon-they-get-numb.tree.json` |
| S4 | 1 | `Docs/orchestration/gre-mockups/S4/01-today-add-data-starts-a-mutual-fund-statement-import-after-one-menu-three-choice.html` | `Docs/orchestration/gre-mockups/S4/01-today-add-data-starts-a-mutual-fund-statement-import-after-one-menu-three-choice.png` | `Docs/orchestration/gre-mockups/S4/01-today-add-data-starts-a-mutual-fund-statement-import-after-one-menu-three-choice.tree.json` |
| W4 | 1 | `Docs/orchestration/gre-mockups/W4/01-asked-once-the-first-time-the-user-adds-gold-or-property-it-is-separate-from-the.html` | `Docs/orchestration/gre-mockups/W4/01-asked-once-the-first-time-the-user-adds-gold-or-property-it-is-separate-from-the.png` | `Docs/orchestration/gre-mockups/W4/01-asked-once-the-first-time-the-user-adds-gold-or-property-it-is-separate-from-the.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: no route of its own. S1 is the existing sidebar in `/portfolio` mode (`Back`, `Investments`, the rows). S2 draws the Investments page (`/portfolio`, `paths.portfolio()`, route id `portfolio`; the page is `frontend/src/features/portfolio/PortfolioPage.tsx`) and `InvestmentsClassRows` is only the two table rows that page will mount (open point 2). S4 draws the top bar's Add data menu opened on Home; `AddDataMenuItems` is only the four list items (open point 3). W4 draws the consent screen as a centred column with no backdrop, no close button and no title bar; **how it is mounted (a modal over the Gold or Real estate page, or a focus page) is not drawn and no test says: MISSING (open point 7)**, so build the screen's content only, as a component that fills the width it is given up to the drawn 780 px column. S1 and W4 are narrow frames (the plan's focus layout), S2 and S4 are full frames. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY three things from four drawn states. Everything else drawn in S2 and S4 (the shell, the donut, the table's header and Mutual Funds row, the Coming soon row, the page chrome, the closed top bar) is existing screen or belongs to another card.

**S1, sidebar before and after: build nothing.** Two sidebars are drawn side by side: Before (Gold and Real Estate each with a `Soon` pill, greyed) and After (the same rows without the pill, clickable). The code already does exactly this: `SidebarItem` shows `assetsSharedCopy.soon` and the tooltip only when `withAssetFlags` has turned the row into a placeholder, and the flag-on case renders a normal `NavLink` to `paths.gold()` or `paths.realEstate()`. The red test `Sidebar.assets.test.tsx` checks all four flag combinations and is expected to be green on a clean `batch/gre` (it was written after the H-FE1a code; **Claude has not run it**: if it is red in your folder, stop and report the failing assertion; do not edit any shell file). The drawing's green `Live` pill on the Gold row of the After sidebar has no key, is not drawn on the Real Estate row, is required by no test, and the existing code shows no such pill for any live row: **do not build it** (open point 1).

**(1) `InvestmentsClassRows`, from S2:** the two table rows for the two new classes, nothing else. It returns a fragment of exactly two `tr` (the red test mounts it inside a bare `table > tbody` and counts `getAllByRole("row")` = 2, so **no header row and no wrapper element**). Each row has exactly six `td` (the test counts `getAllByRole("cell")` = 6; no `th`). Cell 1: a 9 px round colour dot (decorative), the class name in bold as a **link** to the class page (`Gold` to `paths.gold()`, `Real Estate` to `paths.realEstate()`); the link's accessible name must be exactly the label, so the badge and the hint sit **beside** the link in the same cell, not inside it. The Gold row carries a small badge `new` after the name; the Real Estate row carries the muted hint `net of loans` after the name. Cells 2 to 6, right aligned: `Value` (`formatCompactRupees(value)`), `Share` (`formatPercent(share)`), `Invested` (`formatCompactRupees(invested)`), `Gain` (`formatCompactRupees(gain)`, green text, the drawing's `pos`), `XIRR` (`formatPercent(xirr)`, or the single en dash in the muted colour when `xirr` is `null`; **never call `formatPercent(null)`: it returns an em dash, and the test and the drawing want the en dash**). No `Soon`, no `Coming soon`, no tooltip in either row. Row order is the order of the `rows` prop. The drawn numbers are illustrative; every figure comes from the prop. The Real Estate XIRR is `null` in v1 (mockup note 1).

**(2) `AddDataMenuItems`, from S4:** the four items of the open Add data menu, as four `li` (the red test counts `getAllByRole("listitem")` = 4, so no extra `li`, no separator `li`; the caller supplies the `ul` or the popup). Order and look: `Mutual fund statement` (upload icon), `Add gold` (coin icon), `Add property` (building icon), `Demat statement` (document icon) greyed with the `Soon` pill at the right. The first three are links; the fourth is **not** a link and carries no `href`. Hrefs, exactly as the test builds them: `paths.import(memberId)`; the string `paths.gold()` + `/add` + suffix; the string `paths.realEstate()` + `/add` + suffix, where `suffix` is `?member=` + `encodeURIComponent(memberId)` when `memberId` is given and the empty string otherwise (mockup note 2: a member page passes `?member=` so the right owner is preselected). There is no `paths` helper for `/add`: build the string inline as the test does and do not edit `paths.ts`. The panel around the items (width 300 px, border, shadow, the trigger button `+ Add Data` with its caret) is **not** part of this component; see open point 3.

**(3) `AssetConsentScreen`, from W4, top to bottom:** a heading `Before you add gold or property` (a real heading: the test finds it with `getByRole("heading", { name })`); one muted line under it, `These details are private to your family. We need your separate consent to keep them.`; **two bordered panels** whose rows are **not copy but the notice itself**: they render `notice.content` line by line, verbatim (the red test asserts every line of the content split on newlines is on screen). The fixture's nine lines are, in order: `What we keep`, `Gold: ...`, `Property: ...`, `Not kept: ...`, `Why and who sees it`, `Why: ...`, `Who sees it: ...`, `Never: ...`, `Withdraw: ...`. **Rule to build (open point 4 explains why it is inferred):** a line with no colon-and-space is a panel heading (drawn 15 px bold) and starts a new panel; a line with a colon-and-space is a row of the current panel, drawn as the label (the text before the first colon, muted, left) and the value (the text after it, bold, right-aligned in the row). The first panel holds three rows, the second four, as drawn. Never retype or reword a line, never hard-code one: the published text can differ from the fixture. Below the panels: a checkbox (a real native `input type="checkbox"`, unchecked on open) with the label `I agree that Unifolio may keep my gold and property details for this purpose.` followed by a `Privacy Policy` link inside the same label (drawn underlined). Last row, space-between: a secondary button `Not now` at the left, a green primary button `Agree and continue` at the right. **`Agree and continue` is a real `disabled` button until the checkbox is ticked** (the red test clicks it while disabled and expects `onAgree` not to run; ticking enables it, unticking disables it again). `Not now` always works and calls `onCancel`. `Agree and continue` calls `onAgree` once per click while enabled. The screen never calls an API and never decides what happens after `onAgree` or `onCancel`.

### S1 state 1

```text
Strings:
Before
Back
Investments
Mutual Funds
Equity
Soon
Debt
Soon
Gold
Soon
Real Estate
Soon
Others
Soon
Profile
Help
After
Back
Investments
Mutual Funds
Equity
Soon
Debt
Soon
Gold
Live
Real Estate
Others
Soon
Profile
Help

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | min-width:0; padding:14px; display:grid; grid-template-columns:1fr 1fr; gap:14px
div |
div.hint | margin-bottom:6px
div | border:1px solid var(--line); border-radius:12px; overflow:hidden; display:grid
aside.side |
div.nv.back |
span |
div.nv | color:var(--text); font-weight:700
span |
div.nv.on |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
div |
div.hint | margin-bottom:6px
div | border:1px solid var(--line); border-radius:12px; overflow:hidden; display:grid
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
div.nv.on |
span |
span.new |
div.nv |
span |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |

Notes:
1. "Soon" badge and tooltip disappear on Gold and Real Estate. Equity, Debt and Others stay as they are.
```

### S2 state 1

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
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Investments
Family combined
By instrument
share of tracked assets
Instrument
Value
Share
Invested
Gain
XIRR
Mutual Funds
₹2.00 Cr
22.7%
₹1.42 Cr
₹0.58 Cr
14.8%
Gold
new
₹0.40 Cr
4.5%
₹0.13 Cr
₹0.27 Cr
20.7%
Real Estate
net of loans
₹6.40 Cr
72.7%
₹3.10 Cr
₹3.30 Cr
–
Direct Stocks, US Stocks, FDs and Bonds, Debt, Others
Coming soon
Example numbers: MF value and invested are placeholders; Gold and Real Estate are the PDFs'.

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
div.nv.on |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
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
div.panel |
h6 |
span.hint |
div.donutwrap | align-items:flex-start
table.mt | flex:1; min-width:420px
thead |
tr |
th |
th | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
th | text-align:right
tbody |
tr |
td |
b |
td | text-align:right
td | text-align:right
td | text-align:right
td.pos | text-align:right
td | text-align:right
tr |
td |
b |
span.badge.new |
td | text-align:right
td | text-align:right
td | text-align:right
td.pos | text-align:right
td | text-align:right
tr |
td |
b |
span.hint |
td | text-align:right
td | text-align:right
td | text-align:right
td.pos | text-align:right
td | text-align:right
span.m |
tr | color:var(--faint)
td |
td | text-align:right
span.badge.o |
div.hint | margin-top:6px

Notes:
1. Real Estate XIRR shows "–" in v1 (the PDF uses CAGR and says an exact XIRR comes later with dated costs).
2. Rows link to the module pages. Placeholders keep their disabled look.
3. Share label question: Q7.
```

### S4 state 1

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
Others
Soon
Profile
Help
Ask Mira
Add data
Family combined ▾
Home
Family combined
Per member
+ Add Data ▾
Mutual fund statement
Add gold
Add property
Demat statement
Soon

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
div.nv.on |
span |
div.nv.dis |
span |
span.soon |
div.nv.dis |
span |
span.soon |
div.nv |
span |
div.nv |
span |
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
div | display:flex; gap:8px; align-items:center; flex-wrap:wrap
span.seg |
span.on |
span |
span.mb |
div | display:flex; justify-content:flex-end
div.panel | width:300px; box-shadow:0 8px 24px rgba(0,0,0,.12)
div.nv | color:var(--text)
span |
div.nv | color:var(--text)
span |
div.nv | color:var(--text)
span |
div.nv.dis |
span |
span.soon |

Notes:
1. Existing /import route is untouched. The menu items route to /import, /portfolio/gold/add, /portfolio/real-estate/add.
2. Per-member pages pass ?member= so the right owner is preselected (Q18).
```

### W4 state 1

```text
Strings:
Before you add gold or property
These details are private to your family. We need your separate consent to keep them.
What we keep
Gold
type, weight, purity, purchase details, where it is kept
Property
type, PIN and locality, purchase, value, rent, loans, co-owners’ relation
Not kept
street address, tenant names, documents
Why and who sees it
Why
to value your gold and property, show returns and send reminders
Who sees it
you and members of your family account
Never
sold, or used for advertising
Withdraw
any time in Profile; we then delete it
I agree that Unifolio may keep my gold and property details for this purpose.
Privacy Policy
Not now
Agree and continue

Elements:
div.mock.narrow |
div.chrome |
span |
div.inner | padding:22px; max-width:780px; margin:0 auto
h5 | font:700 22px var(--font-head); color:var(--text); margin:0 0 6px
div.hint | margin-bottom:14px
div.panel |
h6 |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.panel | margin-top:12px
h6 |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.kv |
b |
div.field | margin-top:14px
label |
u |
div | display:flex; justify-content:space-between; margin-top:16px
span.mb |
span.mb.g |

Notes:
1. Published from the admin site like the Vault consent; a new consent purpose. The Add button stays disabled until agreed. New wording, needs owner approval before any packet.
2. Every gold and property route answers 403 until this consent exists (get_data_user). Counsel to confirm the DPDP notice and how children’s gold is handled; the flow stays closed for minors until then.
3. Locker contents never appear in notifications, email digests or the PDF export by default.
```

## 4. Every string, verbatim

**Rule (the owner's, 10 Dec): only strings drawn in these four mockups may be used, verbatim, through keys. A string you need that is not listed below is reported under "strings flagged NEW" and left out of the code.** Names, numbers and dates drawn in the mockups are illustrative: they come from props or the payload, never from copy. The consent text lines (`What we keep`, `Gold: type, weight, ...` and the rest of the notice) are **not copy keys at all**: they come from the `notice` prop.

**Already keyed and reused (exact text):** `assetsSharedCopy.soon` (`Soon`, `frontend/src/features/assets-shared/assetsSharedCopy.ts`), `goldCopy.title` (`Gold`) and `goldCopy.add` (`Add gold`) (`frontend/src/features/gold/goldCopy.ts`), `realEstateCopy.title` (`Real Estate`) and `realEstateCopy.add` (`Add property`) (`frontend/src/features/real-estate/realEstateCopy.ts`). All three files are read-only for you.

**NEW copy keys, to be created by you in ONE new file `frontend/src/features/assets-shared/assetsShellCopy.ts`, exporting `export const assetsShellCopy = { ... } as const;`, with exactly these keys and this text (each from the mockup named in brackets; nothing else goes in the file):**
- `consent.title`: `Before you add gold or property` [W4]
- `consent.intro`: `These details are private to your family. We need your separate consent to keep them.` [W4]
- `consent.agree`: `I agree that Unifolio may keep my gold and property details for this purpose.` [W4]
- `consent.privacyPolicy`: `Privacy Policy` [W4]
- `consent.notNow`: `Not now` [W4]
- `consent.agreeAndContinue`: `Agree and continue` [W4]
- `rows.new`: `new` [S2]
- `rows.netOfLoans`: `net of loans` [S2]
- `rows.noXirr`: one en dash, U+2013 [S2]
- `menu.mutualFundStatement`: `Mutual fund statement` [S4]
- `menu.dematStatement`: `Demat statement` [S4]

**Drawn but NOT built in this card (do not add keys for them):** S2's table header (`By instrument`, `share of tracked assets`, `Instrument`, `Value`, `Share`, `Invested`, `Gain`, `XIRR`), its `Mutual Funds` row, its `Direct Stocks, US Stocks, FDs and Bonds, Debt, Others` / `Coming soon` row and its example-numbers hint (open point 2); S4's trigger `+ Add Data`; S1's `Live` pill (open point 1); the mockup annotations (`Published from the admin site ...`, `Counsel to confirm ...`, `Locker contents never appear ...`), which are notes for the team and never UI.

**Plan versus mockup, strings:** the mockup draws the consent rows as a label and a bold value with no colon (`Gold` then `type, weight, purity, ...`), while the published text and the fixture carry a colon (`Gold: type, weight, purity, ...`). The colon belongs to the notice line: draw the label without it, as the mockup does (open point 4). The W4 strings above equal the strings the red test asserts character for character; the typographic apostrophe in `co-owners’ relation` is inside the notice, not copy.

## 5. DOM, test ids, buttons, roles

**Files, export names and props (all fixed by the red tests; invent no other prop):**

| File | Export | Props (from the test's render) |
|---|---|---|
| `frontend/src/shell/InvestmentsClassRows.tsx` | `InvestmentsClassRows` (named export) | `rows`: a readonly array of `{ key: "gold" or "real_estate"; value: string; share: string; invested: string; gain: string; xirr: string or null }`. All money and percent fields are decimal strings (`"3960000.00"`, `"4.5"`, `"20.7"`): format them with `formatCompactRupees` and `formatPercent` from `frontend/src/lib/format.ts`, never `Number`, `parseFloat` or `toFixed`. The test passes an `as const` array, so declare the prop `readonly`. Name and export the row type yourself. |
| `frontend/src/shell/AddDataMenuItems.tsx` | `AddDataMenuItems` (named export) | `memberId?: string` (the test passes `undefined` and `"synthetic-member"`). No flag prop and no callback prop. |
| `frontend/src/features/assets-shared/AssetConsentScreen.tsx` | `AssetConsentScreen` (named export) | `notice: { document_type: "asset_tracking"; document_version: string; content: string; accepted: boolean }` (the `ConsentOut` shape of `GET /assets/consent`), `onAgree: () => void`, `onCancel: () => void`. Put the prop type in `AssetConsentScreen.props.ts` beside it (the `assets-shared` convention: `SourceBadge.props.ts`, `StatusChip.props.ts`). |

**Test ids: none.** The red tests find everything by role and text. Add no `data-testid`.

**Gotchas the tests force (read each against the test file):**
1. **Links are `Link` from `react-router`, not `AppLink`.** Both new shell components are mounted in a bare `MemoryRouter` with no registry. `AppLink` reads the default registry, where `portfolio-gold` and `portfolio-real-estate` are still `placeholder`, and then renders a `span role="link" aria-disabled` **without an `href`**, which fails the `href` assertions. (The sidebar keeps using `AppLink`; you do not touch it.)
2. `InvestmentsClassRows`: the link text is only the label (`getByRole("link", { name: "Gold" })` is an exact match), so put `new` and `net of loans` outside the `a`. `getByText("new")` and `getByText("net of loans")` must each match exactly one element on the whole screen, so each string appears once (not once per row, not also as a `title` text node). The row's accessible name is matched with `/Gold/` and `/Real Estate/`: the Gold row must not contain the words `Real Estate` and the other way round. `row.queryByText(/Soon/i)` must find nothing.
3. `InvestmentsClassRows`: Value, Invested and Gain use `formatCompactRupees`; Share and XIRR use `formatPercent`; the null XIRR is the en dash from `assetsShellCopy.rows.noXirr`.
4. `AddDataMenuItems`: `getByText("Demat statement").closest("li")` must contain the `Soon` text (from `assetsSharedCopy.soon`) and **no element with role `link`**; render that row as a `div` or `span`, not an anchor. Icons are `lucide-react` (the repo's icon package), `aria-hidden="true"`, so link names stay exactly `Mutual fund statement`, `Add gold`, `Add property`. Do not call `useAuth`, `useFeatureFlag` or any context: the test has no provider and would throw.
5. `AssetConsentScreen`: every notice line is looked up with `getByText(line, { exact: false })`, which reads **one element's own text nodes** and throws if two elements match. A line must therefore appear whole in a single text node of one element. The mockup splits each row into a label and a bold value, so a plain two-element row does **not** pass. **Build it this way (open point 4 gives the alternative):** per row render a visually hidden element (use the repo's existing screen-reader-only utility; if there is none, report it) that holds the whole line `Label: value`, and the drawn two-tone label and value beside it with `aria-hidden="true"`. A heading line (no colon-and-space) is rendered once, as the panel heading, with no hidden copy. Check by hand that each line matches exactly one element.
6. `AssetConsentScreen`: the checkbox is found by `getByRole("checkbox", { name: /I agree that Unifolio may keep my gold and property details for this purpose/ })`, so wrap the input and text in one `label` (or tie them with `htmlFor` and an id from `useId`); the `Privacy Policy` link may sit inside that label (the name regex is not anchored). `getByRole("link", { name: "Privacy Policy" })` must be unique and is an exact match. The link goes to `LEGAL_PATHS.privacy_policy` (`/legal/privacy`, exported from `frontend/src/features/legal/ConsentNotice.tsx`, the existing public page) with `target="_blank"` and `rel="noopener noreferrer"`, as `ConsentNotice` does; import the constant, do not retype the path.
7. `AssetConsentScreen`: state is only local (`useState` for the tick). `disabled` is the real attribute on the `Agree and continue` button (`toBeDisabled`), not `aria-disabled` alone. It starts unchecked whatever `notice.accepted` says (no test and no mockup defines the `accepted: true` case: MISSING, do not invent behaviour for it).
8. Both `Not now` and `Agree and continue` are `button` elements with `type="button"` (there is no form).
9. Money, percent and share arrive as strings; the components never add, round or compare them.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| sidebar, flag off | `withAssetFlags(..., { gold: false })` | row greyed, `Soon` pill, tooltip `Coming soon`, `aria-disabled`, click does nothing (**exists, built in H-FE1a**) | S1 Before |
| sidebar, flag on | `{ gold: true }` | normal link to `paths.gold()`, no pill (**exists**) | S1 After |
| class rows, ready | `rows` with both keys | two rows as section 3 | S2 |
| class rows, Real Estate XIRR null | `xirr: null` | en dash, muted | S2 |
| class rows, loading, error, empty, one class only, partial data | **MISSING: not drawn, not tested, and the payload does not exist yet (H-X1)** | the table that mounts the rows decides; the component renders what it is given | none |
| class rows, negative gain | **MISSING: not drawn** (the drawing shows only green gains); do not invent a colour or a sign, report it | none | none |
| add data, no member | `memberId` undefined | three links with no query string, Demat greyed with `Soon` | S4 |
| add data, member scope | `memberId="synthetic-member"` | the same three links with `?member=synthetic-member`; the import link comes from `paths.import(memberId)` | S4 note 2 |
| add data, a flag off | **MISSING: not drawn, not tested** (open point 3); the component shows all four items | none | none |
| consent, first open | `notice` from `consent_state.json` (`accepted: false`) | checkbox unticked, `Agree and continue` disabled | W4 |
| consent, agreed | checkbox ticked | `Agree and continue` enabled; click calls `onAgree` once | W4 |
| consent, ticked then unticked | click the checkbox twice | button disabled again | W4 |
| consent, not now | click `Not now` | `onCancel` once, `onAgree` never | W4 |
| consent, already accepted (`accepted: true`) | **MISSING: not drawn, not tested** | none | none |
| consent, loading, load error, 403 `asset_consent_required`, post error, posting | **MISSING: not drawn; belongs to the wiring (open point 7)**; the component has no prop for them | none | none |
| consent, 403 for a minor (`minor_gold_disabled`) | not this screen: backend only until counsel answers (mockup note 2) | none | W4 note 2 |

**Open points for Claude (plan versus code, and what is MISSING).** Answer the ones you want decided before the build; none stops the three components. Antigravity reports, never decides:

1. **Sidebar (S1): the plan says build live rows, the code already has them.** `SidebarItem`, `AppLink`, `withAssetFlags`, `ShellRoot` and `useFeatureFlag` from H-FE1a do the whole of S1, and the S1 caption "the two route files flip from placeholder to live" is Claude's step (the route files `portfolio-gold.route.tsx` and `portfolio-real-estate.route.tsx` stay placeholders until A-G1 and A-R1 have pages). Nothing to build. The `Live` pill drawn on the After Gold row only: not built; the owner says whether it is a drawing annotation or a real badge (no key exists).
2. **Investments rows (S2): the plan says reuse the Investments page, and the page has no such table.** `frontend/src/features/portfolio/sections/InstrumentAllocation.tsx` draws a donut and a legend list (`Mutual Funds`, then `Coming soon` rows), not a six-column table with Value, Share, Invested, Gain, XIRR. The backend `compute_instrument_allocation` (`backend/app/services/dashboard/instrument_allocation.py`) still returns Gold and Real Estate as `coming_soon` with null numbers; H-X1 (net-worth aggregator, Opus gate 3, on HOLD until H-G5) changes that. **MISSING: the payload the rows read** (the `{key, value, share, invested, gain, xirr}` shape is only the red test's hand-made fixture), the table header and Mutual Funds row, the wiring into `PortfolioPage`, and an edit of `InstrumentAllocation` (which has its own tests). This card delivers `InvestmentsClassRows` unwired. The mockup's dot colours (`#FBBF24` gold, `#2563EB` real estate) differ from the live series tokens `--c6` and `--c7` that `bucketColor` in `features/portfolio/portfolioCopy.ts` already gives these two classes: use the tokens and report the difference.
3. **Add data menu (S4): the plan says reuse the existing Add data menu, and there is none.** `frontend/src/shell/layout/TopBar.tsx` has one plain button `+ Add data` that calls `openImport()`, and `TopBar.test.tsx` asserts exactly that. The drawn menu (a 300 px panel under a `+ Add Data` trigger with a caret) needs a TopBar edit that changes those assertions. **MISSING: the container, the trigger, the focus handling and the TopBar test change: Claude's.** Also: (a) `/portfolio/gold/add` and `/portfolio/real-estate/add` are **not routes** in the registry (the A-R2 and A-G2 flows are modals opened from their pages), so those two links would land on the not-found page today: MISSING: Claude decides the route or redirect before wiring; (b) with a flag off the drawn menu would still list `Add gold` or `Add property`: MISSING: hide or disable by flag in the container (the component takes no flag by design); (c) `paths.ts` has no helper for the `/add` paths (the test builds them inline).
4. **Consent text layout (W4) versus the red test.** The test needs each notice line whole in one element's own text; the mockup draws label and value as two elements and without the colon. Option A: render each line as one plain text node (passes, loses the label-and-value split: a named difference). **Option B (built by default here): a hidden full line plus an aria-hidden two-tone drawing** (passes and matches the drawing). Also **the grouping rule is inferred**: the test only requires every line to appear, the mockup shows two panels; the inference (no colon-and-space means heading) holds for the fixture and the drawn text but is in no spec. Claude confirms or gives the rule, or asks for the notice to carry its structure.
5. **Wording status.** The W4 mockup note 1 still says "New wording, needs owner approval before any packet". The orchestrator handoff records the owner approving all W1-W10 mockup wording and the delegation log (round 3) records the H-X2 consent wording approved. Claude confirms before sending; the strings are the drawn ones and equal the test's.
6. **Dark mode and tokens.** See sections 7 and 8: named differences are the 18 px panel radius, the green gradient on the primary button, the blue tint of the `new` badge and the two dot colours.
7. **Consent wiring, mount and Profile withdraw: all MISSING and in no red test.** (a) The front end has no client for `GET`, `POST` or `DELETE /assets/consent`; (b) where the screen is mounted (modal or page), when it is shown (the first Add gold or Add property click, and on a 403 `asset_consent_required`) and what `onAgree` does (post, then continue into the flow); (c) the Profile control that withdraws (`DELETE /assets/consent`, which erases the gold and property data, so it needs its own confirm wording and has no mockup) and whether `features/profile-v2/components/ConsentList.tsx` lists the new purpose (unverified); (d) the minors rule is backend only. None of this is built here; write nothing for it.
8. **`DataSourcesPage`** (`DataSourcesPage.test.tsx`, fixture `data_sources.json`, mockup W8) belongs to card A-X2. It is red on `batch/gre` today because the component does not exist; leave it red.

## 7. Tokens

Map every value through `Docs/orchestration/gre-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (the tables below). S2 and S4 are drawn inside `div.inner` with `zoom: 0.945283` (a drawing artefact: read the measured sizes as proportions, not as literal pixels). **S2 table (`table.mt`, 580 px wide in the drawing):** header cells 10 px bold uppercase with letter-spacing 0.08em, muted, `padding 0 10px 9px`, bottom border `--line`; body cells `padding 12px 10px`, bottom border `--line`, 13 px, text colour; numeric cells right aligned; the last row has no bottom border. Row height about 43 px. The dot is 9 px, round, `margin-right 8px`. The badge `new` is the `.badge` pill (10.5 px bold, `padding 3px 10px`, fully round) with the info tint (`--info-soft` background, `--info` text; the token map says there is no exact live blue tint token: use the existing info treatment and report it). The `net of loans` hint is 12 px muted. The Gain cell uses `--accent-ink` (live: `--pos-text`). The dash is muted. **S4 menu panel (`div.panel`, 300 px wide, 284 px measured, shadow `0 8px 24px rgba(0,0,0,.12)`, radius 18 px, padding 18px 20px):** four rows of the `nv` pattern (13 px, weight 600, `padding 9px 11px`, radius 12 px, icon 16 px, `gap 10px`), the first three in the text colour, the Demat row in the faint colour with the `Soon` pill pushed right (`.soon`: 10 px 600, `padding 2px 8px`, round, card background, muted text). The panel itself is not built (open point 3); build only the rows so they look right inside a 300 px container. **W4 (`div.inner`, `max-width 780px`, padding 22 px, centred; narrow frame):** the title is 22 px bold in the heading font; the hint under it 12 px muted with `margin-bottom 14px`; the two panels are 736 px wide (the column minus padding), radius 18 px, `padding 18px 20px`, surface background, border `--line`, the second with `margin-top 12px`; the panel heading is 15 px bold with `margin-bottom 12px`; each row (`.kv`) is a flex row with `justify-content: space-between`, `gap 12px`, `padding 5px 0`, 12.5 px, the label muted and the value weight 600 in the text colour; row height about 29 px. The agree line is 12 px bold (label), the tick box 14 px, `margin-top 14px`; the buttons row has `margin-top 16px`, space-between; both buttons are 32 px high, `padding 8px 15px`, radius 11 px, 12.5 px bold; `Not now` has a surface background and a `--line` border, `Agree and continue` has the green gradient (white text, a soft green shadow): **use the repo's existing primary green button token or component (`components/ui/button.tsx` or `components/Button.tsx`, whichever the A-R1 and A-R2 cards use; **MISSING: which one Claude wants**) and report the difference; never write the gradient as hex.** Radius 18 px has no token (the radius tokens are 8, 12 and 20 px): a named fidelity difference, do not add a token. Padding and gaps use the `--space-*` tokens where equal (4, 8, 12, 16, 24); the others (5, 9, 11, 22 px) are named differences listed in your report.

### S1 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 750 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 147 | 1408 | 610 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 189 | 1406 | 567 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 32 | 227 | 680 | 514 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 728 | 227 | 680 | 514 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 773 | 1408 | 49 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 148 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| logo | 46 | 247 | 651 | 40 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| logo | 742 | 247 | 651 | 40 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 46 | 290 | 651 | 38 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 46 | 337 | 651 | 38 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 46 | 377 | 651 | 38 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 46 | 418 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 46 | 458 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 46 | 499 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 46 | 539 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 46 | 580 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 46 | 647 | 651 | 38 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 46 | 688 | 651 | 38 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv back | 742 | 290 | 651 | 38 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 742 | 337 | 651 | 38 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 742 | 377 | 651 | 38 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 742 | 418 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 742 | 458 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 742 | 499 | 651 | 38 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv   | 742 | 539 | 651 | 38 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 742 | 580 | 651 | 38 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |

### S2 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 757 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 242 | 365 | 752 | 297 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| donutwrap | 262 | 411 | 713 | 211 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mt | 394 | 411 | 580 | 211 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 70 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| bar | 242 | 298 | 752 | 48 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 262 | 628 | 713 | 16 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 354 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 431 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 469 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 507 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 545 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 653 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 691 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |

### S4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 758 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock  | 16 | 171 | 1408 | 572 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| app | 17 | 213 | 1002 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| main | 217 | 213 | 802 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| side | 17 | 213 | 200 | 529 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 759 | 1408 | 71 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| chrome | 17 | 172 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| panel | 711 | 349 | 284 | 178 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| topbar | 242 | 230 | 752 | 50 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.8) | 16px |
| mocknote | 16 | 108 | 625 | 47 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| bar | 242 | 298 | 752 | 32 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| nv | 731 | 367 | 244 | 35 | 13px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv | 731 | 403 | 244 | 35 | 13px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv | 731 | 438 | 244 | 35 | 13px 600 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv dis | 731 | 474 | 244 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| ask | 252 | 238 | 237 | 33 | 12.5px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 12px |
| seg | 675 | 298 | 207 | 32 | 13.5px 400 | rgb(75, 75, 75) | rgb(245, 245, 245) | 99px |
| logo | 30 | 231 | 173 | 38 | 17px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| nv back | 30 | 272 | 173 | 35 | 13px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv | 30 | 316 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv on  | 30 | 354 | 173 | 35 | 13px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 392 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 431 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 469 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv   | 30 | 507 | 173 | 35 | 13px 600 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 12px |
| nv  dis | 30 | 545 | 173 | 35 | 13px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 12px |

### W4 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| mkroot | 16 | 72 | 1408 | 833 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock narrow | 16 | 194 | 1408 | 581 | 13.5px 400 | rgb(75, 75, 75) | rgb(252, 252, 252) | 22px |
| inner | 330 | 236 | 780 | 538 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mock-annot | 16 | 791 | 1408 | 114 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| panel | 352 | 491 | 736 | 182 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| panel | 352 | 325 | 736 | 153 | 13.5px 400 | rgb(75, 75, 75) | rgb(255, 255, 255) | 18px |
| chrome | 17 | 195 | 1406 | 41 | 13.5px 400 | rgb(75, 75, 75) | color(srgb 1 1 1 / 0.72) | 0px |
| mocknote | 16 | 108 | 625 | 70 | 14.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| mockhead | 16 | 72 | 1408 | 28 | 15.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 373 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 402 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 431 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 539 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 567 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 596 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| kv | 373 | 625 | 694 | 29 | 12.5px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| hint | 352 | 294 | 736 | 17 | 12px 400 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 0px |
| field | 352 | 687 | 736 | 17 | 13.5px 400 | rgb(75, 75, 75) | rgba(0, 0, 0, 0) | 0px |
| mb g | 939 | 720 | 149 | 32 | 12.5px 700 | rgb(255, 255, 255) | rgba(0, 0, 0, 0) | 11px |
| mb | 352 | 720 | 81 | 32 | 12.5px 700 | rgb(17, 17, 17) | rgb(255, 255, 255) | 11px |
| id | 16 | 74 | 45 | 24 | 12px 500 | rgb(217, 119, 6) | rgb(254, 243, 226) | 99px |

## 9. Accessibility and keyboard

**`InvestmentsClassRows`:** a real table row structure (`tr`, `td`); the class name is a link with a visible focus ring (`--ui-focus`); the colour dot is `aria-hidden` and the badge repeats no information. The en dash cell has no text alternative because every string must be one the mockup draws: list in your report that one is needed (**MISSING: wording**). Gain is not conveyed by colour alone (the formatter shows the value). **`AddDataMenuItems`:** each item is a real link (keyboard `Enter`), the disabled Demat row is not focusable and not a link; the visible text is the accessible name, icons are `aria-hidden`; focus rings on the three links. The menu pattern around it (`role="menu"`, arrow keys, `Escape`) is the container's and is not built here. **`AssetConsentScreen`:** a heading hierarchy (the title, then the panel headings as real headings of the next level, not `div`s); the checkbox is a native input with a real label (a click on the label text toggles it); the `Privacy Policy` link opens in a new tab; `Agree and continue` is a native disabled button (not focusable while disabled), so after ticking the tab order is checkbox, `Privacy Policy`, `Not now`, `Agree and continue`; both buttons have a visible focus ring. The hidden full-line elements of the rows (gotcha 5) are the screen-reader text and the drawn two-tone is `aria-hidden`, so each line is read once. When the screen opens inside a dialog or page, focus and the dialog title belong to that container (open point 7), not to this component.

## 10. Red tests and fixtures

**Red tests: handoff H-RT6a** (`Docs/orchestration/2026-12-10-gre-h-rt6-handoff.md`; merged on `batch/gre` and committed; each of the three fails today only because its component file is missing; the sidebar test exercises code that already exists). **Read each file before you build; they are the contract.**

| Test file | Test name (exact) | Component under test | Status on a clean `batch/gre` |
|---|---|---|---|
| `frontend/src/shell/Sidebar.assets.test.tsx` | `sidebar Gold and Real Estate rows live when flags on, "Soon" when off (S1)` | existing `Sidebar`, `SidebarItem`, `AppLink`, `buildRegistry`, `withAssetFlags` | believed green (written against H-FE1a code; **not run by Claude**). If red: stop and report, edit nothing. |
| `frontend/src/shell/InvestmentsClassRows.test.tsx` | `Investments rows show value and share (S2)` | `frontend/src/shell/InvestmentsClassRows.tsx` | red: module missing |
| `frontend/src/shell/AddDataMenuItems.test.tsx` | `Add data menu lists gold and property (S4)` | `frontend/src/shell/AddDataMenuItems.tsx` | red: module missing |
| `frontend/src/features/assets-shared/AssetConsentScreen.test.tsx` | `consent screen blocks Add until agreed (W4)` | `frontend/src/features/assets-shared/AssetConsentScreen.tsx` | red: module missing |
| `frontend/src/features/assets-shared/DataSourcesPage.test.tsx` | `data sources page lists AMFI, RBI, NHB RESIDEX, India Post (GODL-India), states (W8)` | `DataSourcesPage` | **card A-X2. Not yours. It stays red. Do not run it, do not create the component.** |

**Fixtures (merged, beside the tests; read-only):** `frontend/src/features/assets-shared/consent_state.json` (imported with the `?raw` suffix: `{ document_type: "asset_tracking", document_version: "synthetic-v1", accepted: false, content: <nine lines joined by newlines> }`; hand-made, shaped like the `ConsentOut` of `GET /assets/consent`). The class-rows and menu tests keep their small fixtures inline (the `rows` constant; the `memberId` values). `data_sources.json` belongs to A-X2.

**Other tests that read names you touch (run them; they must stay green):** `frontend/src/shell/assetRoutes.test.tsx` (flag-aware routes and sidebar; no file of yours changes it, but it proves the sidebar), `frontend/src/shell/guards.test.ts` (**scans every non-test `.ts` and `.tsx` file under `frontend/src/shell/`**, so your two new shell files must use no raw hex colour, no `any`, and only `--shell-*` variables that `frontend/src/shell/theme/shell-tokens.css` defines; other families such as `--ui-*`, `--pos-text` and `--c6` are allowed), `frontend/src/features/assets-shared/assetsSharedCopy.test.ts`. `TopBar.test.tsx` must stay green because you do not touch the top bar. Show each of the three red tests failing for the stated reason (the component file is missing), build only the allowed files until they pass, and run the commands in section 12. **You make the red tests green and add no test the packet does not name.** If a test and the mockup disagree, stop and report; do not edit a test.

## 11. Allowed and forbidden files

**Allowed to create (only these, five files):**
- `frontend/src/shell/InvestmentsClassRows.tsx`
- `frontend/src/shell/AddDataMenuItems.tsx`
- `frontend/src/features/assets-shared/AssetConsentScreen.tsx`
- `frontend/src/features/assets-shared/AssetConsentScreen.props.ts` (the prop type, repo convention of `assets-shared`)
- `frontend/src/features/assets-shared/assetsShellCopy.ts` (exactly the NEW keys of section 4, nothing more)

Styling uses the repo's Tailwind class pattern with token variables, as `StatusChip.tsx` and `SidebarItem.tsx` do; **no new stylesheet, no CSS module.** **Allowed to edit: none.**

**Forbidden (read and import only):** `backend/**`; every other file under `frontend/src/shell/**` (in particular `layout/Sidebar.tsx`, `layout/SidebarItem.tsx`, `layout/SidebarGroup.tsx`, `layout/TopBar.tsx`, `nav/paths.ts`, `nav/AppLink.tsx`, `registry/**`, `routes/**`, `ShellRoot.tsx`, `theme/shell-tokens.css`, `scope/**`); `frontend/src/features/portfolio/**` (`PortfolioPage`, `InstrumentAllocation`, `portfolioCopy`: you may import `bucketColor` from `portfolioCopy.ts` for the dot colours, never edit it); `frontend/src/features/assets-shared/**` other than your three new files (`assetsSharedCopy.ts`, `useFeatureFlag.ts`, `SourceBadge`, `StatusChip`, `PriceSourceLine`, `ReturnsFootnote`, the fixtures and every red test); `frontend/src/features/gold/**` and `frontend/src/features/real-estate/**` (`goldCopy.ts` and `realEstateCopy.ts` are imported, never edited); `frontend/src/features/legal/**` (import `LEGAL_PATHS`, never edit); `frontend/src/features/profile-v2/**`; `frontend/src/lib/**` (`format.ts`, `featureFlags.ts`, `dataDates.ts`); `frontend/src/components/**`; `DataSourcesPage` and its test (A-X2); the red-test files and fixtures; `package.json` and lockfiles (no new dependency); every existing screen. A file you need outside the list is reported, not edited.

## 12. Commands

Only `bash Docs/orchestration/wave-fe-check.sh ag-gre-x1 test src/shell/InvestmentsClassRows.test.tsx src/shell/AddDataMenuItems.test.tsx src/features/assets-shared/AssetConsentScreen.test.tsx src/shell/Sidebar.assets.test.tsx src/shell/assetRoutes.test.tsx src/shell/guards.test.ts src/features/assets-shared/assetsSharedCopy.test.ts`, then `... ag-gre-x1 types`, `... ag-gre-x1 lint src/shell src/features/assets-shared`, and `... ag-gre-x1 build` at the end. **Do not pass the directory `src/features/assets-shared` to the test command**: it would also run `DataSourcesPage.test.tsx`, which is card A-X2's and stays red. No other command. They run in WSL on a mirror of your folder. You never run a git command that changes anything; read-only `git status`, `git diff`, `git log` are fine.

## 13. Report block

```
ANTIGRAVITY REPORT: A-X1
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Gold and Real Estate (Antigravity), card A-X1, sidebar rows, Investments rows, Add data menu items and the feature consent screen. Folder to open: C:\Users\Dell\ag-gre-x1. Branch: ag/gre-x1. This is a NEW folder and project, cut from batch/gre. Read, in order: 1. Docs/orchestration/ui-common-rules-antigravity.md  2. Docs/orchestration/wave-common-rules.md  3. Docs/orchestration/2026-12-10-gre-common-rules.md  4. this packet, top to bottom (Docs/orchestration/2026-12-10-gre-a-x1-packet.md), then the four red tests listed in section 10 and the fixture consent_state.json. Show the three tests for the missing components failing, build only the five allowed files in section 11 until they pass, run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13, and nothing else. Build only the three things named in section 3: InvestmentsClassRows, AddDataMenuItems, AssetConsentScreen. Build nothing for the sidebar (S1): it already exists. Do not build DataSourcesPage (card A-X2) and leave its test red. The mockup wins over every sentence in the packet, except where a red test and the mockup disagree: then stop and report. If a field, string or file is missing (every item marked MISSING), stop and report that item and finish the rest; do not invent it. Use only the strings of section 4, verbatim, through assetsShellCopy and the existing keys; any other string goes under strings flagged NEW and stays out of the code. The consent text lines come from notice.content, never hard-coded. Money is a decimal string end to end: never toFixed, Number or float arithmetic. No literal colours, sizes, radii or spacing: tokens only (the files under src/shell are scanned by guards.test.ts). Links in the two shell components are react-router Link, not AppLink. Do not edit any file outside section 11. Never run a git command that changes anything. Do not touch backend/**, the top bar, the sidebar or the Investments page.
```

## Appendix A. Reference markup (verbatim, light)

### S1 state 1

```html
<div id="mk-shared" class="mkroot"><div class="mockhead"><span class="id">S1</span><h3>Sidebar: before and after</h3></div><p class="mocknote">The two route files flip from placeholder to live. Nothing else in the sidebar changes.</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup S1</span></div><div class="inner" style="min-width:0;padding:14px;display:grid;grid-template-columns:1fr 1fr;gap:14px"><div><div class="hint" style="margin-bottom:6px">Before</div><div style="border:1px solid var(--line);border-radius:12px;overflow:hidden;display:grid"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside></div></div><div><div class="hint" style="margin-bottom:6px">After</div><div style="border:1px solid var(--line);border-radius:12px;overflow:hidden;display:grid"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span><span class="new">Live</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside></div></div></div></div><div class="mock-annot"><div><i>1</i><span>"Soon" badge and tooltip disappear on Gold and Real Estate. Equity, Debt and Others stay as they are.</span></div></div></div>
```

### S2 state 1

```html
<div id="mk-shared" class="mkroot"><div class="mockhead"><span class="id">S2</span><h3>Investments page: Gold and Real Estate rows go live</h3></div><p class="mocknote">The instrument allocation table already lists these as coming soon. They get numbers. Share is of tracked assets until other classes exist.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup S2</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Investments</h5><div class="sub">Family combined</div></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"></div></div><div class="panel"><h6>By instrument <span class="hint">share of tracked assets</span></h6><div class="donutwrap" style="align-items:flex-start"><div style="width:120px;height:120px;border-radius:50%;background:conic-gradient(#22C55E 0% 22.72272272272272%,#FBBF24 22.72272272272272% 27.227227227227225%,#2563EB 27.227227227227225% 100%);display:grid;place-items:center;flex:none"><div style="width:70px;height:70px;border-radius:50%;background:var(--bg)"></div></div><table class="mt" style="flex:1;min-width:420px"><thead><tr><th>Instrument</th><th style="text-align:right">Value</th><th style="text-align:right">Share</th><th style="text-align:right">Invested</th><th style="text-align:right">Gain</th><th style="text-align:right">XIRR</th></tr></thead><tbody>
  <tr><td><span class="dotk" style="background:#22C55E"></span><b>Mutual Funds</b></td><td style="text-align:right">₹2.00 Cr</td><td style="text-align:right">22.7%</td><td style="text-align:right">₹1.42 Cr</td><td style="text-align:right" class="pos">₹0.58 Cr</td><td style="text-align:right">14.8%</td></tr>
  <tr><td><span class="dotk" style="background:#FBBF24"></span><b>Gold</b> <span class="badge new">new</span></td><td style="text-align:right">₹0.40 Cr</td><td style="text-align:right">4.5%</td><td style="text-align:right">₹0.13 Cr</td><td style="text-align:right" class="pos">₹0.27 Cr</td><td style="text-align:right">20.7%</td></tr>
  <tr><td><span class="dotk" style="background:#2563EB"></span><b>Real Estate</b> <span class="hint">net of loans</span></td><td style="text-align:right">₹6.40 Cr</td><td style="text-align:right">72.7%</td><td style="text-align:right">₹3.10 Cr</td><td style="text-align:right" class="pos">₹3.30 Cr</td><td style="text-align:right"><span class="m">–</span></td></tr>
  <tr style="color:var(--faint)"><td>Direct Stocks, US Stocks, FDs and Bonds, Debt, Others</td><td colspan="5" style="text-align:right"><span class="badge o">Coming soon</span></td></tr></tbody></table></div><div class="hint" style="margin-top:6px">Example numbers: MF value and invested are placeholders; Gold and Real Estate are the PDFs'.</div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Real Estate XIRR shows "–" in v1 (the PDF uses CAGR and says an exact XIRR comes later with dated costs).</span></div><div><i>2</i><span>Rows link to the module pages. Placeholders keep their disabled look.</span></div><div><i>3</i><span>Share label question: Q7.</span></div></div></div>
```

### S4 state 1

```html
<div id="mk-shared" class="mkroot"><div class="mockhead"><span class="id">S4</span><h3>Add Data entry point</h3></div><p class="mocknote">Today "Add Data" starts a mutual fund statement import. After: one menu, three choices, one disabled.</p><div class="mock "><div class="chrome"><i></i><i></i><i></i><span>Mockup S4</span></div><div class="inner" style="zoom: 0.945283;"><div class="app"><aside class="side"><div class="logo"><span class="brandmark" role="img" aria-label="Unifolio"></span></div>
  <div class="nv back"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 6l-6 6 6 6"></path></svg><span>Back</span></div>
  <div class="nv" style="color:var(--text);font-weight:700"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Investments</span></div>
  <div class="nv on "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z"></path><path d="M3 13l9 5 9-5"></path></svg><span>Mutual Funds</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"></path></svg><span>Equity</span><span class="soon">Soon</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v18M5 7h14"></path><path d="M5 7l-3 7a3 3 0 006 0zM19 7l-3 7a3 3 0 006 0z"></path></svg><span>Debt</span><span class="soon">Soon</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Gold</span></div><div class="nv  "><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Real Estate</span></div><div class="nv  dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><circle cx="12" cy="12" r="4"></circle></svg><span>Others</span><span class="soon">Soon</span></div>
  <div style="flex:1"></div><hr><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="4"></circle><path d="M4 21c0-4 4-6 8-6s8 2 8 6"></path></svg><span>Profile</span></div><div class="nv"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"></circle><path d="M9.5 9a2.5 2.5 0 115 0c0 2-2.5 2-2.5 4M12 17h.01"></path></svg><span>Help</span></div></aside><div class="main"><div class="topbar"><span class="ask"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>Ask Mira</span><span class="sp"></span><span class="mb sm"><svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14"></path></svg> Add data</span><span class="sel">Family combined ▾</span><span class="ico"><svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 14A8 8 0 0110 4a8 8 0 1010 10z"></path></svg></span></div><div class="bar"><div><h5>Home</h5></div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="seg"><span class="on">Family combined</span><span>Per member</span></span><span class="mb">+ Add Data ▾</span></div></div><div style="display:flex;justify-content:flex-end"><div class="panel" style="width:300px;box-shadow:0 8px 24px rgba(0,0,0,.12)"><div class="nv" style="color:var(--text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 16V4M7 9l5-5 5 5M4 20h16"></path></svg><span>Mutual fund statement</span></div><div class="nv" style="color:var(--text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="9" r="6"></circle><path d="M15 9.5a6 6 0 11-5.5 8"></path></svg><span>Add gold</span></div><div class="nv" style="color:var(--text)"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="18" rx="1"></rect><path d="M9 7h2M13 7h2M9 11h2M13 11h2M10 21v-4h4v4"></path></svg><span>Add property</span></div><div class="nv dis"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h8l4 4v14H6z"></path><path d="M14 3v4h4"></path></svg><span>Demat statement</span><span class="soon">Soon</span></div></div></div></div></div></div></div><div class="mock-annot"><div><i>1</i><span>Existing <code>/import</code> route is untouched. The menu items route to <code>/import</code>, <code>/portfolio/gold/add</code>, <code>/portfolio/real-estate/add</code>.</span></div><div><i>2</i><span>Per-member pages pass <code>?member=</code> so the right owner is preselected (Q18).</span></div></div></div>
```

### W4 state 1

```html
<div id="mk-w" class="mkroot"><div class="mockhead"><span class="id">W4</span><h3>First time: a separate consent for gold and property data</h3></div><p class="mocknote">Asked once, the first time the user adds gold or property. It is separate from the sign-up terms, can be withdrawn in Profile, and the Privacy Policy wording is updated alongside (owner decision, 10 Dec).</p><div class="mock narrow"><div class="chrome"><i></i><i></i><i></i><span>Mockup W4</span></div><div class="inner" style="padding:22px;max-width:780px;margin:0 auto"><h5 style="font:700 22px var(--font-head);color:var(--text);margin:0 0 6px">Before you add gold or property</h5><div class="hint" style="margin-bottom:14px">These details are private to your family. We need your separate consent to keep them.</div>
  <div class="panel"><h6>What we keep</h6><div class="kv">Gold<b>type, weight, purity, purchase details, where it is kept</b></div><div class="kv">Property<b>type, PIN and locality, purchase, value, rent, loans, co-owners’ relation</b></div><div class="kv">Not kept<b>street address, tenant names, documents</b></div></div>
  <div class="panel" style="margin-top:12px"><h6>Why and who sees it</h6><div class="kv">Why<b>to value your gold and property, show returns and send reminders</b></div><div class="kv">Who sees it<b>you and members of your family account</b></div><div class="kv">Never<b>sold, or used for advertising</b></div><div class="kv">Withdraw<b>any time in Profile; we then delete it</b></div></div>
  <div class="field" style="margin-top:14px"><label><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"></path></svg> I agree that Unifolio may keep my gold and property details for this purpose. <u>Privacy Policy</u></label></div><div style="display:flex;justify-content:space-between;margin-top:16px"><span class="mb">Not now</span><span class="mb g">Agree and continue</span></div></div></div><div class="mock-annot"><div><i>1</i><span>Published from the admin site like the Vault consent; a new consent purpose. The Add button stays disabled until agreed. <b>New wording, needs owner approval before any packet.</b></span></div><div><i>2</i><span>Every gold and property route answers 403 until this consent exists (<code>get_data_user</code>). Counsel to confirm the DPDP notice and how children’s gold is handled; the flow stays closed for minors until then.</span></div><div><i>3</i><span>Locker contents never appear in notifications, email digests or the PDF export by default.</span></div></div></div>
```
