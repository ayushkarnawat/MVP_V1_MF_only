# Antigravity packet X4-24: News tab: fund updates, six filter chips, official items marked (S19)

**READY** (8 Dec 2026). Cut from `batch/x4` at `98d5af7f` or later. The red tests are merged there (H4-RT4: commit `acd0ec71`, merge `98d5af7f`), the copy object `exploreNewsCopy` exists with an exact-match test, and the owner approved every NEW string on 8 Dec. Backend merged: H4-12 (`GET /explore/funds/{scheme_id}/updates?kind=`, migration 0082). **This card builds the News card and its mount.** The News tab is `ready: false` in `fundTabs.ts` until Claude flips it at integration, so in the live app the card shows only then; the mount test switches every tab on inside its own harness (`vi.mock("./fundTabs")`). No other card is a send condition. Two decisions of the packet writer are flagged for Claude under "Open points" in section 6.

## Header
- Worker: Antigravity. Open this folder: `C:\Users\Dell\ag-explore-x4-news`. Branch: `ag/x4-news`. New folder and project. Cut from `batch/x4`.

## 1. Status and parent
Plan card X4-24 (`Docs/superpowers/plans/2026-12-07-explore-x4-research-depth-plan.md`, "Antigravity packet cards"), test id prefix `ex-news-`. Backend merged on `batch/x4`: H4-12 `GET /explore/funds/{scheme_id}/updates` with an optional `kind` (`backend/app/services/explore/fund_updates.py`: our own updates and stored news, the last 12 months, the headline text written by the backend, never by the front end). Foundation (merged, read-only): types `FundUpdates`, `UpdateItem`, `UpdateKindCounts`, `UpdateFilterKind`, `UpdateNewsKind`, `FundUpdatesUnavailable`, schema `fundUpdatesSchema`, api `getFundUpdates(schemeId, kind?, signal?)`, fixture `fixtures/updates.json` (byte copy of the backend golden). Test specification: handoff H4-RT4 (`Docs/orchestration/2026-12-08-explore-h4-rt4-news-score-tests-handoff.md`, "X4-24 news", N1 to N13); if this packet and a test disagree, the test wins and you report it. **Out of this card:** AMC notices and addenda (the owner decided on 8 Dec that they come later as a hand-entered list, so nothing here names them), a "Cost" chip, an "Other" chip, the Simple/Detailed switch the drawing shows in the tab bar (the shell and the tab bar are not this card's), the tab bar itself, and flipping the tab's `ready` flag.

## 2. Reference and "the mockup wins"
The mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report.

| Set | State | File | Picture | Tree |
|---|---|---|---|---|
| S19 | 1 | `Docs/orchestration/explore-mockups/S19/01-news-tab-fund-updates.html` | `Docs/orchestration/explore-mockups/S19/01-news-tab-fund-updates.png` | `Docs/orchestration/explore-mockups/S19/01-news-tab-fund-updates.tree.json` |

The `.png` and `.tree.json` files are git-ignored: Claude copies them into your folder before sending this packet, so you can open them beside the markup.

Route: a card inside the News tab of `/explore/funds/:schemeId` (panel `#ex-fund-panel-news` of `ExploreFundPage.tsx`); no route of its own. Themes: the mockups are light; dark is correct when every colour is a live token with a dark value.

The mockup drawings include the app shell (sidebar, top bar). **The shell is the existing one and is not rebuilt.** Ignore the strings Home, Portfolio, Explore, Liabilities, Planning, Profile, Help & Support, Ask Mira, + Add data, Family Combined and the theme toggle in every list below; they are shell context.

## 3. What the user sees, top to bottom (generated from the mockup)

Build ONLY these regions of S19 state 1, everything under the tab bar:

| Part | Taken from | How |
|---|---|---|
| Filter row | S19: the first `div` under the tab bar (`display:flex; gap:6px; margin-bottom:8px`) holding six `span.m-pill` (the first has `.on`) | `UpdateFilters`: one group of six toggle buttons in the order All, Manager change, Strategy, Portfolio, Regulatory, Flows. The pressed one looks like `.m-pill.on` (ink fill, page-coloured text); the others like `.m-pill` (white pill, border, muted text) |
| Item card | S19: each `div.m-card` after the filter row | one card per update, in the API's order: first line `div` (flex, gap 6px) with the kind chip `span.m-fchip` and, only for an official item, a second grey chip `span.m-fchip` (grey background, muted text); then the headline `b`; then the note line `p.m-note` |
| Kind chip | S19: `span.m-fchip` ("MANAGER CHANGE", "PORTFOLIO", "REGULATORY") | the item's kind word from `kindLabels[kind]`; the drawing's capitals are a style (`text-transform: uppercase`), the copy is sentence case |
| Official chip | S19: the grey `span.m-fchip` "OFFICIAL" | the word `official`, shown only when `official` is true |
| Meta line | S19: `p.m-note` "AMC notice · 18 Nov 2026 · Read →" | the source and date (`meta`), and, only when the item has a link, the `Read →` link on the same line |

Item kinds in the answer are `manager_change`, `strategy`, `portfolio`, `regulatory`, `flows` and `other`. **`other` has no chip** (owner, 8 Dec): an `other` item shows under All only, with the kind chip "Other".

Each item is one of two origins, from `origin`:

- `news`: a story with a source and a link. Meta line: the source (`source_label`) and the date. The link `Read →` points at `url`, opens in a new tab and is named with the headline (section 5).
- `unifolio`: an update we generate from our own data (a manager change, a cost change, a new month of holdings, a big portfolio move). Meta line: the supplied `source_label` and `occurred_on`. **No link** (`url` is null).

The headline is printed **exactly as the API sends it**: no added word, no rewrite, no shortening (the backend writes it from fixed templates, and the owner approved the wording with H4-12). The sample headlines in the drawing ("Fund adds three new auto stocks and trims IT in October") and the sources "AMC notice" and "Addendum" are illustrative: they come from the API or are not built.

Filtering is a **new request** (`kind`), never a client-side filter. A chip whose kind has a count of 0 is disabled (section 5). With no updates at all in the last 12 months the section shows one sentence and no chips. With a filter that matches nothing it shows one sentence and keeps the chips.

**Not built, render nothing for:** the Simple/Detailed switch and the tab bar of the drawing, the shell, a chip named Cost or Other, counts printed on the chips, AMC notices and addenda, any score or rank (the card must not contain the words "score" or "rank"), a "Show more" control, a refresh button.

### S19 state 1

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
All
Manager change
Strategy
Portfolio
Regulatory
Flows
MANAGER CHANGE
OFFICIAL
Meridian Mutual Fund appoints a co-fund manager for Meridian Flexi Cap Fund
AMC notice · 18 Nov 2026 · Read →
PORTFOLIO
Fund adds three new auto stocks and trims IT in October
Unifolio data from the monthly disclosure · 10 Nov 2026
REGULATORY
OFFICIAL
Change in exit load structure effective 1 Dec 2026
Addendum · 05 Nov 2026 · Read →
1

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
span.m-tp.on |
span.m-tp |
span.m-seg |
span.on |
span |
div | display:flex; gap:6px; margin-bottom:8px
span.m-pill.on |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
span.m-pill |
div.m-card |
div | display:flex; gap:6px; margin-bottom:4px
span.m-fchip |
span.m-fchip | background:var(--a-card); color:var(--a-mut)
b | font-size:11px
p.m-note |
div.m-card |
div | display:flex; gap:6px; margin-bottom:4px
span.m-fchip |
b | font-size:11px
p.m-note |
div.m-card |
div | display:flex; gap:6px; margin-bottom:4px
span.m-fchip |
span.m-fchip | background:var(--a-card); color:var(--a-mut)
b | font-size:11px
p.m-note |
i.mn |

Notes:
1. Items of two kinds: ones we generate from our own data (portfolio change, manager change, expense ratio change) and ones taken from official fund house notices. Only the first kind can be built from what the app holds today; the notice feed and any outside news are new (Q20).
```

## 4. Every string, verbatim

All strings by key in `exploreCopy.ts` (read-only for you). **The strings come from the exported object `exploreNewsCopy` at the end of `exploreCopy.ts` (not a namespace of `exploreCopy`), merged by H4-RT4 with an exact-match test; read the file for the exact text. Never type a string literal into a component.** The only literal allowed is the dash `—` where a rule below says so (a symbol, not copy).

**Mockup strings, all in `exploreNewsCopy`:** `filtersLabel` is NEW (below); `chips.all` "All", `chips.manager_change` "Manager change", `chips.strategy` "Strategy", `chips.portfolio` "Portfolio", `chips.regulatory` "Regulatory", `chips.flows` "Flows" (S19 pills, in this order; `Object.keys(copy.chips)` is the order the tests check); `kindLabels.*` (the kind chip: the drawing's "MANAGER CHANGE", "PORTFOLIO", "REGULATORY" in sentence case; `Flows`, `Strategy` likewise); `official` "Official" (the drawing's "OFFICIAL"); `meta` "{source} · {date}" (the drawing's "AMC notice · 18 Nov 2026"; `{source}` is the item's `source_label`, `{date}` is `formatDate(occurred_on)` from `@/lib/format`); `read` "Read →".

**NEW strings, owner-approved 8 Dec (all exist in `exploreNewsCopy`; no drawing contains them):** `filtersLabel` "Filter updates" (the group's accessible name, never drawn); `kindLabels.other` "Other"; `readName` "Read “{headline}” at the source" (the link's accessible name, never drawn); `filteredEmpty` "No {kind} updates in the last 12 months." (`{kind}` is `kindLabels[kind]`); `noUpdates` "No news or updates for this fund in the last 12 months."

**Existing keys reused:** `exploreCopy.tabs.news` "News" (only as the `label` of the loading and error states, so the shared text reads "Loading News" and "Couldn't load News."). The Retry button and the error wording come from the shared `SectionState`.

**NEW key requests: none.** If you need a string that has no key, leave it out and list it under "strings flagged NEW" in your report. The separator between the meta and the `Read →` link in the drawing (" · ") has no key: do not type it; see Open point 3 in section 6.

Dates are `formatDate` (`@/lib/format`, `04 Nov 2026` style with a two-digit day). Numbers, names, sources and headlines come from the API, never from copy.

## 5. DOM, test ids, buttons, roles

Files (under `frontend/src/features/explore/`): `components/UpdatesList.tsx` (named export `UpdatesList`, props exactly `UpdatesListProps` from the read-only `UpdatesList.props.ts`: `{ schemeId: string }`) and `components/UpdateFilters.tsx` (named export `UpdateFilters`, props exactly `UpdateFiltersProps` from the read-only `UpdateFilters.props.ts`: `{ counts: UpdateKindCounts; value: UpdateFilterKind | null; onChange: (kind: UpdateFilterKind | null) => void }`). For the loading and error states use the shared `SectionState` from `@/features/individual-fund/components/SectionState` (import only).

**`UpdatesList` fetches by itself.** It calls `getFundUpdates(schemeId, kind, signal)` from `api.ts` **directly** (not through `useExploreSection`: the tests spy on `api.getFundUpdates` and check the exact arguments), always with **three arguments**: the first call is `(schemeId, undefined, AbortSignal)` (All is `undefined`, never `null` and never `"all"`), and a chip press calls `(schemeId, "portfolio", AbortSignal)`. One `AbortController` per request: a new scheme or a new kind aborts the old call. **A new `schemeId` resets the filter to All** and refetches `(newId, undefined, signal)`. Retry (the button inside the error state) refetches with the current kind. The filter is local state of `UpdatesList` (`UpdateFilterKind | null`); the pressed chip follows it. **While a new kind is loading, keep the previous answer on screen** (the chip row must not unmount, so keyboard focus stays on the chip just pressed) and set `aria-busy="true"` on the list; a result for an aborted or outdated request is ignored.

**Root and layout.** Root `div` (`ex-news-card`), always rendered, a vertical stack with `gap: var(--space-3)`: first the filter row, then the list or the sentence. The root has no card chrome of its own (the drawing draws one card per item, not one around all).

**Filter row (`UpdateFilters`).** A `div` with `role="group"`, `aria-label` = `filtersLabel`, `data-testid="ex-news-filters"`, flex-wrap, gap `--space-2`. Six `button type="button"` (`ex-news-chip`), in the order of `Object.keys(copy.chips)`, each with `data-kind` (`all`, `manager_change`, `strategy`, `portfolio`, `regulatory`, `flows`), its label from `chips[kind]` as the **only** accessible name (do not put the count in the name or in the text: the drawing draws no counts), and `aria-pressed` (`true` for the one equal to `value`, `all` when `value` is `null`). **Disabled chip:** a kind whose `counts[kind]` is 0 gets `aria-disabled="true"` (not the `disabled` attribute, so it stays reachable by keyboard), a muted look (`--ui-disabled-text`, `--ui-disabled-border`) and `cursor: not-allowed`; pressing it does nothing (no `onChange`, no request). The All chip is never disabled. Pressing the chip that is already pressed does nothing. Pressing an enabled chip calls `onChange(kind)`; pressing All calls `onChange(null)`. The chip row never shows a kind `other`.

**List (ready).** One `ul` (no bullets, `gap: var(--space-3)`) of `li` (`ex-news-item`, `data-kind` = the item's `kind`, `data-origin` = its `origin`), in the API's order, never sorted, never re-filtered. Each `li` is a card: `--ui-elevated` background, `1px solid var(--ui-border)`, radius `--radius-lg`, padding `--space-3` `--space-4`. Inside it:

1. A flex line (gap `--space-2`): the kind chip `span` (`ex-news-kind`, text exactly `kindLabels[item.kind]`, uppercase by style only) and, only when `item.official` is true, the official chip `span` (`ex-news-official`, text exactly `official`, grey: `--ui-card` background, `--ui-text-muted` text). An item with `official: false` has **no** `ex-news-official` element.
2. The headline: a `p` (`ex-news-headline`), text exactly `item.headline`, body-medium weight (`--type-body-medium-size`, `--type-body-medium-weight`), colour `--ui-text`.
3. The meta line: a flex `p` (gap `--space-2`, caption size, `--ui-text-muted`) holding `span` `ex-news-meta` with exactly `meta` filled with `item.source_label` and `formatDate(item.occurred_on)`, and, **only when `item.url` is not null**, the read link as a **sibling outside** `ex-news-meta` (the meta text must not include "Read →").

**Read link (`ex-news-read`).** A plain `a` (an outside address: not `AppLink`), text exactly `read`, `href` = `item.url`, `target="_blank"`, `rel="noopener noreferrer"`, `aria-label` = `readName` filled with the headline (the accessible name the test checks; the visible text stays `Read →`). Weight bold, colour `--pos-text` (the drawing's `a` colour); focus ring `--ui-focus`. An item of origin `unifolio` never has the link.

**Empty and unavailable.** (a) A ready answer whose `kind` is not null and whose `items` is empty: keep the filter row and show one `p` (`ex-news-empty`) with exactly `filteredEmpty` filled with `kindLabels[answer.kind]`. (b) The answer `{ status: "unavailable", reason: "no_updates" }` (also a ready answer with no kind and no items): **no filter row**, one `p` (`ex-news-unavailable`) with exactly `noUpdates`. Both sentences are caption-size muted text inside the card root.

**Loading and failure** live inside the card root, so the rest of the tab is unaffected: loading is a `div` (`ex-news-loading`) wrapping `SectionState status="loading" label={exploreCopy.tabs.news}` (its `role="status"` is inside); failure is a `div` (`ex-news-error`) wrapping `SectionState status="error" label={exploreCopy.tabs.news} onRetry={...}` (its `role="alert"` and its `Retry` button are inside). No item and no chip row shows in either state on the first load.

**The mount (this card, `ExploreFundPage.tsx`).** In the panel loop, the panel whose `tab.key` is `"news"` renders `<UpdatesList schemeId={schemeId} />`, **only while News is the active tab** (`activeTab === "news"`): the card fetches when its tab is opened, not on every fund page view (Open point 1). Keep the edit minimal (one import and one branch): the other X4 cards and Claude's integration step also edit this file, and Claude resolves the overlap. Do not touch `fundTabs.ts`: whether the News tab appears in the live app is its `ready` flag.

**Test ids:** `ex-news-card`, `ex-news-filters`, `ex-news-chip`, `ex-news-item`, `ex-news-kind`, `ex-news-official`, `ex-news-headline`, `ex-news-meta`, `ex-news-read`, `ex-news-empty`, `ex-news-unavailable`, `ex-news-loading`, `ex-news-error`.

**Payload** (`FundUpdates`, golden `backend/tests/golden/explore/updates.json`, byte copy in `fixtures/updates.json`): `{ status: "ready", scheme_id, as_of, computed_at, kind (null or a filter kind), kind_counts { all, manager_change, strategy, portfolio, regulatory, flows, other }, items }`; each item `id, origin ("news" | "unifolio"), kind, official, headline, code, facts, source_label, occurred_on, url (nullable)`. The golden has ten items (two official; `strategy` has a count of 0; one `other`). A field this packet names that is missing from the payload: stop and report.

## 6. States table

| State | Trigger (fixture) | What shows | Reference |
|---|---|---|---|
| ready, All | `fixtures/updates.json` (golden, ten items) | six chips with All pressed (Strategy disabled), ten cards in API order | S19 |
| the request | mount, then the first call | `getFundUpdates(schemeId, undefined, AbortSignal)` | none |
| own result, no link | an item of origin `unifolio` | kind chip, headline, meta from the supplied source and date, no `Read →` | S19 (the Portfolio card) |
| news with a link | the first item (Business Page, 25 Nov 2026) | meta "Business Page · 25 Nov 2026"; the link `Read →` opens `url` in a new tab, named "Read “{headline}” at the source" | S19 (the Manager change card) |
| official | the two items with `official: true` | the grey "Official" chip after the kind chip; none on the others | S19 |
| kind `other` | the golden's award item | kind chip "Other", shown under All only | none |
| filter | press Portfolio | `getFundUpdates(schemeId, "portfolio", AbortSignal)`; Portfolio pressed after the answer; All again calls with `undefined` | S19 |
| empty kind | `strategy` count 0 | Strategy chip `aria-disabled="true"`; pressing it changes nothing | none |
| filtered, nothing | variant `kind: "flows"`, `items: []` | "No Flows updates in the last 12 months." and the chips | none |
| no updates in 12 months | `{ status: "unavailable", reason: "no_updates" }` | "No news or updates for this fund in the last 12 months.", no chips | none |
| loading | pending call | skeleton inside the card (`ex-news-loading`), no items | none |
| failed | rejected call | error with Retry inside the card (`ex-news-error`), sibling elements unaffected; Retry refetches | none |
| new scheme | rerender with another id | filter back to All; `(newId, undefined, AbortSignal)` | none |
| no score or rank | any | the card text has neither word and no `ex-score-` element | none |

**Open points (regions the mockup draws that have no data, decisions of this packet; nothing here blocks the card):**
1. **Lazy mount (for Claude).** The packet mounts the card only while the News tab is active, so the fund page does not call `/updates` on every view. The mount test passes either way (it presses the tab first). If Claude prefers the page's other panels' habit of mounting every panel, change one condition at integration.
2. **No counts on the chips.** The mockup draws none; the counts only decide whether a chip is disabled. Hidden, not built.
3. **No " · " between the meta and `Read →`.** The drawing prints "AMC notice · 18 Nov 2026 · Read →" as one line; the copy has no separator key, so the two parts sit side by side with a gap. Named difference; the owner can ask for a key.
4. **AMC notices and addenda** (the drawing's "AMC notice" and "Addendum" sources) are not built: they come later as a hand-entered list (owner, 8 Dec). Until then an item shows only the source the API sends.
5. **Uppercase kind chips** are a style over sentence-case copy; the tests compare the text content, not the rendered case.
6. **No `data-tone` attribute is used** (kinds and official status are words).

## 7. Tokens

Map every value through `Docs/orchestration/explore-mockups/token-map.md` (role table, measured 7 Dec: the drawing's pixel sizes are NOT multiplied by 1.3; use the role). Hex only in token CSS. A value with no token or a row marked "named difference" is listed in your report and never turned into a literal.

## 8. Layout (measured from the rendered tree, 1440 px)

Measured at 1440 px (boxes below). The drawing's cards are 1232 px wide (the full content column), 79 px high and 18 px radius; the gap between cards is 9 px (`--space-3`); the filter row sits 8 px above the first card (`--space-3` below it). The kind chip is `m-fchip`: bold, pill radius, soft green (`--pos-bg` with `--pos-text`), 17 px high; the official chip is the same chip with `--ui-card` and `--ui-text-muted`. The filter pills are 23 px high, bold caption text, pill radius. Type by role, never by size: headline body-medium, meta and chips caption. All sizes, colours, radii and spacing map through the token map (section 7); the pill radius `999px` is the one allowed literal.

### S19 state 1: the largest boxes

| class | x | y | w | h | font | colour | background | radius |
|---|---|---|---|---|---|---|---|---|
| m-wrap | 16 | 42 | 1408 | 790 | 15px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| m-app h780 | 16 | 42 | 1408 | 790 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 22px |
| m-card | 175 | 275 | 1232 | 79 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 364 | 1232 | 79 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-card | 175 | 452 | 1232 | 79 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 18px |
| m-side | 33 | 59 | 132 | 498 | 10.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-title | 175 | 138 | 1232 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-topbar | 175 | 59 | 1232 | 45 | 11.5px 400 | rgb(17, 17, 17) | rgba(255, 255, 255, 0.72) | 14px |
| m-tabs | 175 | 194 | 1232 | 38 | 11.5px 400 | rgb(17, 17, 17) | rgb(255, 255, 255) | 16px |
| m-disc | 18 | 838 | 518 | 56 | 12px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| m-cap | 16 | 16 | 1408 | 20 | 13px 400 | rgb(22, 33, 26) | rgba(0, 0, 0, 0) | 0px |
| l | 175 | 138 | 346 | 46 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tl | 182 | 201 | 600 | 24 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-tags | 221 | 160 | 300 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 0px |
| m-in sp | 186 | 69 | 240 | 26 | 10px 400 | rgb(113, 113, 113) | rgb(245, 245, 245) | 10px |
| c | 212 | 17 | 281 | 19 | 12.5px 400 | rgb(86, 98, 89) | rgba(0, 0, 0, 0) | 0px |
| on nw | 33 | 115 | 124 | 25 | 10.5px 700 | rgb(17, 17, 17) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 505 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| off | 33 | 533 | 124 | 25 | 10.5px 600 | rgb(155, 155, 155) | rgba(0, 0, 0, 0) | 10px |
| m-btn ol | 1180 | 148 | 112 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-btn ol | 1298 | 148 | 109 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |
| m-pill | 399 | 160 | 122 | 23 | 9.5px 700 | rgb(113, 113, 113) | rgb(255, 255, 255) | 99px |
| m-sel | 1258 | 70 | 106 | 24 | 10px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 8px |
| m-seg | 1295 | 201 | 105 | 23 | 11.5px 400 | rgb(17, 17, 17) | rgb(245, 245, 245) | 99px |
| m-pill | 215 | 244 | 97 | 23 | 9.5px 700 | rgb(113, 113, 113) | rgb(255, 255, 255) | 99px |
| m-tp | 694 | 201 | 87 | 24 | 10px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 10px |
| m-tp | 501 | 201 | 84 | 24 | 10px 500 | rgb(113, 113, 113) | rgba(0, 0, 0, 0) | 10px |
| m-btn ol | 1105 | 68 | 74 | 27 | 10.5px 600 | rgb(17, 17, 17) | rgb(255, 255, 255) | 8px |

## 9. Accessibility and keyboard

Every control is a real button or link with a visible label or `aria-label`; the focus ring is the live token `--ui-focus`; the tab order follows the visual order; reduced motion removes transitions; contrast comes from the tokens. Colour is never the only signal: every state is also words (a glyph is not enough on its own). The filter row is a named group of toggle buttons (`aria-pressed`); a disabled chip uses `aria-disabled`, stays in the tab order and ignores presses. The list is a real `ul`; the read link is named "Read “{headline}” at the source" (the visible text alone would not tell which story it opens) and opens in a new tab with `rel="noopener noreferrer"`. The loading region is `role="status"` and the error region `role="alert"` (the shared `SectionState`). The list carries `aria-busy` while a new filter loads. The official marker is the word, not a colour.

## 10. Red tests and fixtures

Red tests (Codex, handoff H4-RT4, **merged on `batch/x4`**, commit `acd0ec71`, merge `98d5af7f`): `components/UpdatesList.test.tsx`, `components/UpdateFilters.test.tsx`, the news proof (M1) of `ExploreFundPage.x4rt4.mount.test.tsx`, and the `exploreNewsCopy` case of `exploreCopy.test.ts`. Contracts (read-only): `components/UpdatesList.props.ts`, `components/UpdateFilters.props.ts`. Fixture: only `fixtures/updates.json` (the golden copy); every variant (`kind: "flows"` with no items, `kind: "portfolio"` with the portfolio items, the unavailable answer, another scheme id) is built inside the test and checked with `fundUpdatesSchema`.

Named proofs (read the tests for the exact assertions): the first call is `(id, undefined, AbortSignal)`; the filter group is named `filtersLabel` and holds six chips in the order of `Object.keys(copy.chips)` with All pressed and no chip named Cost or Other; a disabled chip is `aria-disabled`, and pressing it calls neither `onChange` nor the api; ten items in API order, each with `data-kind`, `data-origin`, the kind label from `kindLabels`, the exact headline, the official marker only on the two official items; the meta text and the read link (`href`, `target="_blank"`, `rel` containing `noopener`, the accessible name from `readName`) for a news item; the supplied source and date and no link for our own updates; Portfolio then All are two new requests and the pressed state follows; an empty filtered answer keeps the chips and shows `filteredEmpty` with the kind label; an unavailable answer shows `noUpdates` and no chips; kinds and official status are words and every `data-tone` node has text; loading and failure stay inside the card and keep a sibling, Retry refetches; a new scheme id refetches; no "score" or "rank" word and no `ex-score-` element. The mount test (M1): pressing the tab named `exploreCopy.tabs.news` puts `ex-news-card` inside `#ex-fund-panel-news`, visible.

## 11. Allowed and forbidden files

Allowed to create: `frontend/src/features/explore/components/UpdatesList.tsx`, `frontend/src/features/explore/components/UpdateFilters.tsx`. Allowed to edit: `frontend/src/features/explore/ExploreFundPage.tsx` (the mount only, section 5: one import and the News-panel branch). Allowed: only the files named in this section. Forbidden: everything else, in particular **every red-test file and every `*.props.ts` contract** (`components/UpdatesList.test.tsx`, `components/UpdateFilters.test.tsx`, `components/UpdatesList.props.ts`, `components/UpdateFilters.props.ts`, `ExploreFundPage.x4rt4.mount.test.tsx`, `exploreCopy.test.ts`), `exploreCopy.ts` (the `exploreNewsCopy` object is there: import it, never edit it), `types.ts`, `api.ts`, `exploreFormat.ts`, `fundTabs.ts` (the News tab's `ready` flag is not this card's), `components/SortableTable.tsx` and the other shared table pieces, `useExploreSection.ts` and the other foundation files, `backend/**`, `frontend/src/shell/**`, `frontend/src/features/individual-fund/**` (import `SectionState` only), the fixtures, and any existing screen or other card's component. A file you need outside the list is reported, not edited.

## 12. Commands

Only `wave-fe-check.sh ag-explore-x4-news test src/features/explore`, `types`, `lint src/features/explore`, and `build` at the end. No other command.

## 13. Report block

```
ANTIGRAVITY REPORT: X4-24
files changed:
tests shown failing, then passing (paths and names):
strings flagged NEW:
tokens escalated (value, where):
differences from the reference I could not remove (selector, expected, found):
```

## 14. Paste-ready prompt

```
You are the front-end builder for Unifolio Explore (Antigravity). Open the folder C:\Users\Dell\ag-explore-x4-news (branch ag/x4-news, cut from batch/x4). Read this packet top to bottom, then the red tests listed in section 10 (they are already on your branch; never edit them or any *.props.ts file). Show the tests failing, build only the allowed files until they pass (UpdatesList.tsx, UpdateFilters.tsx, and in ExploreFundPage.tsx only the News-panel mount), run only the commands in section 12, and end with the ANTIGRAVITY REPORT block from section 13. Build only the regions named in section 3; the mockup wins over every sentence in the packet; if it and an owner decision disagree, or a field or string is missing, stop and report. Do not edit any file outside section 11. No literal colours, sizes, radii or spacing: tokens only. Every visible string comes from exploreNewsCopy by key: never type a string literal into a component; a string with no key is left out and reported. The headline is printed exactly as the API sends it.
```

## Appendix A. Reference markup (verbatim, light)

### S19 state 1

```html
<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span class="">Home</span><span class="">Portfolio</span><span class="on nw">Explore</span><span class="">Liabilities</span><span class="">Planning</span><span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px;display:flex;gap:6px;align-items:center"><span class="m-sic"></span>Ask Mira</span><span class="m-btn ol">+ Add data</span><span class="m-btn ol">Ask Mira</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div><div style="margin-top:12px"><div class="m-crumb">Explore &rsaquo; Flexi Cap &rsaquo; <b>Meridian Flexi Cap Fund</b></div><div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">ME</i><div><h1 style="font-size:16px">Meridian Flexi Cap Fund</h1><div class="m-tags"><span class="m-pill">Direct</span><span class="m-pill">Growth</span><span class="m-pill">Flexi Cap</span><span class="m-pill">Meridian Mutual Fund</span></div></div></div><div style="display:flex;gap:6px"><span class="m-btn ol">&#9734; Add to watchlist</span><span class="m-btn ol">+ Add to compare</span></div></div><div class="m-tabs"><div class="m-tl"><span class="m-tp">Overview</span><span class="m-tp">Portfolio</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span><span class="m-tp">AUM &amp; Flows</span><span class="m-tp">Fund Manager</span><span class="m-tp">Expenses</span><span class="m-tp on">News</span><span class="m-tp">Scheme Details</span></div><span class="m-seg"><span class="on">Simple</span><span>Detailed</span></span></div><div style="display:flex;gap:6px;margin-bottom:8px"><span class="m-pill on">All</span><span class="m-pill">Manager change</span><span class="m-pill">Strategy</span><span class="m-pill">Portfolio</span><span class="m-pill">Regulatory</span><span class="m-pill">Flows</span></div><div class="m-card"><div style="display:flex;gap:6px;margin-bottom:4px"><span class="m-fchip">MANAGER CHANGE</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">OFFICIAL</span></div><b style="font-size:11px">Meridian Mutual Fund appoints a co-fund manager for Meridian Flexi Cap Fund</b><p class="m-note">AMC notice &middot; 18 Nov 2026 &middot; Read &rarr;</p></div><div class="m-card"><div style="display:flex;gap:6px;margin-bottom:4px"><span class="m-fchip">PORTFOLIO</span></div><b style="font-size:11px">Fund adds three new auto stocks and trims IT in October</b><p class="m-note">Unifolio data from the monthly disclosure &middot; 10 Nov 2026</p></div><div class="m-card"><div style="display:flex;gap:6px;margin-bottom:4px"><span class="m-fchip">REGULATORY</span><span class="m-fchip" style="background:var(--a-card);color:var(--a-mut)">OFFICIAL</span></div><b style="font-size:11px">Change in exit load structure effective 1 Dec 2026</b><p class="m-note">Addendum &middot; 05 Nov 2026 &middot; Read &rarr;</p></div><i class="mn">1</i></div></div></div></div></div><p class="m-disc">Fund names are made up. In the main web app each fund house shows its official logo (existing SchemeLogo) instead of these initials; the logos cannot be used in this document. Mutual fund investments are subject to market risks, read all scheme related documents carefully.</p><ol><li>Items of two kinds: ones we generate from our own data (portfolio change, manager change, expense ratio change) and ones taken from official fund house notices. Only the first kind can be built from what the app holds today; the notice feed and any outside news are new (Q20).</li></ol>
```
