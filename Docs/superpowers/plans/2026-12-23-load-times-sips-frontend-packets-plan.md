# Load Times and Stopped SIPs: Front-End Packets Plan (Antigravity)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans, with the `model-orchestration` skill. Read `2026-12-23-load-times-sips-master-plan.md` first. Antigravity never reads this file or the artifact: it receives one packet at a time, cut from here by `lt-packets/cut.py`. Steps use `- [ ]` checkboxes.

**Goal:** The screens load faster and look exactly as they do today, and the few visible changes look exactly like the pictures the owner approved.

**Architecture:** F1 and F2 change when things load, not how they look. F3 adds one admin page made only of existing admin parts. F4 and F5 change a handful of rows on the SIP card and in the PDF.

**Tech Stack:** React, TypeScript, Vite, Vitest and Testing Library, Tailwind with `--ui-*` tokens; admin CSS (`ufa-*`).

**Spec:** `Docs/orchestration/2026-11-17-batch-a4-load-times-investigation-report.html` (v7): Load times LT-3, 5, 8, 9, 10, 11, 12; Stopped SIPs SP-4, SP-5 and section 10.

## Global Constraints

- **Paths** are under `frontend/src/` unless they start with `frontend/` or `Docs/`. Also follow `Docs/orchestration/ui-common-rules-antigravity.md`.
- **The picture and the markup in this packet win.** Build the given structure and classes as they are: position, size, spacing, weight, colour, wording and order. If a sentence and the markup disagree, or something is not covered, stop and ask. Do not improve the design.
- **What the packet does not name must not change:** no moved element, no changed word, no new skeleton, no new helper text, button or tooltip.
- **Values in pictures are samples.** Every number, name and date on screen comes from data.
- **Colours** only through existing tokens, right in light and dark. Desktop and laptop only; the phone design is not touched.
- **A missing new field never crashes:** an older reply without it shows what is shown today, or leaves the row out.
- **Tests first,** with the names and checks given; show that each fails for the stated reason. No new dependency, no files beyond the list, no git commands.
- **Money and percentages are not added up in the browser.** They arrive as text and are formatted by the existing functions.
- **Report:** one code block, 10 lines at most: files changed, tests run with counts, anything different from the packet, open questions.

## Review Focus

1. Two people sign in one after the other in one tab: the second is asked for Gold consent (F1).
2. A deploy happens while a tab is open: the next click loads the new version, not an empty page (F2).
3. An older server without `member_totals` or `expected`: the page works (F1, F4).
4. Retry on a failed analytics card starts a fresh ten minutes; two people's waits do not mix (F1).
5. A fund that is not "Direct Plan - Growth" keeps its full name in the PDF (F5).

## How Claude makes and checks a packet

- [ ] **Step 1:** `python Docs/orchestration/lt-packets/cut.py F<n> --lane "C:\Users\Dell\ag-lt-<n>" --branch ag/lt-f<n> --copy`. The packet holds the constraints above, the task word for word, the reference code and the picture paths. Commit it in the lane and `ls` it there before giving the owner the prompt (worker, folder, branch, new or reused, packet path).
- [ ] **Step 2:** On the report: `git diff --stat`, then `wave-fe-check.sh ag-lt-<n> test <paths>`, `types`, `lint`.
- [ ] **Step 3: Looks the same.** *Unchanged screens (F1, F2):* the same page of today's build and of the lane, light and dark, 1440 × 900, same data; the pictures must be equal, up to 0.1% of pixels for text smoothing. *New looks (F3, F4, F5):* compared with the approved picture as each packet says. Claude opens each pair of pictures once.
- [ ] **Step 4:** Differences go back as one list. Two rounds at most, then Claude fixes the rest.
- [ ] **Step 5:** Claude commits one commit per fix, with the message given, and adds one line to `delegation-log.md`.

---

## Packet F1: Ask less, draw less (LT-5, LT-9, LT-10, LT-11)

**Files:** Modify `features/portfolio/PortfolioPage.tsx` and its types, `features/explore/ExploreFundPage.tsx`, `features/mutual-funds/data/analyticsStore.ts`, `features/assets-shared/ConsentGate.tsx`. Tests beside each file.

**Attach:** Docs/orchestration/lt-reference/patch_fe.py

The attached script is a quick trial. Use it to see the places; its shortcuts are not good enough (it mixes up people in LT-10).

### LT-5: one call for the family card

