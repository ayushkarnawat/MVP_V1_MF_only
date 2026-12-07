# Explore: Antigravity Packet Standard (front end that matches the mockups)

> **Who reads this:** Claude (orchestrator) when writing every Explore Antigravity packet, and Codex when writing the front-end red tests. Antigravity never reads this file; it reads only its packet. This is the Explore version of `2026-12-01-mf-antigravity-packet-standard.md`; that file's packet skeleton (14 headings plus Appendix A), style-sheet rule, fixtures rule, red-test rule and worked example apply unchanged, and this file adds only what Explore needs. Companion: `2026-12-07-explore-master-plan.md` (Task M2 builds the tools, Task M3 is the fidelity gate).

**Goal:** A screen built by Antigravity looks the same as the mockup state the owner approved: same layout, words, spacing, colours (through tokens) and states. Prose cannot carry that, so a packet carries the mockup itself.

## The reference (what exists today and what Task M2 adds)

- `Docs/orchestration/explore-mockups/manifest.json` (committed): 42 states, each `set`, `state`, `label`, `caption`, `file`. `extract.py` rebuilds it from the plan page. Each file is `<set>/<NN>-<slug>.html`: the drawing (`m-wrap`) plus the numbered notes beneath it, linking `_plan.css`. Open it in a browser to see it; the `<b>` and notes carry the spec.
- Task M2 adds `.png` and `.tree.json` per state (git-ignored, regenerated) and `packet_ref.py`, which prints a state's verbatim strings, element list with classes and inline style values, and notes. The inline styles in the mockup HTML are literal pixel values: they are the measured values. Claude pastes the tool's output into packet sections 3, 4 and 7 and then only maps each value to a live token; Claude does not retype or re-describe the mockup.
- Mockups are light theme at the app's 1440 px shell; there is no dark drawing. Dark is checked by tokens.

## Authoritative sets (implement only these)

| Set | States | Route | Built in | Notes |
|---|---|---|---|---|
| S1 | 1 | `/explore` | X1 only | Build **only** its search banner, portfolio section and learn links regions; X2 replaces the page with S26 (category tiles need the metrics table) |
| S26 | 1 | `/explore` | X2 | Explore home v3. **Replaces S1 and S21.** |
| S1b | 1 | `/explore` | X1 | No portfolio yet: the statement prompt is first under the search |
| S2 | 1 to 3 | dropdown on every Explore page | X1 | Results in groups, no results, only a fund not held |
| S22 | 1 | dropdown | X1 | Search also finds managers and stocks (extends S2 groups) |
| S9 | 1 to 6 | home, category, compare | X1 (a, e, f), X2 (b, c), X3 (d) | The search bar on every Explore page |
| S4 | 1, 2 | `/explore/funds/:schemeId` | X1 | Fund page, nobody holds it / the family holds it |
| S4b | 1 | `/explore/funds/:schemeId` | X1 | Fit card locked, no portfolio |
| S25 | 1 | `/explore/funds/:schemeId` | X1 | Overview v3 (**replaces S11**): layered, no Simple/Detailed switch |
| S24 | 1 | `.../funds/:id` Performance tab and an Overview tile | X1 | Calculator; interactive prototype with its script; **replaces S7** |
| S10 | 1 | fund page header and list rows | X1 (switch), X2 (list row) | Plan and option variants |
| S8 | 1 to 6 | any | X1 to X4 | Shared states; each is built with the screen that shows it |
| S3 | 1 | `/explore/categories/:key` | X2 | Category page; ranks hidden until sign-off |
| S27 | 1 | `/explore/watchlist` | X2 | Watchlist with alerts |
| S5 | 1 | `/explore/screener` | X3 | Screener |
| S6 | 1 | `/explore/compare` | X3 | Compare, up to 3 |
| S23 | 1 | strip: watchlist star, compare tray, month picker | X2 (star, tray), X4 (month picker) | **"Report" and "Ask" in S23 are out of this build; do not draw them** |
| S12 to S20 | 1 each | fund page tabs Portfolio, Portfolio (allocation), Performance, Risk, AUM and Flows, Expenses, Fund Manager, News, Scheme Details | X4 (a tab appears when its data is ready; open item OD-1 in the master plan) | S11 is superseded by S25; S12 and S13 are the two Portfolio views; S14 is the Performance tab around S24 |

