# MF New Features: Antigravity Packet Standard (front end that matches the mockups)

> **Who reads this:** Claude (orchestrator) when writing every Antigravity packet, and Codex when writing the front-end red tests. Antigravity never reads this file; it reads only its packet. Companion to `2026-12-01-mf-new-features-master-plan.md` (Task M0 builds the reference, Task M3 is the fidelity gate).

**Goal:** A screen built by Antigravity looks the same as the mockup state the owner approved in the planning page: same layout, same words, same spacing, same colours through tokens, same states.

**Why a standard:** The mockups are drawn from the live design tokens, in the real app shell, at 1440 px (`2026-11-26-mf-new-features-plan.html`, sections "Desktop preview"). Prose cannot carry that. A packet therefore carries the mockup itself, extracted, and the rules for turning it into components.

## The reference (built once, in master plan Task M0)

For every state of every mockup set, `Docs/orchestration/mf-mockups/` holds (regenerated, git-ignored): `<set>/<NN>-<slug>.html` and `.dark.html` (standalone, plan CSS inlined, 1440 px), `.png` and `.dark.png` (full page), and `.tree.json` (every visible element with its text, box and computed font, colour, border, radius, padding and gap). `manifest.json` (committed) lists set, state number, label, caption and route for all 219 states.

## Authoritative sets (the plan page shows these; implement only these)

| Item | Set key: states to implement | Route in the mockup |
|---|---|---|
| A Add family member | `A`: 1 to 6; `AM`: 1 to 9 | `/profile/family` |
| 01 Overview with synopsis | `OV`: 1 to 12 (the redrawn "At a glance" card) | `/portfolio/mutual-funds` |
| 02 Investment Journal | `02`: 1 to 14 | `/portfolio/mutual-funds/journal` |
| C Contact Directory | `C`: 1 to 6 | `/contacts` |
| 04 Freshness | `FR`: 1 to 10; `04`: 1 to 8 | `/home` |
| NT Notifications | `NT`: 1 to 3 | `/notifications` |
| 06 Folio health | `FH`: 1 to 8; `06`: 1 to 5 | `/profile/folio-health` |
| X/T/W placement | `TP`: state 2 and 3 only (option B, decided 30 Nov) | `/portfolio/mutual-funds/holdings` |
| 08 X-Ray | `XR`: 1 to 12 | `/portfolio/mutual-funds/holdings/x-ray` |
| 07 Tax and Gains | `07`: 1 to 5 | `/portfolio/mutual-funds/tax-and-gains` |
| 05 Vault | `VS`: 1 to 9; `05`: 1 to 11 (state about the fund page is removed by the plan); `VX`: 1 to 11; `VR`: 1 to 8; `VF`: 1 to 8 | `/portfolio/mutual-funds/vault` and `/vault/by-folio` |
| 03 What-If | `03`: 1 to 8 | `/portfolio/mutual-funds/what-if` |
| X Export and Reports | `RX`: 1 to 9 | `/portfolio/mutual-funds/tax-and-gains` |
| AD Admin panel | `AD`: 1 to 18 | `/admin/...` |

**Never implemented (history on the page or kept for later):** sets `SO`, `01`, `08`, `EX`, `VP` (superseded by `OV`, `XR`, `RX` and the decided placement), set `VM` (connect your email, kept for later, Q50), `TP` states 1, 4 and 5. If a packet needs a state the table does not list, Claude asks the owner.

## What every packet contains (in this order)

1. **Header (owner rule 23 Nov):** worker, project folder to open, branch, new or reuse.
2. **Status and parent:** the plan file and task id; the spec section; the dated owner decisions it implements.
3. **Reference:** the set key and state numbers; the exact files for each (`.html`, `.png`, `.tree.json`, light and dark); the route; the rule "the mockup wins over every sentence in this packet; if the mockup and an owner decision disagree, stop and report". The packet embeds the reference markup of the **new component region** verbatim in an appendix, trimmed to that region, so the worker never needs to open the plan page.
4. **What the user sees, top to bottom:** a region table (region, element, the exact classes or inline style properties in the reference, the verbatim text, the live token or component it maps to). Every number in an example is illustrative; a packet marks which values come from props and which are fixed copy.
5. **Every string, verbatim:** one table of key, exact text, where, which states. It includes empty, loading, error, tooltip, `aria-label` and title text, and the standard line. A string the mockup does not show is flagged **new** for the owner and is never invented silently. "pp" is never used; no emojis; no em dashes added.
6. **DOM and test ids:** the component tree (names, props, files), every `data-testid`, every class hook, which elements are buttons (`data-clickable` plus `data-effect`), the roles and `aria-*` the red tests assert. The ids follow `mf-<item>-<element>`.
7. **States table:** one row per mockup state the task implements: trigger (a prop, a fixture, a click), which regions change, which strings show, and the reference file. All states are reachable from fixtures, so Claude can screenshot each one.
8. **Tokens:** a table from each visual value in the reference (colour, size, weight, radius, padding, gap, shadow) to the live token or utility class, following `Docs/orchestration/mf-mockups/token-map.md`. Hex only in token CSS. A value with no token is escalated; the worker does not pick one.
9. **Layout rules:** the container width at 1440, the grid columns and gaps, what stays fixed and what flexes at 1280 and 1536, what scrolls, and the sticky parts. These are read from the `.tree.json` boxes, not guessed.
10. **Accessibility and keyboard:** focus order, focus ring, Esc and Enter behaviour, live regions, reduced motion, and contrast through the tokens.
11. **Red tests:** the test files Codex committed first (`-rt` branch), listed by path and name; the worker shows them failing, never edits them, then builds until they pass.
12. **Allowed and forbidden files:** the only files the worker may create or change; everything else (existing strings, classes, other features, `backend/**`, shell files) is forbidden. A file the worker needs outside the list is reported, not edited.
13. **Commands:** only `wave-fe-check.sh <lane> test|types|lint|build` with the exact paths; no other commands. Claude runs API and backend tests.
14. **Report block:** `ANTIGRAVITY REPORT: <task id>`: files changed, tests shown failing then passing, any string flagged new, any token escalated, any difference from the reference the worker could not remove.
15. **Paste-ready prompt** at the end.