Today the page asks for one summary per member. `GET /household/aggregate/portfolio-summary` will carry `"member_totals": [{ "id": "…", "value": "11001573.00" }]`, or `null`.

- [ ] **Tests**
```ts
it("family view: asks for the summary once and never per member")        // 6 members: 1 call, 0 with viewMode "member"
it("one member's view: loads the family summary once for the card")
it("shows the same names, order, values and shares as before")           // same expectations as today's test of the card
it("leaves out a member the reply does not list")
it("older reply without member_totals: page works, card is not shown")
it("failed summary: the card shows its Retry as today")
it("fewer than two members: no extra call, no card")
```
- [ ] **Change:** the `family` section reads `member_totals` of the family summary. In the family view that is the summary the page already loads. The names come from `members`. Card markup unchanged.

### LT-9: hidden tabs wait until they are opened

- [ ] **Tests**
```ts
it("opens on Overview without asking for holdings, allocation or performance data")
it("asks once when Portfolio is opened, and not again after leaving and coming back")
it("keeps what was chosen in a tab after leaving and coming back")
it("a link straight to Performance draws Performance")
it("the calculator tile opens Performance and puts the focus on ex-calc-heading")
it("every tab still has its panel, with the same id and aria link")
```
- [ ] **Change:** remember the opened tabs, starting with the first one shown. The content of `portfolio` and of both `performance` cases is drawn only once its tab has been opened, and then stays. Tabs that already wait (`news`, `risk`, …) stay as they are. The panel elements always exist. A new fund (`schemeId` changes) starts afresh. The focus effect also has to work when the heading appears later than the click.

### LT-10: ask less often, and stop at some point

- [ ] **Tests** (fake timers)
```ts
it("waits 3, 3, 5, 10 and then 15 seconds between questions")
it("asks nothing while the browser tab is hidden, and at once when it is visible again")
it("after 10 minutes unfinished sections count as failed and asking stops")     // finished sections keep their data
it("Retry starts a new 10 minutes, at 3 seconds")
it("a new import starts at 3 seconds again")
it("waits are kept per person and scope")                                       // same scope, other token
it("leaving the page stops the questions")
```
- [ ] **Change:** `WAITS_MS = [3000, 3000, 5000, 10000]`, then `15000`; `GIVE_UP_MS = 600000`. The number of questions asked and the start time live in the `CacheEntry`. Hidden time does not count towards the ten minutes. Giving up sets `failed_at` on every section that is not settled and `recomputing: false`: the failed card, its text and Retry exist already. One `visibilitychange` listener for the whole store.

### LT-11: ask for consent once per sign-in

- [ ] **Tests**
```ts
it("second visit to Gold or Real Estate draws the page at once, without /assets/consent")
it("another person signing in is asked again")
it("signing out forgets the answer")
it("asks again when a page reply says asset_consent_required")                  // 403 with that code
it("a refusal or an error is never remembered")
```
- [ ] **Change:** after `accepted: true`, keep the token it belongs to in a variable, in memory only. `ConsentGate` draws its children at once when that token equals `getToken()`. Not in local storage, not in session storage. The server still checks consent on every request.

- [ ] **Done:** tests, `types` and `lint` pass. Commits by Claude: `LT-5: …`, `LT-9: …`, `LT-10: …`, `LT-11: …`.

---

## Packet F2: A smaller first load (LT-8)

**Files:** Modify `main.tsx`, `App.tsx`, `features/auth/AuthShowcasePanel.tsx`. Replace `frontend/public/brand/unifolio-logo-light.png`, `unifolio-logo-dark.png`, `unifolio-ring.png`, `unifolio-ring-dark.png`. Add `assets/auth-illustration-bg.webp`; delete `assets/auth-illustration-bg.png` if nothing else uses it. Create `lib/reloadOnce.ts`, `frontend/scripts/check-main-size.mjs`. Tests beside the files.

**Attach:** Docs/orchestration/lt-reference/lab/h_split.py

