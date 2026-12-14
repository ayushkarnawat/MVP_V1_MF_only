# Handoff: explore-h2-9-shared-table (H2-9: shared table, pagination, filter chips, three shell routes, list and watchlist api, fixtures (Task X2-14))
**Status:** OPEN (7 Dec 2026, round 5). **Parent plan:** `Docs/superpowers/plans/2026-12-07-explore-x2-metrics-categories-plan.md` (Task X2-14); program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x2-fe` (new worktree, branch `batch/x2-fe`, cut from `batch/x2`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude. **Later builders:** Antigravity (cards X2-15 to X2-21), who use what you build here without editing it.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, `Docs/orchestration/explore-mockups/token-map.md` (tokens only: no literal colour, size, radius or spacing), then the plan's Task X2-14, then in your base: `frontend/src/features/explore/` (`api.ts`, `types.ts`, `exploreCopy.ts`, `exploreFormat.ts`, `components/EmptyState.tsx` for the styling and focus-ring pattern, `fixtures/fixtures.test.ts` for the golden-copy pattern), `frontend/src/shell/routes/explore-search.route.tsx`, `frontend/src/shell/nav/paths.ts`, `frontend/src/shell/registry/registry.test.ts`, and the backend contracts `backend/app/api/explore_lists.py`, `backend/app/services/explore/lists.py` (the response models) and `backend/app/api/explore_watchlist.py`. The foundation documents moved to `Docs/PRDs/`.

## Your task queue
Task X2-14, one report. Front end only; you cannot run the front-end checks, so list the exact commands under "For Claude to run:" and finish as DONE if everything is written. Write each test before its component (red first), then implement. This task builds **only** the three shared components, the three placeholder routes, the paths, the api methods, the types, the fixtures and their tests. Do **not** build any page, row, card or other component, and do **not** replace the hand-rolled tables elsewhere (`HoldingsTable.tsx` and the others stay untouched).

## Files
Under `frontend/src/features/explore/`:
- `components/SortableTable.tsx`, `components/Pagination.tsx`, `components/FilterChips.tsx`, each with `<Name>.test.tsx` beside it (props types are exported from the component file; no separate `.props.ts` files).
- `api.ts` (add methods), `api.lists.test.ts` (new file; do not edit `api.test.ts`).
- `types.ts` (add types and schemas), `fixtures/categories.json`, `fixtures/category_funds.json`, `fixtures/amcs.json`, `fixtures/amc_funds.json`, `fixtures/watchlist.json`, `fixtures/listFixtures.test.ts` (new file; do not edit `fixtures.test.ts`).
- `exploreCopy.ts` (add one export, below) and **append** one `it` to `exploreCopy.test.ts`.

Under `frontend/src/shell/`:
- `routes/explore-category.route.tsx`, `routes/explore-amc.route.tsx`, `routes/explore-watchlist.route.tsx`; `nav/paths.ts`; tests: `registry/registry.test.ts` and `nav/paths.test.ts` (edit only as listed under "Routes and paths").

## Fixtures: byte copies of backend goldens (all five have a golden)
Copy each **byte for byte** from `backend/tests/golden/explore/` (no re-saving through an editor or JSON tool; use a file copy):
- category list: `categories.json` to `fixtures/categories.json`
- category fund list: `category_funds.json` to `fixtures/category_funds.json`
- fund-house list: `amcs.json` to `fixtures/amcs.json`
- fund-house fund list: `amc_funds.json` to `fixtures/amc_funds.json`
- watchlist: `watchlist.json` to `fixtures/watchlist.json`
`fixtures/listFixtures.test.ts` follows `fixtures.test.ts` exactly: for each name, the schema check passes, and when `../../../../backend/tests/golden/explore/<file>` exists the bytes are identical (`it.skipIf(!existsSync(path))`, with the same comment that the front-end-only mirror skips it). Nothing in these five files is invented. **A copy that is about to go stale (tell Claude in the report):** the parallel lane H2-7 adds an `explainer` object to the backend `category_funds.json` golden; your copy is taken from your base, which does not have it yet. Claude re-copies the file after both lanes merge. Your `categoryFundsSchema` must therefore accept the field **optionally** (below) so both versions pass.

## Types and schemas (`types.ts`, following the file's existing pattern: a TypeScript type, plus a schema built with the helpers of `../individual-fund/fixtures/schema`, typed against it)
Shapes are the backend's (`lists.py`, `watchlist.py`); decimal values are strings, dates ISO strings, `null` allowed exactly where the backend model allows `None`. Names (all exported): `ExplorePlan` (`"direct" | "regular"`), `ExploreMeasure` (`"ret_3y" | "ret_1y" | "ret_5y" | "risk_adjusted"`), `ListFundRow` (the backend `Row`: `scheme_id, name, amc_name, category_key, plan_type, option_kind, nav, nav_date, ret_1y, ret_3y, ret_5y, aum, ter, sharpe_3y, rank, score, held, held_by_other_members: string[], data_flags: string[]`; `rank` is an integer or null, `score` a decimal string or null; `option_kind` reuses `OptionKind`), `ListEnvelope` (`as_of: date | null, computed_at: timestamp | null, category: string | null, plan: ExplorePlan, stale: boolean`), `FundList` (envelope plus `rows, total, page, size`), `CategoryExplainer` (`key, title, invests, drivers, risks, horizon, costs, body: string; version: number; reviewed_on: date`), `CategoryFundList` (`FundList` plus `explainer?: CategoryExplainer | null`; the schema uses `optional(nullable(...))`), `ListSummary` (`key, name, fund_count, average_ret_3y, total_aum, data_flags`), `AmcDirectory` (envelope plus `rows: ListSummary[]`), `CategorySummary` (`ListSummary` plus `group: string, criterion: ExploreMeasure, top_funds: ListFundRow[], notes: ("young_fund" | "index_fund")[]`), `CategoryGroup` (`key, name, categories: string[]`), `CategoriesResult` (envelope plus `rows: CategorySummary[], groups: CategoryGroup[], unknown_categories: string[]`), `WatchlistRow`, `WatchlistItem` (`scheme_id, added_at, alerts`), `WatchlistResult` (`as_of, computed_at, rows`). Schemas: `categoriesSchema`, `categoryFundsSchema`, `amcsSchema`, `amcFundsSchema`, `watchlistSchema`. The `plan` of a watchlist row is `"direct" | "regular" | null`.
`listFixtures.test.ts` also pins: each schema rejects `stale: "no"`, a row missing `held`, an unknown extra field, and `plan: "other"`; `categoryFundsSchema` accepts the golden with a hand-written `explainer` object added in the test and rejects one with a field missing; `amcFundsSchema` rejects an `explainer`.

## `api.ts` methods (use the existing `get` and `request` helpers; paths are exactly the backend's and verified)
- `getCategories(opts?: { plan?: ExplorePlan; measure?: ExploreMeasure; scope?: string }, signal?: AbortSignal): Promise<CategoriesResult>` gets `/explore/categories`.
- `getCategoryFunds(categoryKey: string, query?: ListQuery & { group?: string }, signal?: AbortSignal): Promise<CategoryFundList>` gets `/explore/categories/{key}/funds`.
- `getAmcs(opts?: { plan?: ExplorePlan }, signal?: AbortSignal): Promise<AmcDirectory>` gets `/explore/amcs`.
- `getAmcFunds(amcKey: string, query?: ListQuery, signal?: AbortSignal): Promise<FundList>` gets `/explore/amcs/{key}/funds`.
- `getWatchlist(signal?: AbortSignal): Promise<WatchlistResult>` gets `/explore/watchlist` with `cache: "no-store"` (user-owned, must not survive an add or remove).
- `putWatchlist(schemeId: string, alerts?: boolean): Promise<WatchlistItem>`: `PUT /explore/watchlist/{schemeId}` with JSON body `{}` when `alerts` is undefined and `{"alerts": <bool>}` otherwise (the backend model forbids any other field and treats an absent `alerts` as "leave it as it is"), then `invalidateApiCache()`.
- `deleteWatchlist(schemeId: string): Promise<void>`: `DELETE /explore/watchlist/{schemeId}` (204, no body), then `invalidateApiCache()`.
- `ListQuery` = `{ plan?: ExplorePlan; sort?: string; dir?: "asc" | "desc"; page?: number; size?: number; scope?: string }`. Query string: only defined values, in this fixed order: `group`, `plan`, `sort`, `dir`, `page`, `size`, `scope` (`measure` goes after `plan` for `getCategories`); no query means no `?`. Path segments use `encodeURIComponent`. The client never fills defaults or validates ranges (the server does: size 25 to 50).
- `api.lists.test.ts` pins, with the `vi.spyOn(session, "getToken")` and stubbed `fetch` pattern of `api.test.ts`: the exact URL (path plus query) for each function with and without options and with a key that needs encoding (`a/b`); the `Authorization` header on every call; the abort signal forwarded; `getWatchlist` sends `cache: "no-store"`; the two PUT bodies; DELETE resolves `undefined` on 204; after a PUT or DELETE a repeated `getCategories` goes to the network again (the cache was invalidated: assert the fetch count); a 404 and a 422 raise `ApiError` with the status.

## Components (tokens only, focus ring `--ui-focus` as in `EmptyState.tsx`; no emoji; no new dependency)
**`SortableTable<T>`** props, exported: `SortState = { key: string; dir: "asc" | "desc" }`; `SortableColumn<T> = { key: string; label: string; render: (row: T) => ReactNode; sortable?: boolean; firstDir?: "asc" | "desc"; align?: "start" | "end" }`; `SortableTableProps<T> = { columns: SortableColumn<T>[]; rows: readonly T[]; sort: SortState | null; onSort: (next: SortState) => void; rowKey: (row: T) => string; ariaLabel?: string; empty?: ReactNode }`. Behaviour (one `it` each, named in plain words):
1. **Presentational and server-sorted:** it renders the rows in the order given and never reorders or filters them, even when `sort` disagrees with that order (the API sorts; the table only shows and asks).
2. A `<table data-testid="ex-table">` with `aria-label` when `ariaLabel` is given; headers are `<th scope="col">`; rows are `<tr data-testid="ex-table-row-<rowKey>">`.
3. **`aria-sort`:** the active sortable column's `th` has `ascending` or `descending`; every other sortable `th` has `none`; a column without `sortable` has no `aria-sort` and no button (plain label).
4. **Click:** a sortable header holds a `<button type="button" data-testid="ex-table-sort-<key>">` whose accessible name is exactly the label (a direction glyph, if any, is `aria-hidden`). Clicking an inactive column calls `onSort({ key, dir: firstDir ?? "desc" })`; clicking the active column flips its direction (`asc` to `desc`, `desc` to `asc`).
5. **Keyboard header activation:** the sort control is a native `button` (so Enter and Space activate it), is reachable (`focus()` makes it `document.activeElement`, `tabIndex` is not `-1`), and a `th` or `div` is never given a click handler instead. (The repo has no `user-event` package and none may be added, so the test asserts the element type and focusability, not synthetic key presses; say so in a test comment.)
6. **Empty state:** with `rows=[]` the header row is still rendered and the body has one `<tr data-testid="ex-table-empty">` whose single cell has `colSpan` equal to the number of columns and contains the `empty` node; with no `empty` prop the cell has no text (the table adds no wording of its own; the S8 a "No funds match these filters" text belongs to card X2-21).
7. **Golden rows:** a test renders `fixtures/category_funds.json` rows with columns name, `ret_1y`, `ret_3y` and `aum` (cells show the raw strings; formatting is each card's job) and finds both rows in golden order.
**`Pagination`** props `{ page: number; pages: number; onPage: (page: number) => void }`. Behaviours: `pages <= 1` renders nothing (test pages 1 and 0); otherwise `<nav data-testid="ex-pagination">` named by `exploreListCopy.paginationLabel`, a Previous button `data-testid="ex-pagination-prev"`, a Next button `data-testid="ex-pagination-next"` and `<span aria-live="polite" data-testid="ex-pagination-status">` showing `exploreListCopy.pageOf(page, pages)`; Previous is `disabled` on page 1 and Next on the last page; clicking calls `onPage(page - 1)` or `onPage(page + 1)`; a disabled button never calls `onPage`; a `page` outside `1..pages` is clamped for display and for the disabled state (page 9 of 3 shows page 3 and a disabled Next; page 0 shows page 1). Page numbers beyond Previous, Next and the status text are **not** built.
**`FilterChips`** props `{ options: readonly { value: string; label: string }[]; value: readonly string[]; onChange: (next: string[]) => void; ariaLabel: string; exclusive?: boolean }`. Behaviours: `<div role="group" aria-label={ariaLabel} data-testid="ex-chips">` with one native `<button type="button" aria-pressed data-testid="ex-chip-<value>">` per option in option order, `aria-pressed` true exactly for the values in `value`; clicking an unpressed chip calls `onChange` with the new selection **in option order**; clicking a pressed chip calls `onChange` without it; with `exclusive` a click on an unpressed chip calls `onChange([thatValue])` and a click on the pressed chip calls nothing (a choice such as Direct or Regular cannot be switched off); no options renders the group with no buttons.

## Routes and paths
- Three route modules copied from `explore-search.route.tsx`: ids `explore-category` (`/explore/categories/:categoryKey`), `explore-amc` (`/explore/amcs/:amcKey`), `explore-watchlist` (`/explore/watchlist`); each `section: null`, `order: 0`, `parentId: "explore"`, `layout: "app"`, `scope: "family-or-member"`, `status: "placeholder"`, `label` and `title` `"Explore"` (as the sibling routes), page `() => import("../layout/PlaceholderPage")`. The file stem must equal the id (`validateRegistry` checks it). The Antigravity cards flip them to `live` later; you do not build their pages.
- `paths.ts`: add inside `explore`: `category: (categoryKey: string) => `/explore/categories/${encodeURIComponent(categoryKey)}``, `amc: (amcKey: string) => `/explore/amcs/${encodeURIComponent(amcKey)}``, `watchlist: () => "/explore/watchlist"`.
- `registry.test.ts` (edit only these places; the plan assigns this file to you): add the three rows to `urlMap`; extend `test_explore_paths_resolve` with `paths.explore.category("flexi_cap")`, `paths.explore.amc("example_mutual_fund")`, `paths.explore.watchlist()` (each resolves to its id and `activeRowId` is `"explore"`); extend the id list in `test_unique_ids_and_lazy_pages` with the three ids (children of `explore`, `section: null`, placeholder page); add the three sample paths to `test_sidebar_stays_in_main_mode_under_explore`.
- `paths.test.ts` (small deviation, listed): add three rows to its table and one test that `paths.explore.category("a /?#%")` is `/explore/categories/a%20%2F%3F%23%25` and resolves to `explore-category`.

## Copy (one new export in `exploreCopy.ts`, below the existing ones)
```ts
// TODO(copy): no mockup shows these words; plain navigation labels for the shared pagination control.
export const exploreListCopy = {
  paginationLabel: "Pagination",
  previous: "Previous",
  next: "Next",
  pageOf: (page: number, pages: number) => `Page ${page} of ${pages}`,
} as const;
```
Append to `exploreCopy.test.ts` one `it` that locks these exactly (calling `pageOf(2, 5)`), without touching its existing assertions. Components import these strings; no other user-facing string is added anywhere (the table, chips and routes carry none).

## Decisions already made (so you do not stop to ask)
- **Server-side sort and paging.** The lists come from the API with `sort`, `dir`, `page`, `size`; the table never sorts and pagination only emits a page number.
- **`SortableTable` takes two optional props the plan's signature does not name** (`ariaLabel`, `empty`) and **`FilterChips` one** (`exclusive`); each is needed (a table needs a name, an empty body needs a slot for card X2-21's text, a plan switch cannot be turned off). No other prop is added.
- **No flag-on fixture.** Ranks and scores are `null` in the golden. The plan's per-card test for "present only in the named flag-on fixture" needs a fixture with ranks and scores filled in; fixtures are copies of backend goldens, never invented, so none is written here. Say in the report that the backend needs a flag-on golden for X2-15, X2-19 and X2-21.
- **Units of the list returns are not formatted here.** The golden's `ret_1y` is `"8.000000"` while the plan says the stored returns are fractions and the watchlist uses `return_3y_pct`; do not format or convert in this task and list the question under drift.
- Existing names win over the plan's. If `ShellRoute`, `paths`, `cachedFetch` or a helper has another name in the code, use the real one and say so.
- Tests you may touch that another lane wrote: only the three named above (`registry.test.ts`, `paths.test.ts` as listed, `exploreCopy.test.ts` append-only). Any other existing test that fails after your change: stop and report.
- Encoding: UTF-8 only; before reporting run `git diff | grep -n "Ã¢\|â‚¬\|â€"`; it must print nothing (the `→` and `…` characters in existing files are not yours to retype).

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path in this handoff is yours to work around and report, not a reason to stop.

For Claude to run (the checker lane `ex-x2-fe` already exists in `Docs/orchestration/wave-fe-check.sh`):
- `bash Docs/orchestration/wave-fe-check.sh ex-x2-fe test src/features/explore src/shell`
- `bash Docs/orchestration/wave-fe-check.sh ex-x2-fe types`
- `bash Docs/orchestration/wave-fe-check.sh ex-x2-fe lint src/features/explore src/shell`
Expected: everything passes (this is an implementation task); the fixture byte-identity tests run (the goldens are in the base) and pass. Postgres-only tests for the ledger: none.
After H2-7 merges into `batch/x2`: copy `backend/tests/golden/explore/category_funds.json` over `frontend/src/features/explore/fixtures/category_funds.json` and re-run `src/features/explore/fixtures/listFixtures.test.ts`.
