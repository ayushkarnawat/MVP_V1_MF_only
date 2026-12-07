# Navigation shell contract and URL map (v1.6, draft for review)

**Status:** draft v1.2, 2026-10-22. Planning only; nothing is built. v1.2 replaces v1.1; v1 was first committed as 8c13782 (local only).

**What changed in v1.2 (owner's answers to the open decisions, 22 Oct):** router is react-router v7 (O1); **Equity is an expandable group, not a page** (O2 redesigned): its children are Direct Stocks, Mutual Fund, US Stock, and FDs & bonds; clicking Portfolio opens Investments; the selected member is not in the URL (O4); no Planning sub-menu (O5); Liabilities is a placeholder page (O6); Back goes to the last non-Portfolio screen (O9); Profile sections as routes later (O10); Help & Support placeholder (O11). Assumptions made without an explicit answer are marked **(assumed)** in section 10 and should be confirmed.

**What changed in v1.4 (23 Oct 2026, owner's go on the Profile planning; companion documents `2026-10-23-profile-*.md` and the workbook `2026-10-23-profile-planning-decisions-v1.html`):** Profile sections are routes now, not later (O10 reversed). `/profile` redirects to `/profile/personal`; there are seven left-list pages plus Settings children, a hidden `/profile/legacy` (the old Profile, deleted after the new one is accepted) and the existing `/profile/import-health`. All are `app` layout, scope `none`, one route file each. The three reserved paths `notifications`, `preferences` and `security` move under `/profile/settings/`, and `/profile/settings/import-history` is new. Profile does not change any other part of this contract.
**What changed in v1.6 (24 Oct 2026, Mutual Funds page redesign, `Docs/PRDs/PRD-06-Mutual-Funds-Page-Redesign.md`; branch `leapswitch-redesign`):** (1) the route `portfolio-mutual-funds-overlap-compare` is **removed** (the fund-vs-fund comparison is a second state of the Individual Fund page's Overlap tab, not a route); a typed `/portfolio/mutual-funds/overlap/compare` shows the shell's not-found page. (2) The **Individual Fund page** `/portfolio/mutual-funds/funds/:schemeId` has three tabs, Overview, Overlap and Insights; Overlap goes `live` in the Mutual Funds frontend plan T15 (the comparison state has no URL). (3) The temporary `portfolio-mutual-funds-history` route has a stated retirement trigger: when `portfolio-mutual-funds-performance` is `live`, `history` redirects to Performance (Mutual Funds frontend plan T16); the temporary tab strip (Dashboard, History, Analytics) and the "+ Add data" button are removed in the same task. (4) The Mutual Funds in-page menu is the seven tabs Overview, Performance, Allocation, Holdings, Transactions, Overlap, Other Analytics. Nothing else changes; id/path/field changes limited to the removed row, so the shell reviewers' approval under section 9 applies to PR 1's registry only (not yet built).
**What changed in v1.5 (23 Oct 2026, owner's go on the Planning planning; workbook `2026-10-23-planning-scenarios-decisions-v1.html`, decisions L1, A4):** Planning is **one route, `/planning`**, with in-page state (a landing with two cards, a Coming soon state, the scenario list and a scenario's detail). The redirect from `/planning` to `/planning/scenarios` and the `planning-scenarios` route are removed; the legacy `scenarios` mapping now points to `/planning`. The existing Scenarios screen is **restructured in place** under Planning (owner's answer D1 B), so the rule that existing screens are only wrapped does not apply to it. Planning still has no sub-menu and scope stays none. Nothing else in this contract changes.

**Source of truth:** `Docs/Web app UI mockups MFs.pdf` (pp. 2-3 and 9 sidebar; 12-19, 21-26 Portfolio and Mutual Funds; 27-31 Planning and Profile) and the screenshots. Where this contract and an older document disagree, the PDF wins.
**Related:** `2026-10-22-portfolio-snapshot-decisions.html` (decisions L7-L39), `2026-10-22-nav-shell-claude-session-brief.md`, `2026-10-22-nav-shell-architecture.md` (in-depth structure).

**What changed from v1:** mobile is out of scope and removed; the top bar has no avatar; links to pages that are not built yet are disabled by a route `status`; existing screens are wired in unchanged by wrapper files only (O12 closed); the search box has three groups; the landing flow is fixed; light and dark themes only; O3, O7, O8 closed.

## 0. Purpose

The new desktop app has a left sidebar that every page lives inside. Two people build different pages in separate branches, merged by PR into `feat/leapswitch-staging`. This contract fixes four things every page plan and PR can rely on: **(1)** the URL map, **(2)** the route module (one small file per page), **(3)** what the shell gives every page, **(4)** the rules for editing and changing it. It is not the shell implementation plan (a separate, single plan for the whole shell) and says nothing about page contents.

## 1. Scope

**The shell owns:** the router and route registry; the desktop left sidebar (two modes) and top bar; the family-or-member scope (state that today lives in `MainDashboardFlow`); the member banners and Complete profile dialog that `MainDashboardFlow` shows today; a standard page layout and loading, empty, error and not-found states; the shared "Mira, coming soon" popup; a test helper.
**Unchanged and outside the shell:** sign-up, login, onboarding, the re-consent gate, the pending-deletion screen, the maintenance banner, the print and legal pages (`main.tsx` sends those around `App`).
**Out of scope in this phase (decisions L29, L30):**
- **Mobile.** Nothing on mobile is touched: not the bottom bar, not routes, not design. The router is mounted only in the desktop branch, after the existing gates.
- **Existing screens** (Dashboard, History, Analytics, Scenarios, Profile, import) are not changed, rebuilt or split (exception from v1.5: Scenarios is restructured in place under Planning by the owner's decision). The shell may only wrap them unchanged (section 6).
**Themes:** light and dark only (decision L33). No other accessibility rules in this phase.

## 2. Facts checked in the code (2026-10-22)

- Today's desktop app has a **top navigation bar** (`features/dashboard/NavigationShell.tsx`), with tabs Dashboard, History, Analytics, Scenarios, Profile. The active tab is React state plus `window.history.state.unifolioTab`.
- **No router library** is installed (React 19, Vite 8, Tailwind 3.4, `lucide-react` for icons).
- Family-or-member state (`viewMode`, `selectedMemberId`, members, raw members) lives in `MainDashboardFlow`. One member starts in member mode; several start in aggregate mode.
- "Add data" (CAS import) is a full-screen mode inside `MainDashboardFlow`; a dev screen `ImportHealth` is reached from Profile.
- Theme tokens are CSS variables in `src/styles/tokens.css` (`--color-bg`, `--color-surface`, `--color-ink`, `--color-text-secondary`, `--color-border`, `--color-accent`, `--color-positive`, `--color-negative`, `--color-warning`).
- Hosting already supports real URLs: Caddy uses `try_files {path} /index.html`; CloudFront maps 403 and 404 to `/index.html`.
- The PDF's mockup *images* for Portfolio, Planning and Profile still draw the older sidebar; the PDF *text* (pp. 3 and 9) gives the new one. This contract follows the text.

## 3. Navigation model

```
Level 1  Main sidebar          Home | Portfolio | Liabilities | Planning      (footer: Profile | Help & Support)
Level 2  Portfolio mode        [Back] | Investments | Equity v | Debt | Gold | Real Estate | Others   (same footer)
                               Equity v expands in place: Direct Stocks | Mutual Fund | US Stock | FDs & bonds
Level 3  In-page menus         belong to the page (for example the Mutual Funds tabs); not the shell
```

- **Main mode** is shown on every route except those under `/portfolio`; **Portfolio mode** on every route under `/portfolio`, with a **Back** row on top.
- **Back (O9):** the last non-Portfolio screen the user was on; default `/home`. Remembered for the session.
- **Portfolio entry:** clicking Portfolio in the main sidebar opens `/portfolio`, the Investments page, and switches to Portfolio mode.
- **Scope rule (v1.2, revised after the Left Panel Plan answers):** every page change shows **Family Combined** (owner's answer B1, "reset to Family Combined everywhere", confirmed 23 Oct). Opening any Portfolio page, whatever view Home was in, and moving to any other page, including between Portfolio pages, resets the scope to Family Combined. **Exception (confirmed 23 Oct):** moving between the in-page tabs of one page, for example Mutual Funds Overview to Holdings, keeps the picked member. "Same page" means the previous and next routes belong to the same sidebar row: each route is traced up its `parentId` chain to the nearest route that has a sidebar row, and if both reach the same row the reset is skipped. A member picked on a page stays picked while the user moves between that page's tabs. The rule applies to households with several members; a single member stays in member mode as today. A refresh on the same page keeps the pick for the browser-tab session. The rule lives in `useScope()`.
- **Equity group:** Equity has a small expand arrow. Clicking it (or the label) expands or collapses the list; it never navigates, because Equity is not a page. Its children are real routes. The group opens by itself when the current path is one of its children; otherwise it keeps whatever the user last chose, remembered for the session. The user may also collapse it while one of its pages is open; it opens again the next time navigation lands on one of its pages (owner decision, 25 Oct 2026). A typed `/portfolio/equity` redirects to `/portfolio/mutual-funds`.
- **Active item:** the path equals the item's path or starts with it plus `/`. Investments is active only on `/portfolio` itself. Everything under `/portfolio/mutual-funds` highlights **Equity > Mutual Fund**, and the Equity group shows as active whenever one of its children is.
- The footer (Profile, Help & Support) is the same in both modes. No collapsed sidebar in v1.

| Mode | Order | Label | Path | Icon (proposed; confirm in the installed lucide-react) |
|---|---|---|---|---|
| main | 1 | Home | `/home` | `Home` |
| main | 2 | Portfolio | `/portfolio` | `Briefcase` |
| main | 3 | Liabilities | `/liabilities` | `Receipt` |
| main | 4 | Planning | `/planning` | `Target` |
| footer | 1 | Profile | `/profile` | `User` |
| footer | 2 | Help & Support | `/help` | `CircleHelp` |
| portfolio | 0 | Back | last non-Portfolio screen | `ArrowLeft` |
| portfolio | 1 | Investments | `/portfolio` | `LayoutGrid` |
| portfolio | 2 | Equity (expandable group, no page) | `/portfolio/equity` redirects to `/portfolio/mutual-funds` | `TrendingUp` |
| portfolio, child of Equity | 2.1-2.4 | Direct Stocks, Mutual Fund, US Stock, FDs & bonds | `/portfolio/equity/direct-stocks`, `/portfolio/mutual-funds`, `/portfolio/equity/us-stocks`, `/portfolio/equity/fds-bonds` | `ChartCandlestick`, `ChartPie`, `Globe`, `PiggyBank` (proposed; all four exist in lucide-react 0.475.0, checked 22 Oct) |
| portfolio | 3-6 | Debt, Gold, Real Estate, Others | `/portfolio/debt`, `/gold`, `/real-estate`, `/others` | `Landmark`, `Coins`, `Building2`, `Shapes` |

**Top bar (search is on hold, decision L46, owner-approved note 23 Oct: the box keeps its place but nothing is built or planned for search now):** a search box, Ask Mira, the family selector, the theme toggle. The family selector is one dropdown (Family Combined first, then each member), hidden on pages with `scope: "none"` (owner answers SF4, SF5, 23 Oct). Until the Investments page ships its own Add Investment control, a temporary "+ Add data" button sits beside Ask Mira (owner answer SF3, 23 Oct; removed later with a contract change note). **No avatar** (decision L31); Profile is in the sidebar footer. Search (decision L39) is one box with a dropdown of three groups: Your funds, All funds, Ask Mira. In the shell's first version the box opens the shared "Mira, coming soon" popup; the real search (a new `GET /funds/search` endpoint plus the dropdown) is a follow-up PR whose owner is to be agreed. Its behaviour is specified in the Portfolio Snapshot workbook (G2 reply). **Search is on hold (decision L46, 23 Oct):** the box keeps its place in the top bar and opens the popup; nothing is planned or built for real search.

## 4. URL map

All paths are final for v1.2. A placeholder ("Coming soon") exists at every path from the shell's first merge.

| Route id | Path | Menu | Layout | Who / when | Existing screen (wrapped unchanged) |
|---|---|---|---|---|---|
| `root` | `/` | none | n/a | redirect to `/home` | n/a |
| `home` | `/home` | main 1 | app | Portfolio Snapshot (Aditi) | none (placeholder until built) |
| `portfolio` | `/portfolio` | main 2; "Investments" in Portfolio mode | app | Portfolio phase | none |
| `portfolio-equity` | `/portfolio/equity` (group node, `kind: "group"`; no page, `redirectTo: /portfolio/mutual-funds`) | Portfolio mode 2 (expandable group) | app | shell | n/a |
| `portfolio-equity-direct-stocks`, `portfolio-equity-us-stocks`, `portfolio-equity-fds-bonds` | `/portfolio/equity/<direct-stocks\|us-stocks\|fds-bonds>` | child of Equity | app | placeholders | none |
| `portfolio-debt`, `-gold`, `-real-estate`, `-others` | `/portfolio/<debt\|gold\|real-estate\|others>` | Portfolio mode 3-6 | app | placeholders | none |
| `portfolio-mutual-funds` | `/portfolio/mutual-funds` | child of Equity ("Mutual Fund"); also linked from the Investments page | app | Portfolio phase | **Dashboard** (`DashboardView`) |
| `portfolio-mutual-funds-performance`, `-allocation`, `-holdings`, `-transactions`, `-overlap` | `/portfolio/mutual-funds/<performance\|allocation\|holdings\|transactions\|overlap>` | in-page menu | app | placeholders | none |
| `portfolio-mutual-funds-analytics` | `/portfolio/mutual-funds/analytics` | in-page menu ("Other Analytics") | app | existing | **Analytics** (`AnalyticsView`) |
| `portfolio-mutual-funds-history` | `/portfolio/mutual-funds/history` | none (temporary; redirects to Performance once that is `live`, v1.6) | app | existing | **History** (`HistoryView`) |
| `portfolio-mutual-funds-fund` (+ `/overlap`, `/insights`) | `/portfolio/mutual-funds/funds/:schemeId` | none | app | placeholders | none |
| `liabilities` | `/liabilities` | main 3 | app | placeholder | none |
| `planning` | `/planning` | main 4 | app | **Planning** (landing with two cards; Plan your future is Coming soon; Explore market scenarios shows the scenario list; a scenario's detail opens below the list; all by in-page state, restructured from `ScenariosScreen`) | none |
| `profile` | `/profile` | footer 1 | app | redirect to `/profile/personal` | none |
| `profile-personal` | `/profile/personal` | none | app | new (Profile) | Personal Information |
| `profile-family` | `/profile/family` | none | app | new (Profile) | Family Members |
| `profile-connected-accounts` | `/profile/connected-accounts` | none | app | new (Profile), Coming soon | Connected Accounts |
| `profile-settings` | `/profile/settings` | none | app | new (Profile) | Settings |
| `profile-settings-notifications`, `-preferences`, `-security` | `/profile/settings/<notifications\|preferences\|security>` | none | app | new (Profile), Coming soon | none |
| `profile-settings-import-history` | `/profile/settings/import-history` | none | app | new (Profile) | existing `ImportHistorySection` |
| `profile-subscription` | `/profile/subscription` | none | app | new (Profile) | Subscription & Billing |
| `profile-tax` | `/profile/tax` | none | app | new (Profile), Coming soon | Tax Information |
| `profile-data-privacy` | `/profile/data-privacy` | none | app | new (Profile) | Data & Privacy |
| `profile-legacy` | `/profile/legacy` | none | app | existing, hidden; deleted after the new Profile is accepted | **Profile (old)** (`ProfileView`) |
| `profile-import-health` | `/profile/import-health` | none | app | existing dev screen | `ImportHealth` |
| `help` | `/help` | footer 2 | app | placeholder | none |
| `import` | `/import?member=<memberId>` | none | **focus** (no sidebar) | existing | the "Add data" mode (`ImportFlow`) |
| `not-found` | `*` | none | app | shell | none |

- The Mutual Funds in-page menu (Overview, Performance, Allocation, Holdings, Transactions, Overlap, Other Analytics) is built by that page's owner; its paths are fixed here so they can be linked.
- **Profile sections (v1.4):** the paths in the registry rows above. Profile is not scoped (`scope: none`) and shows no member banners. Settings holds Notifications, Preferences and Security (Coming soon pages) and Import History (the existing list); the staging-only Import health link sits at the foot of Settings. Details: `2026-10-23-profile-functionality-backend-spec.md`.
- **Instrument routes (O2, v1.2):** the Equity children are routes in their own right (Mutual Fund keeps `/portfolio/mutual-funds` so existing mappings do not move). Equity itself has no page: a typed or bookmarked `/portfolio/equity` redirects to `/portfolio/mutual-funds`. The Investments page may still show instrument shortcuts, linking through `paths`.
- **Legacy mapping:** `dashboard` is `/portfolio/mutual-funds`; `history` is `/portfolio/mutual-funds/history`; `analytics` is `/portfolio/mutual-funds/analytics`; `scenarios` is `/planning` (from v1.5); `profile` is `/profile` (redirects to `/profile/personal` from v1.4; the old screen is at `/profile/legacy`).

## 5. The route module

**One file per page in `frontend/src/shell/routes/`, named `<route-id>.route.tsx`. Adding a page means adding or replacing a file; nobody edits a shared file.** The shell builds the sidebar, the top bar links and the router by scanning that folder with `import.meta.glob`.

```ts
export interface ShellRoute {
  id: string;                          // unique, kebab-case; equals the file name stem
  path?: string;                       // from the URL map; a group node (Equity) has one only so a typed URL redirects (redirectTo)
  kind?: "page" | "group";             // "group" = expandable menu node, no page (default "page")
  label: string;
  modeLabel?: string;                  // label in Portfolio mode (e.g. "Investments" for "Portfolio")
  modeIcon?: LucideIcon;               // icon in Portfolio mode (additive, shell PR 1)
  icon: LucideIcon;
  section: "main" | "portfolio" | "footer" | null;   // null = not in the menu
  order: number;
  parentId?: string;
  layout: "app" | "focus";             // "focus" = full screen, no sidebar (import)
  scope: "family-or-member" | "none";
  status: "live" | "placeholder";      // placeholder = links to it render disabled
  title: string;
  page: () => Promise<{ default: ComponentType }>;   // lazy
  redirectTo?: string;
}
```

- **Placeholders:** the shell PR creates a file for every row of section 4. An owner replaces `page` and flips `status` to `live`. They do not change `path`, `id`, `label`, `icon`, `section` or `order` without section 7.
- **Disabled links (decision L32):** a link to a `placeholder` route renders greyed with a "Coming soon" tooltip, and switches on by itself when the route goes `live`. No page edit is needed.
- **A contract test** fails if two routes share an id or path, a URL-map path has no file, a parent is missing, or a menu item lacks an icon or label.

## 6. What the shell gives every page

1. **`useScope()`**: `{ viewMode: "aggregate" | "member"; memberId; members; selectedMember?; scopeKey; setMember(id); setAggregate(); refreshMembers() }`. Defaults keep today's rule. It also applies the scope rule (section 3): Family Combined on every page change except moves between the in-page tabs of one page, with a refresh keeping the pick for the session.
2. **`<PageLayout title subtitle actions tabs? />`**: the standard page header and content area.
3. **`paths`**: typed link builders; pages must link through them, never hard-coded strings.
4. **`<AppLink>` and `useAppNavigate()`**, including disabled links.
5. **`useImport()`**: `openImport(memberId?)`.
6. **`<PageState loading | error | empty />`** and **`<MiraComingSoonDialog />`**.
7. **`renderInShell(ui, { path, scope })`** from `shell/testing`.
8. Theme variables from `tokens.css`; light and dark both work.

**Existing screens (decision L38):** each gets a thin wrapper route file that reads the scope and renders the unchanged component with the props `MainDashboardFlow` passes today. Nothing inside the screens is edited. **Temporary (owner answer SF2, 23 Oct):** the Dashboard, History and Analytics wrappers also draw a small tab strip (Dashboard, History, Analytics) above the unchanged screen, so History and Analytics stay reachable until the Mutual Funds owner ships the real in-page menu; the strip is then removed with a contract change note.

## 7. Guarantees, rules and changes

- Deep links, refresh, back and forward work on every path. An unknown path shows the shell's not-found page.
- **Landing (decision L35):** after login, authentication then `/home`. After sign-up: authentication, onboarding, CAS upload, then `/home`.
- Member banners (PAN conflict, profile nudge) appear above page content for a single selected member on `family-or-member` pages, except Profile, as today.
- **Page owners** may add or replace their own route files and their own feature folders. They may not edit anything else under `frontend/src/shell/`. A shell change is its own small PR labelled `shell-contract`.
- **Changing the contract:** changes may be made at any time with a notice to both owners and a change-log line (owner's answer D4, 22 Oct). Every page plan states the version it assumes. A change to a path, id, field meaning or the scope hook's shape also needs the shell reviewers' approval under section 9, and the notice must say which pages it affects.
- **Change log:** v1.9 (2026-12-07, Explore, approved by the owner, option A): a new main row `explore` (`/explore`, label Explore, `Compass`, section main, order 3, layout app, scope family-or-member, status placeholder until its page is built; Liabilities moves to order 4 and Planning to order 5); hidden child routes `explore-search` (`/explore/search`) and `explore-fund` (`/explore/funds/:schemeId`), later Explore pages added as hidden children by their own release; the sidebar stays in main mode under `/explore/...`; the Explore row shows as soon as release 1 is deployed; no field is added to the route module, the scope hook, `PageLayout` or the top bar; the old `portfolio-mutual-funds-overlap-compare` route and the top-bar search stub are not touched by Explore (reconciliations in `2026-12-07-nav-shell-contract-v1.9-explore-note.md`). v1.8 (2026-11-23, Batch K): `PageLayout` gains an optional `search` slot drawn before `actions` (no change for pages that do not pass it); the top bar loses its read-only Search box and is re-arranged with the approved look (Ask Mira pill at the left; family selector, + Add data, divider, theme toggle at the right); logout also clears the search state and the GET cache; a one-time `searchIntent` router state key may set the family-or-member scope (T05); no path, id or scope-hook field changed (the optional `scopeJump` field is added to the scope value). v1.4 shipped (2026-10-27): the Profile front end (PR-A frame and Coming soon pages, PR-B Personal, Settings, Import History and Subscription, PR-C Family and Data & Privacy, plus the ASKS-FE-P follow-up) is built and merged into `leapswitch-redesign` through integration PR #24; the 14 Profile routes are live, `/profile/personal` is the new page and the old screen is only at `/profile/legacy`; no path, id, field or scope-hook shape changed from v1.4 as written. Optional additive fields from backend pass 3 (PRs #20 to #23) do not touch this contract. Pending: the manual check (plan T8) and retiring the old Profile (plan T10, the owner's go). Earlier entries follow. Shell PR 2 shipped (2026-10-25, branch `feat/shell-nav-switch`, no version change; no path, id, field or scope-hook shape changed): the family-or-member scope moved out of `MainDashboardFlow` into `ScopeProvider` and `ImportProvider` (remembered for the session, reset rule as in section 3); wrapper routes are live for `portfolio-mutual-funds`, `portfolio-mutual-funds-analytics`, `portfolio-mutual-funds-history`, `planning` (Scenarios), `profile`, `profile-personal`, `profile-import-health` and `import`; `App.tsx` renders `ShellRoot` for ready desktop users, so `/home` shows the Coming soon page, and `MainDashboardFlow`, `NavigationShell` and `DashboardPlaceholder` are deleted (30 of their tests ported, one retired: the top-bar Family/Per Member toggle, replaced by the scope selector). **Temporary pieces:** the Dashboard/History/Analytics tab strip (`TemporaryMfTabs`) and the top-bar "+ Add data" button; both go with the Mutual Funds frontend plan T16 (see v1.6). `shell-tokens.css` is now imported by `ShellRoot` (it was missing from the built app until review found it). **Owner decision, same day (a clarification, no path, id or field changed):** the Equity group may be collapsed while one of its pages is open, and reopens when navigation lands on one of its pages again (section 3). **Behaviour added by review, no contract change:** the saved scope remembers its page, so opening a different sidebar row by address bar resets it like any other row change; an import notice is shown only to the user it was written for. **Accepted limitation:** an import notice, which lives in history state (decision 6), can reappear on a Back press two or more steps later; revisit in the Home/Portfolio integration run I1. v1.7 (2026-10-24): additive optional `modeIcon` field on the route module (icon shown in Portfolio mode, used for Investments); no path, id or scope changed. v1.6 (2026-10-24): `overlap-compare` route removed; Individual Fund tabs Overview/Overlap/Insights; `history` retirement trigger and removal of the temporary tab strip and "+ Add data" button tied to the Mutual Funds frontend plan T16 (details at the top of this file). v1 (2026-10-22): first version. v1.1 (2026-10-22): mobile out of scope, no avatar, route status, wrapper files, three-group search, landing flow. v1.2 (2026-10-22): Equity becomes an expandable group with four children, `kind: "group"` and optional `path` added to the route module, `/portfolio/equity` removed, react-router v7 confirmed, open decisions answered. v1.2 note (2026-10-23): search noted as on hold (L46); no path, id or field changed. v1.2 revised (2026-10-22, before anything was pushed, after the Left Panel Plan answers): `/portfolio/equity` is a redirect to `/portfolio/mutual-funds`; child icons added; Portfolio scope rule; router pinned to `^7.18.4`; two-PR delivery and CODEOWNERS review; contract changes allowed with a notice. v1.3 (2026-10-23, Portfolio home page plan, both owners notified): import completion (`importDoneTarget()`) now also recognises `/portfolio` as a valid stored origin and returns there with the notice, instead of always `/portfolio/mutual-funds`; every other origin (Dashboard, Analytics, the temporary top-bar button) is unchanged, still always `/portfolio/mutual-funds`, preserving the existing `MainDashboardFlow` "switch back to the Dashboard tab" behaviour those origins already rely on. Affects `shell-flows.md` §6 and `shell-functionality-backend-spec.md` §7; the PR1/PR2 route map, ids and scope hook are untouched, so no shell-reviewer approval under section 9 is triggered.

## 8. Template for every page plan

```
## Shell integration (contract v1.2)
- Route id / path: <id> / <path>   (from the URL map; do not invent paths)
- Menu: <main n | portfolio mode n | footer n | none>, label, icon, parent
- Layout: <app | focus>      Scope: <family-or-member | none>
- How it registers: replaces frontend/src/shell/routes/<id>.route.tsx and sets status "live"
- Uses from the shell: useScope(), PageLayout, paths, PageState, MiraComingSoonDialog (only what applies)
- Must not touch: anything under frontend/src/shell/ except its own route file
- Depends on: the nav-shell PR (contract v1.2); until merged, this plan assumes it as written
- Tests: mounted with renderInShell(...)
- Links to other pages: only through paths.*; links to placeholder pages are disabled automatically
```

## 9. Branches and PRs

The shell is delivered in two PRs (owner's answer D1, 22 Oct). **PR 1** `feat/shell-nav`: router, registry, sidebar, top bar frame, placeholders and tests, not yet switched on. **PR 2**: the scope move, the wrapper files for existing screens and the `App.tsx` switch. Every change under `frontend/src/shell/` needs review by both owners, enforced with a `CODEOWNERS` file naming `@ayushkarnawat` and `@aditi-unifolio` (D2, SD1). PR 1 merges first into `feat/leapswitch-staging`. Then, branched from updated staging: `feat/home-snapshot` and `feat/portfolio-<page>` for each page; each touches only its own route file and feature folder. A page may start stacked on `feat/shell-nav` before it merges, then retarget.

## 10. Decisions on the open questions (answered 22 Oct)

O1 router: **react-router v7, `^7.18.4`** (one new dependency; v8.5 needs Node 22.22 and our CI and deploy script use Node 20; a v8 and Node 22 upgrade is a later task). O2 portfolio menu: **Equity is an expandable group, not a page**; children Direct Stocks, Mutual Fund, US Stock, FDs & bonds; Portfolio opens Investments. O4 scope in the URL: **no**; shell state, remembered per session; only `/import` carries `?member=`. O5 Planning sub-menu: **none**. O6 Liabilities: **a placeholder page "Liabilities"** (assumed placeholder; confirm if it is to be built now). O9 Back: **the last non-Portfolio screen** (default `/home`). O10 Profile sections as routes: **now (v1.4), see the v1.4 note**. O11 Help & Support: **placeholder for now**.

**Confirmed by the owner (Left Panel Plan, 22 Oct):** FDs & bonds sits under Equity as listed; Debt, Gold, Real Estate and Others are plain greyed links with no children; Equity opens on child pages and otherwise remembers its last state; a typed `/portfolio/equity` redirects to `/portfolio/mutual-funds`; the scope rule above (Family Combined on every page change, except between the in-page tabs of one page); a shared Coming soon page for greyed URLs; the logo goes to `/home`; basic keyboard and screen-reader semantics only; Back remembers only live screens with the normal layout, otherwise `/home`.

**Still to confirm:** nothing. **Decided 23 Oct (Shell Design Workbook):** the landing is `/home` and it shows the Coming soon page until the Home PR sets its status to live (everything is staged together at the end, after every page is built); the active row follows the palette (dark label, 2 px green bar); the shell uses its own `--shell-*` colour tokens from the palette and `tokens.css` is untouched; the sidebar surface, disabled-row colour and label font follow the palette; the import screen's Back link returns to the screen it was opened from, default `/portfolio/mutual-funds`.

**Decided 23 Oct (Portfolio home page plan, v1.3):** import *completion* (`onDone`, not just Back) also returns to the screen it was opened from when that screen is the Portfolio home page (`/portfolio`) — otherwise completion keeps the v1.2 behaviour and always targets `/portfolio/mutual-funds`. This replaces the earlier "completion always goes to `/portfolio/mutual-funds`, never the origin" rule only for the new `/portfolio` origin, which did not exist when that rule was written; Dashboard- and Analytics-originated imports are unaffected because the old rule was deliberately matching `MainDashboardFlow`'s existing "switch back to the Dashboard tab" behaviour for those two, and that is still correct for them.

**Confirmed 23 Oct:** (a) the slug `direct-stocks` for the Direct Stocks child (an earlier workbook used `stocks`). (b) the "same page" test for the tab exception uses the shared sidebar row (section 3), so a fund page (`/portfolio/mutual-funds/funds/:schemeId`) opened from a Mutual Funds tab keeps the picked member, because both belong to the Mutual Funds row.

**Closed earlier:** O3 (`/mobile` handling: mobile untouched), O7 (mobile bar: out of scope), O8 (collapsible sidebar: not in v1), O12 (existing screens: wrapper files only, decision L38).