- [ ] **Tests**
```ts
it("draws each print address: /print/report, /print/document, /print/analytics")   // and each still sets its ready sign
it("draws the phone app at 767 px and the desktop app at 768 px")
it("has both logos in the page, in light and in dark")
it("reloads once when a piece of the app is missing")        // [review] vite:preloadError → location.reload called once
it("does not reload again and again")                        // second failure within a minute: no reload, error page as today
```
- [ ] **Code split:** `PrintAnalyticsView`, `PrintReport`, `DocumentPrint` (`main.tsx`), `MobileRoot` and `MobileLandingPage` (`App.tsx`) become `lazy(() => import(…))`, inside `Suspense` with `fallback={null}` for print and the fallback `App.tsx` already uses for the phone app. Nothing else becomes lazy.
- [ ] **After a deploy:** `reloadOnce()` listens for `vite:preloadError`, notes the time in `sessionStorage` and reloads the page once. This is needed because the old file names are gone after a deploy.
- [ ] **Pictures:** copy the ready files from `Docs/orchestration/lt-reference/img/` over the old ones, same names. **Both the light and the dark logo stay,** and both load at the start as today. Do not create or convert images. `AuthShowcasePanel.tsx` uses the `.webp`; size and position unchanged.
- [ ] **Size check:** `node frontend/scripts/check-main-size.mjs` after `npm run build` fails when the main script is 700 KB or more. Run it in the lane's `build` step.
- [ ] **Look:** login page, sidebar and header, light and dark, equal to today's pictures; logos also at 200% zoom.
- [ ] **Done:** commit by Claude `LT-8: smaller first load`, in three commits (code split with reload, logos, login picture), because each is judged separately.

---

## Packet F3: The admin page "Page speed" (LT-12)

**Files:** Create `admin/features/speed/PageSpeedPage.tsx`, `speedApi.ts`, `speedCopy.ts`, `fixtures.ts`, `PageSpeedPage.test.tsx`. Modify `admin/lib/adminNav.ts`, `admin/shell/AdminSidebar.tsx`, `admin/AdminApp.tsx`.

**Attach:** Docs/orchestration/lt-reference/PageSpeedPage.prototype.tsx, Docs/orchestration/lt-reference/pictures/lt12-page-speed-light.png, Docs/orchestration/lt-reference/pictures/lt12-page-speed-dark.png

**The pictures were taken from the attached prototype.** Keep its elements, classes, inline styles and order exactly. Only the invented rows are replaced by data. No new CSS file.

**Data:** `GET /admin/api/page-speed?week=this|last|4` through `adminFetch("/page-speed?week=…")`:

```ts
export interface PageSpeedData {
  week: "this" | "last" | "4"; from: string; to: string;
  slow_parts: number; total_parts: number; slow_requests: number; total_requests: number;
  slowest: { part: string; average_ms: number } | null;
  rows: { key: string; page: string; part: string; average_ms: number; max_ms: number; slow: number; count: number; previous_average_ms: number | null }[];
}
```
Rows arrive sorted. Do not sort them again.

| Place | Text | From data |
|---|---|---|
| Sidebar, directly above "System" | Page speed | |
| Heading / line under it | Page speed / How long each part of the app took on our server, slowest first. | |
| Switch, right of the heading | This week · Last week · Last 4 weeks | "This week" is chosen at first |
| Tile 1 | Slow parts, `{slow_parts} of {total_parts}`, note `{from} to {to}` | note as "21 to 27 Dec 2026"; other month "30 Nov to 27 Dec 2026"; other year "28 Dec 2026 to 3 Jan 2027" |
| Tile 2 | Slowest part, `{slowest.part}`, note `{time} on average` | |
| Tile 3 | Slow requests, `{slow_requests} of {total_requests}`, note `{share}% of all requests` | thousands with comma, Indian style; share with one decimal |
| Table heads | Page · Part · Average · Slowest · Slow · Average, week before | |
| Cell "Slow" | `{slow} of {count}` | |
| Line under the table | Slow means: a page part over 2 s, a statement over 20 s, an analytics rebuild over 30 s, a PDF over 1 min. | |
| Nothing recorded | Nothing recorded for this week yet. | table's `empty`; the three tiles are left out |

**Times:** under 60 seconds one decimal, "14.2 s"; from 60 seconds "1 min 52 s", and "2 min" when there are no seconds left. 59,960 ms is "1 min", not "60.0 s". A missing week before is "—".

**Colours:** tile 1 `warn` if `slow_parts > 0`, else `neutral`. Tile 2 `neg` if that part has `slow > 0`, else `neutral`. Tile 3 `neutral`. The "Slowest" cell is always weight 600, and `var(--neg-text)` when `slow > 0`.

**Sidebar and route:** `{ id: "speed", label: "Page speed", route: "/admin/speed", icon: "Gauge", permission: "system.view" }` before `system`. Icon in `AdminSidebar.tsx`, key `speed`: `<path d="M4 18a8 8 0 1 1 16 0" />` and `<path d="M12 18l4-6" />`. Route `speed` before `system`.