## Style sheet rule (how pixels stay exact)

- The `.tree.json` is the measuring stick. For each region the packet states the values that must match: font size and weight, line height, color token, padding, gap, radius, border, width at 1440. These are copied from the tree, with the token beside each.
- Where the mockup used an inline style, the worker uses the app's existing utility or component first; a new class is allowed only in the packet's named CSS file and takes its values from tokens.
- Where the mockup draws with its own `.app` variables, the live equivalent is in `token-map.md`; both themes must pass, so the worker checks the `.dark` reference too.

## Fixtures and states (so every state can be shown)

Codex writes, with the red tests, one fixture file per task: the invented data of the mockup (names Alpha, Beacon, Crest, members Rahul, Priya, Asha, family "Sharma") and one named fixture per state. Components take the data by props; pages take it from the API functions Codex wrote. A state that needs a time or a flag takes it as a prop so a screenshot is deterministic. No real folio, name or PAN appears.

## The fidelity gate (master plan Task M3)

Claude renders the built screen at 1440x810, 1280x600 and 1536x730, light and dark, for every state in the packet, next to the reference PNG, and compares against the `.tree.json`. The result is an exact list: selector, expected value, found value. It is sent back until empty. A named difference is accepted only by the owner. The look gate is part of the plan's definition of done, not a polish step.

## Red tests for the front end (written by Codex on the `-rt` branch)

- One test file per component; `fireEvent` only; fixtures from the task's fixture file.
- Assertions: every string of the strings table by exact match; every `data-testid`; roles and `aria-*`; each state's trigger shows its strings and hides the others; the guards (button attributes, no banned calls) stay green.
- Copy lives in one `*Copy.ts` per feature so a string is changed in one place and tests import it.
- Tests are fixed once written; if one is wrong, Claude changes it on the `-rt` branch and relays.

## Packet skeleton (copy, fill, and keep every heading)

```markdown
# Antigravity packet <id>: <title>

**Worker:** Antigravity · **Open this folder:** <path> · **Branch:** <ag/name> (<new|reuse>) · **Cut from:** <batch branch>

## 1. Status and parent
## 2. Reference (set, states, files, route, themes) and "the mockup wins"
## 3. What the user sees, top to bottom (region table)
## 4. Every string, verbatim
## 5. DOM, test ids, buttons, roles
## 6. States table
## 7. Tokens
## 8. Layout at 1440, 1280, 1536
## 9. Accessibility and keyboard
## 10. Red tests (paths) and fixtures
## 11. Allowed files / forbidden files
## 12. Commands
## 13. Report block
## 14. Paste-ready prompt
## Appendix A. Reference markup of the new region (verbatim, light)
```

## Worked reference: the notifications bell (set `NT`, state 1)

Read from `NT/01-the-bell.html` (not from prose):

- **Region:** a popover card under the top bar: `position:absolute; right:150px; top:62px; width:400px; z-index:20`, class `cd`, `box-shadow:0 12px 32px rgba(0,0,0,.18)`, `padding:14px 16px`.
- **Header row (`fb`):** "Notifications" in the `h3` style; at the right "Mark all as read" in the link style (`lnk sm`).
- **Item row (`f`):** `gap:12px; padding:12px 4px; align-items:flex-start`, top border `1px solid` the divider token. A 32x32 icon tile (radius 10, card colour) with a 15px lucide icon; a middle block with the title and a body line (`xs mu`, 2px above); at the right a column with the time (`xs mu`).
- **Unread versus read:** an unread item has its title bold (`b7`) and, under the time, an 8x8 dot (radius 4, accent colour, 6px top margin). A read item has the title at `b6` and no dot.
- **Footer row (`fb`):** top border, `padding-top:10px`; "See all" (left) and "Settings" (right), both `lnk sm`.
- **Strings (verbatim, example data; title and body are data, the rest is fixed copy):** "Asha has no statement yet" / "Add one to see her funds in your totals." / "2 h ago" (unread); "A locked PDF arrived in your Vault" / "Enter its password to file it." / "Yesterday" (unread); "Your tax report for 2026-27 is ready" / "Downloaded, and kept in Vault › Reports." / "28 Nov"; "Review date: \"Alpha manager change\"" / "Your note from 2 Oct comes back with what changed since." / "26 Nov". Fixed copy: "Notifications", "Mark all as read", "See all", "Settings".
- **Test ids:** `mf-nt-popover`, `mf-nt-item`, `mf-nt-item-unread-dot`, `mf-nt-mark-all`, `mf-nt-see-all`, `mf-nt-settings`; the bell button in the top bar `mf-nt-bell` with its count `mf-nt-bell-count` (the bell's own look is read from the top bar of the same state).
- **Reference files:** `NT/01-the-bell.html`, `.png`, `.dark.png`, `.tree.json`.
