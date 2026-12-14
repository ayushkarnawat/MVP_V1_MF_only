# Navigation shell contract: v1.9 change note for Explore (APPROVED by the owner on 7 Dec 2026, option A)

Task M1 step 4 of `Docs/superpowers/plans/2026-12-07-explore-master-plan.md`. The master plan called this "v1.7 to v1.8"; the contract file `2026-10-22-nav-shell-contract-v1.md` is already at v1.8 (Batch K, 23 Nov), so this is **v1.9**. Shell files need both reviewers (section 9 of the contract). Nothing here is built until the owner says; the shell task is H1-8 (Task X1-12).

## What changes in v1.9

1. **A new main row "Explore"**, between Portfolio and Liabilities. Route module `frontend/src/shell/routes/explore.route.tsx`: `id: "explore"`, `path: "/explore"`, `label: "Explore"`, `icon: Compass` (lucide-react), `section: "main"`, `order: 3`, `layout: "app"`, `scope: "family-or-member"` (the same scope rule as Portfolio and Home), `status: "placeholder"` until its page is built. **Orders shift:** Liabilities goes from 3 to 4 and Planning from 4 to 5; no other field of those rows changes. The registry test's exact URL map and main-row labels are updated.
2. **Hidden child routes** (not in the sidebar, reached by links and the address bar): `explore-search` and `explore-fund` (`/explore/funds/:schemeId`) in release 1; the other Explore pages (category, fund house, screener, compare, watchlist, calculator, stock lookup, scenarios) are added by their own release as hidden children, each with its own row in this table when added.
3. **Sidebar mode:** under any `/explore/...` path the sidebar stays in main mode (no sub-menu, like Planning).
4. **No other change:** no field is added to the route module, the scope hook, `PageLayout` or the top bar. The Batch K `search` slot is used as it stands.

## Reconciliations the Explore plan's section 12.7 asks for (stated, not silently resolved)

| Where documents and code differ | What the code does today | Proposed decision (owner confirms) |
|---|---|---|
| Contract v1.6 says the route `portfolio-mutual-funds-overlap-compare` is removed | The route file, its page and a registry-test entry still exist | **Explore does not touch it.** It stays as built until the owner decides to remove it; the Explore compare tray (up to 3 funds, release 3) is a separate screen under `/explore`. Retiring the old route is a separate item on the Mutual Funds list. |
| The layout document says the Individual Fund page's Overlap tab is greyed | The Overlap tab is live | The code is right; the layout document is to be corrected the next time it is edited. Explore does not change that page. |
| Search documented as "on hold" | Batch K gave the top bar a `search` slot, and the search box is a stub with a test that locks the stub in | Explore's search (release 1) is its own page and box on the Explore home. The top-bar stub stays a stub; replacing it is a later decision (Explore lets the box on the home page prove the search first). |

## Who reviews

Both shell reviewers (Ayush and Aditi) review the PR that carries Task X1-12. Claude runs `wave-fe-check.sh` for it. The contract file itself gets this note appended to its change log when the owner approves it (one entry, v1.9).

## Open for the owner

Nothing blocks. One question to confirm, with my pick first: **A**, Explore is in the sidebar as soon as release 1 is deployed, showing the real search and fund pages (they are the first things built); the other choice, **B**, is to keep the Explore row hidden by a flag until all four releases are on staging. Because everything deploys once at the end (OD-7), the row appears with the whole build either way; B only matters if you later split the deploy.