- [ ] **Tests**
```ts
it("shows the approved picture's values from the fixture")      // fixture = the frozen payload that gives exactly the 7 rows and 3 tiles of the prototype
it.each([[900,"0.9 s"],[14200,"14.2 s"],[59960,"1 min"],[60000,"1 min"],[112000,"1 min 52 s"],[211000,"3 min 31 s"]])("time %d is %s")
it("asks again for Last week and Last 4 weeks, and ignores a late reply for the earlier choice")
it("an empty week shows the sentence and no tiles")
it("a failed load shows the same Banner as the System page")
it("the red colour is only on rows with slow parts")
it("the menu entry is above System and hidden without system.view")
```
- [ ] **Look (Claude):** add `speed` to `frontend/fidelity/cases/admin.tsx` with the fixture; capture light and dark at 1440 × 900. Every text of the picture is there; every element is within 2 px in position and size, with the same font size, weight and colour.
- [ ] **Done:** commit by Claude `LT-12: Page speed page in the admin panel`.

---

## Packet F4: Stopped SIPs on the card and in the PDF (SP-4, SP-5)

**Files:** Modify `features/mutual-funds/types.ts` (`SipMonthlyRow.expected?: boolean`), `features/mutual-funds/overview/SipTimeline.tsx`, `print/groups/overview/SipsPrintTable.tsx`. Tests beside them.

Everything on the card that is not listed here stays: heading, "Next" and "Monthly SIP total" chips, the three tabs, the month arrows, logos, row height, search.

**1. Tab "This Month", a row with `expected: true`.** The amount gets the same wrapper as a Stopped row has, and a neutral chip of the same size:

```tsx
<div className="flex items-center gap-3">
  <span className="text-sm font-semibold text-[var(--ui-text)]">{formatRupees(row.amount)}</span>
  <span className="rounded-md bg-[var(--ui-elevated)] px-2 py-0.5 text-xs font-medium text-[var(--ui-text-muted)]">Expected</span>
</div>
```
A row without `expected`, or with `false`, keeps today's markup exactly.

```
[logo] ELSS Tax Saver Fund                         ₹3,300  [Expected]
       Asha · 10 Dec 2026
```
**2. Tab "This Month", no rows:** `<p className="text-sm text-[var(--ui-text-muted)]">No SIPs this month.</p>`, the same style as "No stopped SIPs." Only when the reply has arrived and is empty, not while loading.

**3. Tab "Stopped":** the line under the fund name becomes `{row.household_member_name} · Last paid {formatDate(row.sip_date)}`, same classes. Newest `sip_date` first; equal dates keep the order received. Amount and the "Stopped" chip stay.

```
[logo] Nifty 50 Index Fund                         ₹5,000  [Stopped]
       Asha · Last paid 05 Aug 2026
```
**4. PDF, Stopped table:** the last column is headed `Last paid` and shows `formatDate(row.sip_date)`. Widths and classes unchanged. The Active table keeps "Next due".

- [ ] **Tests**
```ts
it("shows Expected only on rows marked expected")
it("shows a row without the field as today")                    // older reply
it("shows 'No SIPs this month.' for an empty month, not while loading or after an error")
it("Stopped row reads 'Asha · Last paid 05 Aug 2026'")
it("Stopped rows are sorted by last payment, newest first")
it("PDF: Stopped table has Last paid with the payment date, Active table still has Next due")
it("search still finds a fund in all three tabs")
```
- [ ] **Look (Claude):** add the three states to `frontend/fidelity/cases/overview.tsx`, light and dark. Compare with the drawings in SP-4 and SP-5 of the artifact (content and order) and with today's Stopped row (height, chip size and text sizes must be equal).
- [ ] **Done:** commits by Claude `SP-4: …`, `SP-5: …`.

---

## Packet F5: A smaller PDF with simpler lists (LT-3)

**Files:** Modify, print version only (`if (printMode)`): `features/mutual-funds/overlap/CommonHoldings.tsx`, `features/mutual-funds/holdings/AllStocksTable.tsx`, `features/mutual-funds/holdings/TopHoldingsByFund.tsx`, `features/mutual-funds/overlap/TopPairs.tsx`. Replace `print/logos/ring.png`; resize `print/logos/logo-transparent.png`. Create `print/shortFundName.ts`. Tests beside the files, `print/groups/overlap/overlap.print.test.tsx`, `print/logos/logos.test.ts`.