**Never implemented:** S7, S11, S21 (superseded), the PDF report and "Ask about this fund".
**No mockup exists** for: the fund-house page, the search page after Enter on the home, similar funds, stock reverse lookup, scenarios, the category explainer block, watchlist alerts settings. Rule: Claude composes the screen from existing regions (fund-house page from S3 with a house header; similar funds from the S6 row style), says so in the packet's section 2, and the owner approves the composition before the packet goes out. If composition is not possible, Claude adds one state to the plan page, re-runs `extract.py`, and the owner approves it first. Never invent.

## What every Explore packet adds to the MF skeleton

1. **Header (owner rule 23 Nov):** worker, folder to open (`C:\Users\Dell\ag-explore-<lane>`), branch, new or reuse, cut from.
2. **Reference line:** set key, state numbers, the `.html`, `.png` and `.tree.json` paths, the route, and the sentence "the mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report". The packet embeds the new region's markup verbatim in Appendix A.
3. **Mockup annotations:** the notes under each drawing (the numbered list with amber "changed" and green "new" marks) are copied into section 3 as the region list; do not paraphrase them.
4. **Reuse and build lists:** existing components to import with their paths (`SchemeLogo`, `FundScoreRing`, `planPill`, `shortCategory`, `Badge`, `SectionState`, `PageLayout`, `Modal`, `InfoPopover`, `LineAreaChart`, and the formatters for rupee grouping, lakh and crore, percent, dates and `scoreBand`), and new ones with props and file paths. Logos always use `SchemeLogo`.
5. **API contract:** the endpoint, the golden payload path (from Codex), and the rule "a missing field: stop and report". Decimals arrive as strings.
6. **States matrix:** loading, ready, empty, error, unavailable, stale, Limited data, under 3 years, held, not held, held by another member, score off, rank hidden: each with its exact copy key in `exploreCopy.ts`. The score and rank columns exist in the component but render nothing while the flag is off; a test proves it.
7. **Interaction spec:** keys, focus order, the 250 ms debounce, what stays in the address (`?q=`, sort, page, tab), what each click does, and that `cachedFetch` already caches GETs for 60 seconds.
8. **Mobile is not touched** (desktop only; the shell is not mounted under 768 px).
9. **Money is never added on the client.** The calculator (S24) is the one exception: it replays prices in the browser, in `Decimal`-safe code the packet names (the existing XIRR helper), with the function and its red tests written by Codex first, and the screen only wires inputs to it.

## Test ids and copy

Test ids follow `ex-<screen>-<element>` (for example `ex-search-box`, `ex-search-row`, `ex-held-badge`, `ex-fit-card`, `ex-calc-slider`). Every string lives in `frontend/src/features/explore/exploreCopy.ts`; the copy test asserts each exact string; a string not shown in the mockup is flagged **new** to the owner and never invented. The owner-approved strings from the plan page's sections 0F and 12.5 are the starting list.

## The fidelity gate

Task M3 of the master plan. For each state in the packet: render at 1440x810, 1280x600, 1536x730, compare against `.png` and `.tree.json`, return an exact list (selector, expected, found). A screen passes when the list is empty or the owner accepts each remaining difference by name.

## Claude's cost rule for packets

Packets are generated, not composed: `packet_ref.py` supplies sections 3, 4, 7 and Appendix A; the packet text Claude writes is the header, the reuse list, the file list, the states table trigger column and the prompt. One packet per screen group (the plans' cards name them). A correction packet lists exact differences only and is at most one page.