**Attach:** Docs/orchestration/lt-reference/patch_fe.py, Docs/orchestration/lt-reference/pictures/lt3-common-holdings-after.png, Docs/orchestration/lt-reference/pictures/lt3-all-stocks-after.png

**The two pictures were printed from the "LT-3 part B" code in the attached script.** Use its elements and classes exactly. **The screen version of all four lists does not change.**

**Names:** `shortFundName(name: string): string` removes only the ending " - Direct Plan - Growth" (any case, one or more spaces around the dashes, also "Growth Option" and "Growth Plan"). Every other name comes back unchanged. Under each of the four lists, only when at least one name was shortened: `<p className="text-xs text-[var(--ui-text-muted)]">All funds are Direct Plan - Growth unless another plan is named.</p>`

**1. Common Holdings:** table and rows as in the script. One line per stock (`#`, name, `{n} funds`, exposure with two decimals), under it all funds as running text: `{name} {pct}%` joined by " · ".

**2. All Stocks:** the stock's row stays. Its detail row becomes one row of running text: `{name} {x}% of fund, {y}% of portfolio` and `, {age}` when there is one, joined by " · ".

**3. Top Holdings by Fund:** heading and the "in these … names" line stay. The boxes with bars become a table:

```tsx
<table aria-label={`${fund.name} top holdings`} className="w-full table-fixed text-left text-xs">
  <tbody>{holdings.stocks.map(stock => <tr key={stock.key} data-testid={`top-row-${stock.rank}`} className="border-b border-[var(--ui-divider)]">
    <td className="w-8 py-2 align-top text-[var(--ui-text-muted)]">{stock.rank}</td>
    <td className="py-2 align-top font-medium text-[var(--ui-text)]">{stock.name}</td>
    <td className="w-24 py-2 text-right align-top font-medium text-[var(--ui-text)]">{formatPercent(stock.weight, { digits: 2 })}</td>
  </tr>)}</tbody>
</table>
```
**4. Top Overlapping Fund Pairs:** already a table. Only the names are shortened, and `py-3` becomes `py-2`.

**Page breaks:** a stock and its funds stay on one page. Two rows that belong together go into their own `<tbody style={{ breakInside: "avoid" }}>`; the picture's lines and spacing stay.

**Logos:** `ring.png` is copied from `Docs/orchestration/lt-reference/img/ring.png` (400 × 400). Claude puts the resized `logo-transparent.png` (1,000 px wide) into the lane; do not create images.

- [ ] **Tests**
```ts
it("common holdings: every fund and percentage of the data is in the text")          // compare with the payload, 3 stocks × 4 funds
it("all stocks: every fund with share of fund, share of portfolio and age")
it("top holdings: rank, name and weight of all ten stocks, no bar")
it("pairs: same numbers as before, short names")
it.each([["Axis Bluechip Fund - Direct Plan - Growth","Axis Bluechip Fund"],["Axis Bluechip Fund - Regular Plan - Growth","Axis Bluechip Fund - Regular Plan - Growth"],["ABC Fund - Direct Plan - IDCW","ABC Fund - Direct Plan - IDCW"]])("shortFundName")
it("two funds that differ only in plan stay different")
it("the line about Direct Plan is there only when a name was shortened")
it("the screen version is unchanged")                                                 // existing screen tests untouched
it("no image in print/logos is larger than 1,000 px or 400 KB")
```
- [ ] **Look (Claude):** print the four sections and one full report. Lists 1 and 2 against the pictures; the other sections with `backend/scripts/export_look_gate.py`, limit 0.05% of pixels, cover and document pages included. Compare the text of the old and the new PDF: every fund, stock and percentage is still there.
- [ ] **The owner sees lists 3 and 4 as pages before the merge** (promised in the artifact). Send the two pictures and wait for the yes.
- [ ] **Done:** commits by Claude `LT-3: smaller logos in the PDF`, `LT-3: simpler long lists in the PDF`.

---

## Approved wording (nothing else is new)

"Page speed" and the texts in F3's table · "Last paid 05 Aug 2026" · "Expected" · "No SIPs this month." · "Last paid" (PDF column) · "All funds are Direct Plan - Growth unless another plan is named." · the export sentence with "can take up to a minute" (Claude, Task M-6, only once staging shows it is true).
