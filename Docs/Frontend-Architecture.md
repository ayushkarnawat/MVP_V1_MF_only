# Frontend Architecture: Unifolio

**Status:** Current
**Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099)
**Owner lane:** L7 (documentation refresh, 18 Dec 2026)
**Related:** [App Flow](PRDs/App-Flow-Unifolio.md) (every route and guard), [Design Schema](PRDs/Design-Schema-Unifolio.md) (tokens and components), [TDD](PRDs/TDD-Unifolio.md) (system architecture), [API Reference](API-Reference.md), [Configuration Reference](Configuration-Reference.md), [Operations and Deployment](Operations-and-Deployment.md), [Testing Strategy](Testing-Strategy.md), [Frontend Execution Specification](frontend_execution.md) (workflow rules).

This is the engineering view of `frontend/`. It says how the web client is built, where things live and which rules the code enforces by test. Every claim was read from the code at the commit above.

---

## 1. What the frontend is

One Vite + React + TypeScript project (`frontend/`) that builds **two separate single-page apps** plus a set of server-rendered-by-browser print routes:

| Build | Entry | Output | Served at | Purpose |
|---|---|---|---|---|
| Customer app | `frontend/index.html` -> `src/main.tsx` | `frontend/dist` | the main site (staging: `ls-redesign.unifolio.in`) | Everything a customer sees: sign-up, onboarding, Home, Portfolio, Explore, Planning, Profile, Contacts, Notifications, the print routes, the mobile layer |
| Admin app | `frontend/admin.html` -> `src/admin/main.tsx` | `frontend/dist-admin` | `admin.unifolio.in` | Staff console (jobs, flags, users, privacy requests, scorer review and so on). Config: `frontend/vite.admin.config.ts`. Dev server proxies `/admin/api` to `127.0.0.1:8000` |

Both are served as static files by Caddy with an SPA fallback (`try_files {path} /index.html` for the customer sites, `/admin.html` for the admin site). See `deploy/leapswitch/Caddyfile` and `docker-compose.yml` (`MAIN_FRONTEND_DIST`, `REDESIGN_FRONTEND_DIST`, `ADMIN_FRONTEND_DIST`). There is no server-side rendering and no Node server in production.

The customer app also contains a **mobile layer** (`src/mobile/`), a separate set of screens shown on narrow viewports. It is described in [section 12](#12-the-mobile-layer).

---

## 2. Stack and versions

From `frontend/package.json` (caret ranges; the lock file is `package-lock.json`):

| Area | Library | Version range |
|---|---|---|
| UI | React, React DOM | ^19.2.8 |
| Language | TypeScript | ~6.0.2 |
| Bundler / dev server | Vite, `@vitejs/plugin-react` | ^8.2.0, ^6.0.4 |
| Routing | `react-router` (BrowserRouter, declarative routes) | ^7.18.4 |
| Styling | Tailwind CSS 3, `tailwindcss-animate`, PostCSS, Autoprefixer, plus CSS custom properties and CSS Modules | ^3.4.19 |
| UI primitives | Radix UI (`dialog`, `label`, `popover`, `select`, `slot`, `tabs`, `tooltip`), `class-variance-authority`, `clsx`, `tailwind-merge` (the shadcn/ui pattern; `components.json` is present) | see file |
| Icons | `lucide-react` | ^0.475.0 |
| Charts | In-house chart kit in `src/components/ui/charts/` built on `@visx/group`, `@visx/responsive`, `@visx/shape`, `d3-shape` | visx ^4.0.1-alpha.0 |
| Animation | `motion` (Framer Motion successor), `gsap`, `@number-flow/react` (animated numbers) | ^12.43.0, ^3.15.0, ^0.5.14 |
| Rich text (Journal) | TipTap 3 (`@tiptap/core`, `react`, `starter-kit`, `extension-image/link/mention/placeholder/table/task-item/task-list`, `pm`) | pinned 3.34.0 |
| Tests | Vitest 4, jsdom, Testing Library (`react`, `jest-dom`) | ^4.1.10 |
| Lint | `oxlint` | ^1.75.0 |

Notes:
- `components.json` lists a `@bklit` registry from which chart parts were originally taken, but **no Bklit package is a dependency**: the chart kit is source code in this repo.
- There is no global state library (no Redux, Zustand, React Query or SWR). See [section 5](#5-state-management).
- Money is never held as a JavaScript float. See [section 15](#15-numbers-and-money).

### Scripts (`package.json`)

| Script | Command | Use |
|---|---|---|
| `dev` | `vite` | customer app dev server |
| `dev:admin` | `vite --config vite.admin.config.ts` | admin app dev server |
| `build` | `tsc -b && vite build` | customer production build |
| `build:admin` | `tsc -b && vite build --config vite.admin.config.ts` | admin production build |
| `lint` | `oxlint` | lint |
| `test` | `vitest run` | all unit and component tests |
| `preview` | `vite preview` | serve a build locally |

The release gate used on staging (from the 17 Dec deploy guide) is `npx tsc -b && npx oxlint src && npx vitest run`, run from WSL.

---

## 3. Folder layout

```
frontend/
  index.html            customer app shell (fonts, theme bootstrap script)
  admin.html            admin app shell (with a 5-second "why is this blank" diagnostic)
  vite.config.ts        customer config (alias "@" -> src)
  vite.admin.config.ts  admin config (input admin.html, outDir dist-admin, /admin/api proxy)
  vitest.config.ts      jsdom, globals, setupFiles, 15 s test timeout
  tailwind.config.js    token-backed colours, fonts, radii, shadows, motion durations
  components.json       shadcn/ui config
  .oxlintrc.json        lint rules
  tsconfig.app.json     app compiler options (see section 14)
  e2e/admin-smoke.mjs   headless-Chromium smoke test of the built admin bundle
  fidelity/             throwaway screen-vs-mockup comparison harness (never in a release build)
  public/               favicons, brand logos, illustrations, tutorial and vault-tutorial media, email assets
  src/
    main.tsx            customer entry: picks print routes, legal pages, undo pages, or <App/>
    App.tsx             auth gate, mobile/desktop split, re-consent gate
    index.css           Tailwind layers, global resets, type utility classes
    styles/             tokens.css, palette-tokens.css, auth-tokens.css, guard test
    shell/              desktop application shell (see section 6)
    features/           one folder per product feature (27 folders, section 7)
    components/         shared components used by several features (section 8)
    lib/                pure helpers, API client, formatting, flags (section 9)
    print/              the PDF print templates and routes (section 11)
    mobile/             the mobile layer (section 12)
    admin/              the admin app (section 10)
    types/              ambient types (Google Identity Services, shared QA types)
    assets/             bundled images
    test/, tests/       shared test helpers and fixtures
```

### `src/features/` (27 folders)

`analytics`, `assets-shared`, `auth`, `contacts`, `dashboard`, `dev`, `explore`, `export`, `folio-health`, `fund-scores`, `gold`, `history`, `home`, `import`, `individual-fund`, `journal`, `legal`, `mutual-funds`, `notifications`, `planning`, `portfolio`, `profile`, `profile-v2`, `real-estate`, `scenarios`, `site-banner`, plus the guard test `no-legacy-scorer.guard.test.ts`.

Which ones are routed on desktop: `home`, `portfolio`, `mutual-funds`, `individual-fund`, `explore`, `planning`, `gold`, `real-estate`, `assets-shared`, `journal`, `contacts`, `notifications`, `folio-health`, `profile-v2`, `import`, `history`, `auth`, `legal`. `dashboard`, `analytics`, `scenarios` and `profile` hold the older (pre-shell) screens: the mobile layer and some print routes still use them, and `ShellRoot` no longer routes to `dashboard`, `analytics` or `scenarios` (their wrapper files in `src/shell/wrappers/` are not referenced by any route). `dev` holds the import-health developer tool, shown only when the backend says dev tools are on.

---

## 4. Boot sequence and top-level routing

`src/main.tsx` chooses what to mount from `window.location.pathname` **before** React Router exists. In order:

1. `/print/report` -> `PrintReport` (the PDF report template).
2. `/print/document` -> `DocumentPrint` (single-document PDFs such as the tax report).
3. paths starting `/print/analytics` -> `PrintAnalyticsView` (the older Analytics PDF, token in the query string).
4. `/legal/terms`, `/legal/privacy` -> a public `LegalPage` (no login; `features/legal/LegalPage.tsx`).
5. `/undo-head-change` -> `UndoHeadChangePage`; `/reverse-contact-change` -> `ReverseContactChangePage` (links in security emails, no login).
6. anything else -> `App`.

`src/App.tsx` then runs the **auth gate** (full table in [App Flow](PRDs/App-Flow-Unifolio.md)):

- development build only: `/dev/auth-screens` -> `DevIndex`, a catalogue of the sign-up/log-in screens (`devIndexGuard.ts`).
- wraps everything in `AuthProvider` and shows `MaintenanceBanner`.
- `loading` -> spinner. `me.pending_deletion` -> `PendingDeletionScreen` (reactivate or wait).
- mobile viewport (width < 768 px, or a `/mobile` path or `#/mobile` hash) -> mobile landing, then auth and onboarding, then `MobileRoot`.
- desktop: no `me` -> `AuthEntryFlow`; `me` but `onboarding_completed` false -> `OnboardingFlow`; otherwise `ReconsentGate` wrapping `ShellRoot`.

`ShellRoot` mounts `BrowserRouter`, `ScopeProvider`, `ImportProvider` and `ShellRoutes`. The customer shell is the only place React Router is used for the customer app; the admin app has its own `BrowserRouter`.

---

## 5. State management

There is no store. State lives in four places:

| Kind | Where | Examples |
|---|---|---|
| Session and account | `AuthContext` (`src/features/auth/AuthContext.tsx`) | `token`, `me` (the `/auth/me` response: onboarding step, consent state, head-of-family state, `flags`), `login`, `logout`, `refreshMe`, `requestAccountDeletion`, `reactivateAccount`, contact-change calls |
| Whose data is on screen | `ScopeProvider` (`src/shell/scope/`) | `viewMode` ("aggregate" or "member"), `memberId`, `members`, `scopeKey`, `scopeJump`, `userId`, `flags`. Stored in `sessionStorage` under `unifolio.shell.scope` with the last path. A reset rule (`resetRule.ts`) returns to the family view when the user moves to a different sidebar row of a family-or-member page and the household has more than one member |
| Add-data entry | `ImportProvider` (`src/shell/nav/ImportProvider.tsx`) and `ImportContext` | `openImport(memberId?)`: opens the member picker (family view, 2+ members) or navigates to `/import` with `origin` in router state |
| Server data for a page | per-feature hooks | `useMfSection`, `useFundSection`, `useHomeSection`, `usePortfolioSection`, `useExploreSection`, `useFreshness`, `useExportJob`, `useReportJob`. Each keeps `loading / data / unavailable / error` plus a `retry`, cancels with `AbortController` on scope or path change |
| Browser storage | small, named keys | token `unifolio_session_token` (localStorage); theme `unifolio_theme` (localStorage, `light` or `dark`); scope `unifolio.shell.scope` and Back target `unifolio.shell.back` (sessionStorage); search recents, compare tray, CAS resume step, pending import file, onboarding history |

`logout` clears the token, the search index and recents, the compare tray and the GET cache, then resets the URL (`AuthContext.tsx`).

Server data is **not** mirrored into global state. A page fetches what it shows, keyed by scope.

---

## 6. The desktop shell (`src/shell/`)

| Part | Path | What it does |
|---|---|---|
| Route registry | `shell/registry/` (`types.ts`, `buildRegistry.ts`, `RegistryContext.tsx`) | Every page is a file `shell/routes/<id>.route.tsx` exporting a `ShellRoute` (id, path, label, icon, `section` main/portfolio/footer/null, `order`, `parentId`, `layout` app/focus, `scope` family-or-member/none, `status` live/placeholder, lazy `page`, optional `redirectTo`). `buildRegistry()` globs the folder; `validateRegistry()` checks duplicate ids and paths, file stem equals id, parents exist, groups have a redirect target, no redirect cycles |
| Route table | `shell/routes/` | 67 route files (catalogue in App Flow) |
| Layouts | `shell/layout/` | `AppLayout` (sidebar, top bar, freshness bar on Home, member banners, `PageBoundary` with `Suspense`), `FocusLayout` (the Add data page: Back, member chip, theme toggle, no sidebar), `NotFoundPage`, `PlaceholderPage` |
| Navigation helpers | `shell/nav/` | `paths.ts` (typed path builders, the **only** place a URL string is written), `resolve.ts` (match a pathname to a route the way the router does, incl. encoded paths), `AppLink`, `useAppNavigate` (both refuse to go to a placeholder), `modeMemory.ts` (Back target out of Portfolio mode), `importDoneTarget.ts`, `MemberPickerDialog` |
| Scope | `shell/scope/` | see above |
| Flag gating | `registry/buildRegistry.ts` `withAssetFlags` | gold and real-estate routes become placeholders that redirect to `/portfolio` when the flag is off; `/profile/data-sources` is a placeholder that redirects to `/profile` unless gold or real estate is on |
| Wrappers | `shell/wrappers/` | thin adapters that pass scope into older feature screens (`HistoryWrapper`, `ImportWrapper`, `FolioHealthWrapper`, `ImportHealthWrapper`, `NotificationsSettingsWrapper`). `AnalyticsWrapper`, `DashboardWrapper`, `ScenariosWrapper` exist but no route uses them |
| Tokens | `shell/theme/shell-tokens.css` | the `--shell-*` colour variables used by the shell and the admin app |
| Mira | `shell/mira/` | the "Ask Mira" pill in the top bar opens `MiraComingSoonDialog`: a placeholder, no assistant is built |

Two modes drive the sidebar: **main** (Home, Portfolio, Explore, Liabilities, Planning, plus footer Profile, Contacts, Help) and **portfolio** (entered on any `/portfolio/...` path: Back, then Equity group with Mutual Fund, Direct Stocks, US Stock, FDs and bonds, then Debt, Gold, Real Estate, Others). Only routes with `status: "live"` do anything; the rest are placeholders showing "coming soon" text.

---

## 7. Feature-folder conventions

Each feature folder follows the same shape (not every folder has every file):

| File | Role |
|---|---|
| `api.ts` (or `<name>Api.ts`) | The only module in the feature that calls `fetch` / `cachedFetch`. Adds the `Authorization: Bearer <token>` header from `features/auth/session.ts` and maps errors to `ApiError` |
| `types.ts` | Wire types. Money, units, NAV, percentages are `string` |
| `*Copy.ts` | All user-visible wording for the feature, in one file (so copy review and tests do not chase JSX) |
| `*.props.ts` | The prop contract of a component, written before the component (used when work is split across workers) |
| `fixtures/`, `testData.ts` | Test data. `fixtures/wire/` holds real wire samples dumped by `backend/scripts/dump_wire_samples.py` (admin) |
| `*.module.css` or `*.css` | Component styles that are not Tailwind (CSS Modules in older features; token CSS files such as `home-tokens.css`, `export-tokens.css`) |
| `guards.test.ts` | Source-scanning tests that enforce the rules in [section 16](#16-enforced-rules-guard-tests) |
| `route.test.tsx` | Mounts the feature's route page |

Rules every new feature must follow (each is a guard test somewhere):
1. A feature does not import another feature. It may import `lib/`, `components/`, `shell/` public paths (never shell test helpers) and the auth session reader. A few documented single-file exceptions exist (for example Profile may read the import API file and the legal API file).
2. No hard-coded colours: use `var(--...)` tokens. Hex values live only in token files.
3. No `parseFloat`, `toFixed` or `Intl` on money or percentage strings, no `console`, no `any`.
4. Every `<button>` carries `data-clickable` and an allowed `data-effect`.
5. URLs come from `shell/nav/paths.ts`. No `/portfolio/...` literal inside a component.
6. Fetches only in `api.ts`.

### Page sections and the section index

`src/lib/pageSections.ts` declares the sections of each Mutual Funds tab (`SECTION_LISTS`). The Mutual Funds frame (`features/mutual-funds/frame/`) uses it for the right-hand section rail, scroll-spy and jump-to-section; the search registry uses it to deep-link into sections; the print registry uses the same section ids so a PDF section equals a screen section.

---

## 8. Shared components (`src/components/`)

| Folder / file | Contents |
|---|---|
| `ui/` | shadcn-style primitives: `badge`, `button`, `card`, `dialog`, `input`, `label`, `otp-input`, `select`, `skeleton`, `table`, `tabs`, `tooltip` |
| `ui/charts/` | Chart kit: `pie-chart` (with `pie-slice`, `pie-center`, `pie-context`), `bar-chart`, `grouped-bar-chart`, `line-area-chart`, `scatter-chart`, `chart-stat-flow`, `use-morph`, `use-mount-progress`, `use-enter-complete`, shared `animation.ts`. A guard forbids re-defining these inside a page folder |
| `core/` | `maintenance-banner` (shown by `App`), `transition-panel` |
| `search/` | The page search: `PageSearch`, query parser, matcher, section registry, search index store, recents, scope jump, search intent (a result can carry a section target through router state) |
| `freshness/` | `FreshnessBar`, `FreshnessPill`, `UpdateMenu`, `FamilyDataPopover`, `LastStatementCell`: how recent each member's data is, and the "Update" entry to Add data |
| `summary-bar/` | The summary strip shown on portfolio pages (`SummaryBar`, `SummaryCell`, `SummaryFigure`, ...) |
| `wealth-graph/`, `mf/`, `members/`, `reports/`, `journal/`, `info/` | Wealth graph; MF dialogs and notices (post-import notice, folio number, plan badge, opening-balance modal); add-member and MF Central fetch dialogs; the report job flow, tax report dialog and background report tracker; the "Note this" button; info glyph and popover |
| top level | `Button`, `Badge`, `Modal`, `EmptyState`, `Skeleton`, `AllocationDonut`, `HoldingsTable` (legacy table, mobile and old dashboard), `FundSignal`, `DatePicker`, `ThemeToggle`, `UnifolioLogo`, `SchemeLogo`, `XirrCautionChip`, `PartialDataBadge`, `DataDateLabel`, `BenchmarkInfoNote`, `ScoreDisclaimer`, `OtpStubBanner` |

Full visual specs: [Design Schema](PRDs/Design-Schema-Unifolio.md).

---

## 9. Data fetching and the API client

`src/lib/apiClient.ts` is the shared HTTP layer:

- `API_BASE_URL` = `VITE_API_BASE_URL`, else `<current protocol>//<current hostname>:8000`. In production builds the variable is set at build time.
- `ApiError(status, payload)` is the standard error; `parseErrorDetail(response)` turns FastAPI's `detail` (object with `code`, a string, or a validation array) into the payload.
- `cachedFetch(url, options)`: `fetch` plus a **60-second, session-only GET cache** (`GET_CACHE_TTL_MS = 60_000`). Only OK GET responses are cached, with the body fully buffered. `cache: "no-store"` opts out (used by poll loops such as the export job). `invalidateApiCache()` empties it, and calls listeners registered with `onApiCacheInvalidated` (the search index keeps a copy of household data and refreshes on this). Mutations that change visible data (import confirm, opening balance) call `invalidateApiCache()` explicitly.
- Each feature's `api.ts` builds its own requests on top of this. The token comes from `features/auth/session.ts` (`getToken`, with a test-only `setTokenOverride`).
- Print routes use `setTokenOverride` with a **one-time pass** instead of a login (see [section 11](#11-print-and-export-pipeline-frontend-view)).
- Admin calls go through `src/admin/lib/adminApi.ts` to `/admin/api/...` with a same-origin cookie session; a 401 calls `setOnSignedOut`.

Where the backend answers "this section is not available", the feature hooks expose `status: "unavailable"` with a `reason`, and the page shows a quiet state (not an error). Reason sentences live in `lib/unknownReasons.ts` and per-feature copy files.

Endpoint inventory: see [API Reference](API-Reference.md). This document does not repeat it.

---

## 10. Authentication and session handling

- Token: opaque session token stored in `localStorage` key `unifolio_session_token`. `AuthProvider` reads it on load and calls `GET /auth/me`; a failure clears the token.
- Methods in the UI (`features/auth/`): email one-time code, phone one-time code, Google sign-in (Google Identity Services, `VITE_GOOGLE_OAUTH_CLIENT_ID`), and an account-link step when a verified identity matches an existing account. A sign-up must supply both an email and a phone (the "gate" steps). Consent to the Terms and Privacy Policy is recorded with sign-up. Details and rules: [PRD-05](PRDs/PRD-05-Auth-Flow-Redesign.md) and [PRD-02](PRDs/PRD-02-Signup-Onboarding.md).
- Desktop uses the "split" auth variant (`features/auth/redesign/`, `variantFor(isMobile)` returns `"split"` on desktop, `"legacy"` on mobile; changing that one function is the rollback). The mobile journey keeps the legacy screens.
- `me.consent_outdated` non-empty -> `ReconsentGate` (`features/legal/`) blocks the app with a dialog until the user agrees. `consent_outdated_reason: "head_change"` shows the Head-of-Family wording.
- `me.pending_deletion` -> `PendingDeletionScreen`.
- `me.flags` is an allow-list from the backend (`backend/app/api/auth.py`): `mfcentral`, `vault_forwarding`, `gold`, `real_estate`. `flagEnabled(me, key)` reads it; no flag means false. `useFeatureFlag` accepts only `gold` and `real_estate`.
- Admin: separate sign-in at `/admin/sign-in`, same-origin cookie session (`credentials: "same-origin"`; the bearer header is removed), permission model in `admin/lib/permissions.ts` (`can(me, "...")`), role-based menu in `admin/lib/adminNav.ts`.

---

## 11. Print and export pipeline (frontend view)

The PDF reports are produced by the backend driving a headless Chromium to **frontend print routes**. The frontend owns the page layout; the backend owns the job, the access pass and the data.

| Piece | Path | Role |
|---|---|---|
| Print routes | `main.tsx` | `/print/report`, `/print/document`, `/print/analytics` |
| Report assembly | `src/print/PrintReport.tsx` | Reads options from the URL **fragment** (`printFragment.ts`: `pass`, encoded options with scope, section ids, cover, data dates, folio display, job id, members, meta), clears the fragment, installs `setTokenOverride(pass)`, forces light theme and kills animation (`printRuntime.ts`), renders cover, contents, tab headings, the chosen sections and the running header and footer |
| Section registry | `src/print/sectionRegistry.ts` | Maps each printable section id (the same ids as `lib/pageSections.ts`) to a render function. `analytics-scores` is `skip`: Fund scores print as their own last page from server-supplied data |
| Per-tab print groups | `src/print/groups/*` | Print versions of the Overview, Performance, Allocation, Holdings, Transactions, Overlap, Tax & Gains and Other Analytics sections |
| Ready signal | `PrintReadyGate.tsx`, `usePrintSettled.ts` | The page sets `data-print-ready` on `<html>` when every chosen section reports settled; after 60 s it sets `data-print-error` and `data-print-pending` instead. The backend waits on those |
| Page numbers | `window.__unifolioSetPrintPages` | The backend measures pages and injects the contents page numbers |
| Single documents | `src/print/document/DocumentPrint.tsx` | Used by generated reports (for example the tax report): pass and job in the fragment |
| Fonts | `src/print/fonts/` | DM Sans 700 and Manrope bundled locally; no Google Fonts on print routes |
| Customer UI | `src/features/export/` | `ExportButton`, `ExportDialog` (choose, preparing, ready, failed), `useExportJob` (creates the job with `POST /export/report`, polls status with `cache: "no-store"`, downloads the file, handles `export_in_progress` 409, cooldown 429, `file_gone` 404, failure codes `EXP-BUSY`, `EXP-TIME`, `EXP-SIZE`, `EXP-PAGE`, `EXP-FAIL`, `EXP-WAIT`). Copy says a full report with all 24 sections can take a few minutes |
| Other reports | `src/components/reports/`, `src/lib/reports/` | Report kind cards, tax report dialog, journal and What-If report drawers, background job tracker that shows a toast-like bar in the top bar |

Back-end side: `backend/app/services/export/render.py` (pass issuance, Chromium), `backend/app/services/reports/runner.py`. See PRD-16 (Export and reports, `Docs/PRDs/PRD-16-*.md`, see the index in `Docs/README.md`) and [TDD](PRDs/TDD-Unifolio.md). Two required settings, `EXPORT_PASS_SECRET` and `EXPORT_API_ORIGIN`, are in the [Configuration Reference](Configuration-Reference.md).

Print guard rules (`print/printTemplate.guard.test.ts`, `printRoute.guard.test.ts`): no hex colours outside the print token files; no external URLs in styles or fonts; no `parseFloat/toFixed/Intl/console/any`; no hard-coded "as on" / "as of" text (they come from `lib/dataDates.ts`); no buttons; no feature imports except the section components, session and score logic; only DM Sans 700 and Manrope fonts.

---

## 12. The mobile layer

`src/mobile/` is a **separate set of screens for narrow viewports**, not a responsive restyle of the desktop shell. It is chosen in `App.tsx`: `isMobile` = the path starts with `/mobile` (or the hash starts `#/mobile`) **or** the viewport is narrower than 768 px (`useIsMobileViewport`, live-updating with `matchMedia`).

What it contains (as built):

| Part | Path | Notes |
|---|---|---|
| Landing | `mobile/features/landing/MobileLandingPage.tsx` | First screen without a session: "get started" or "log in" |
| Auth and onboarding | reuses `features/auth` with `variant="legacy"` inside `MobileInitialFlow` (`App.tsx`), with `MobileJourneyContext` | no split screens on mobile |
| Root | `mobile/MobileRoot.tsx` | Four tabs held in local state, not URLs: `dashboard`, `analytics`, `scenarios`, `import`. Header has theme toggle and logout (with confirm). Re-consent gate wraps it |
| Dashboard | `mobile/features/dashboard/` and `mobile/features/holdings/` | Summary-first holding cards (Fund Signal, scheme name, member, current value) and a detail sheet or view; distributor comparison |
| Analytics | `mobile/features/analytics/` | `MobileAnalyticsView`, `MobileFundScores` |
| Scenarios | `features/scenarios/ScenariosScreen` (shared) | |
| Import | `mobile/features/import/` | upload form, request-from-CAMS, history |
| History | `mobile/features/history/` | |
| Shell | `mobile/shell/` | `MobileAppShell`, `MobileBottomNav`, `MobileHeader`, `MobileDeviceFrame` |

The mobile layer calls the same backend API and uses the same token files. It does not include the newer desktop modules (Explore, Planning, Gold, Real Estate, Vault, Journal, Contacts, Profile v2, Notifications): those exist only in the desktop shell. See [MOBILE_APP_EXECUTION.md](MOBILE_APP_EXECUTION.md) for the as-built status and [App Flow](PRDs/App-Flow-Unifolio.md) for the screen map.

---

## 13. Theming, tokens and styling

Summary here; the full token tables are in the [Design Schema](PRDs/Design-Schema-Unifolio.md).

- Theme = `data-theme="light" | "dark"` on `<html>`, set before first paint by an inline script in `index.html` (reads `unifolio_theme`, defaults to light) and changed by `ThemeToggle`. Tailwind `darkMode` is `["class", '[data-theme="dark"]']`. The system `prefers-color-scheme` is honoured by some token blocks but the stored choice wins; the default for a first visit is light.
- Four token families coexist (the cost of a gradual redesign): `--color-*` and `--type-*` (`styles/tokens.css`, original), `--c1..8 / --pos / --neg / --warn / --info / --ui-*` (`styles/palette-tokens.css`, the shared UI kit), `--shell-*` (`shell/theme/shell-tokens.css`), and `--auth-*` (`styles/auth-tokens.css`). Feature token files add local aliases (`home-tokens.css`, `export-tokens.css`, `print-tokens.css`).
- Fonts: DM Sans (headings, numerals) and Manrope (body), loaded from Google Fonts in `index.html` for the screen app; bundled files for print. `index.html` also loads Inter, Instrument Serif and Newsreader (used by the sign-up illustrations and some editorial text).
- Tailwind is wired to the tokens (`tailwind.config.js`): colours like `bg-unifolio-accent`, `rounded-lg` = `var(--radius-lg)` (20 px), `font-heading`, `font-body`.
- Class helpers for clickable cards, rows and figures: `lib/clickable.ts` (`CLICK_CARD`, `CLICK_ROW`, `CLICK_FIGURE`, `DISABLED`).
- Motion constants: `lib/motion.ts` (easing curves, durations, stagger variants). Reduced motion is honoured (`prefers-reduced-motion` zeroes the motion tokens; `isTestEnv` disables animation in tests).

---

## 14. Build, lint and type rules

- **TypeScript** (`tsconfig.app.json`): target ES2023, `moduleResolution: bundler`, `verbatimModuleSyntax`, `erasableSyntaxOnly` (no enums, no parameter properties), `noUnusedLocals`, `noUnusedParameters`, `noFallthroughCasesInSwitch`, path alias `@/*` -> `src/*`. **`"strict": true` is not set** in this file (verified); strictness is enforced instead by guard tests (no `any` in several features) and review. If you tighten the compiler, expect a large fix-up.
- **Lint** (`.oxlintrc.json`): oxlint with plugins `react`, `typescript`, `oxc`; rules `react/rules-of-hooks` (error) and `react/only-export-components` (warn, constants allowed). Files that must export non-components carry an `oxlint-disable-next-line` with a reason.
- **Build**: `tsc -b && vite build`. The admin build uses the admin config.
- **Environment variables** (build time, Vite): `VITE_API_BASE_URL` (backend origin; default `http://localhost:8000`-style from the current hostname) and `VITE_GOOGLE_OAUTH_CLIENT_ID` (empty disables the Google button). Only these two are read (`.env.example`). `import.meta.env.DEV` gates the dev-only auth catalogue; `MODE === "test"` disables animations. Backend settings are in the [Configuration Reference](Configuration-Reference.md).

---

## 15. Numbers and money

- The backend sends money, units, NAV and percentages as **decimal strings**. The frontend never turns them into floats for arithmetic. `lib/decimal.ts` does exact string arithmetic (BigInt scaled integers) for the few places that sum values; `lib/format.ts` and per-feature `*Format.ts` do display formatting only.
- Financial calculations (XIRR, gains, tax, overlap, scores) are backend-only. The frontend displays them. The Tax & Gains and What-If screens display backend estimates.
- Guard tests forbid `parseFloat`, `toFixed` and `Intl` on money in most features and print.
- Data dates ("as on ...") are formatted by `lib/dataDates.ts` only. Approximate-cost wording is one constant in `lib/approximateCopy.ts`.

---

## 16. Enforced rules (guard tests)

Source-scanning tests that fail the build when a rule is broken. They read the files from disk, so they cover files added later.

| Guard | Path | Rule |
|---|---|---|
| No legacy scorer | `src/features/no-legacy-scorer.guard.test.ts` | No non-test source may contain the retired scorer symbols (`SHOW_FUND_QUALITY_SCORES`, `FundScoreRow` outside `features/fund-scores`, `PortfolioScoreSummary`, `AggregatePortfolioScoreResponse`, `ScorerGroup`, `ScorerSection`, `FundScoreCard`, `FundRanking*`, `ScoreResponse`). Fund Scorer V2 is the only scorer |
| Shell | `src/shell/guards.test.ts`, `shellTokensReachable.test.ts`, `noPermanentNewBadges.test.ts` | every `--shell-*` variable is defined in light, system-dark and data-theme dark; no raw hex outside the token file; no permanent "New" badges |
| Feature guards | `features/{home,portfolio,planning,mutual-funds,individual-fund,notifications,folio-health,profile-v2}/guards.test.ts` | no float on money strings, colour variables only, no cross-feature imports (also via `@/`), no test helpers or `console`, `fetch` only in `api.ts` (some), links via `paths`, limited icon set (Planning), buttons carry `data-clickable` |
| Export | `features/export/export.guard.test.ts` | no hex outside `export-tokens.css`; every button has `data-clickable` and a `data-effect` from open, close, select, expand, retry, start, download; network only in `api.ts` and `useExportJob.ts` |
| CAMS checklist | `features/import/checklist/checklistLook.guard.test.ts` | no hex, own window root class, no bare JSX text literals |
| Print | `print/printTemplate.guard.test.ts`, `print/printRoute.guard.test.ts` | see section 11 |
| Chart kit | `components/ui/charts/guards.test.ts` | charts are not re-defined in page folders |
| Green buttons | `styles/greenButtonText.guard.test.ts` | text on a green filled button is white in every state (owner decision 25 Nov 2026) |
| Palette | `styles/palette-tokens.test.ts` | palette tokens present and consistent |
| Admin | `admin/guards.test.ts`, `adBlockerSafeClasses.test.ts`, `entry.test.ts` | no `any`; approved colour token families only; every button has `data-clickable` and `data-effect`; admin features do not import each other or the customer features; no CSS class names that ad blockers hide |
| Search | `components/search/noFeatureImports.test.ts` | the search module imports no feature |

---

## 17. Testing setup

- **Runner**: Vitest 4 with jsdom (`vitest.config.ts`: `globals: true`, `setupFiles: ./src/setupTests.ts`, `testTimeout: 15000`, alias `@`).
- **Setup** (`src/setupTests.ts`): `@testing-library/jest-dom`, and no-op polyfills for `matchMedia`, pointer capture, `scrollIntoView`, `ResizeObserver` (jsdom lacks them; Radix needs them).
- **Size**: 1,102 test files under `src/` (counted from the tree). The 17 Dec 2026 deploy guide records the last full run as 1,102 files and 10,338 tests. Counts were not re-run for this document (no `node_modules` in the read-only checkout): treat the test total as reported, not verified here.
- **Kinds**: pure-logic tests (`*.test.ts`), component and route tests (`*.test.tsx` using Testing Library), source guards (section 16), fixture-contract tests (wire samples against types), and `src/tests/fund_logo_coverage.test.tsx`.
- **Not in Vitest**: `e2e/admin-smoke.mjs` (node script driving headless Chromium over the DevTools protocol against the built admin bundle; exit 0 = pass; usage in its header) and `fidelity/` (a throwaway harness on port 5199 that renders cases to compare with `Docs/orchestration/mf-mockups/`; never part of a release build).
- **Running on this project**: frontend checks are run from WSL (`npx tsc -b && npx oxlint src && npx vitest run`). Postgres-only backend tests are separate. See [Testing Strategy](Testing-Strategy.md).

---

## 18. Performance conventions

- Every desktop page is a **lazy chunk**: `route.page` is `() => import(...)`, resolved by `usePageModule` inside `PageBoundary` with `Suspense` (`PageState` loading and error states). The dev auth catalogue is also its own lazy chunk.
- A page's sections load **independently** (one hook per section), so a slow section shows its own skeleton and failure and does not block the page.
- GETs are cached for 60 s (section 9) and aborted when scope or path changes.
- The print and export routes avoid animation, external fonts and external requests.
- Heavy editors (TipTap) load only with the Journal; the note drawer is lazy in the top bar.
- Known performance history (page load-time report and AMC pipelines plan): `Docs/orchestration` (A4 load-times report v2). Not repeated here.

---

## 19. Not built / deferred (frontend)

| Item | State |
|---|---|
| Liabilities, Help & Support, Debt, Direct Stocks, US Stock, FDs and bonds, Others (Portfolio) | Routes exist as placeholders |
| `/explore/search` | Placeholder route |
| "Ask Mira" | Opens a coming-soon dialog; no assistant |
| Profile > Preferences, Security, Connected Accounts | Pages render "coming soon" content (`profile-v2/pages/comingSoonPages`) |
| Admin > Data pipelines | Route says "not built in this branch"; hidden from the menu (`UNBUILT_MODULES`) |
| Mobile layer parity | Dashboard, Analytics, Scenarios, Import only (section 12) |
| Server-rendered pages, PWA, offline mode | Not built |

## 20. Open questions

1. `tsconfig.app.json` has no `strict`. Decide whether to enable it (and budget the fix-up) before a larger team works in the codebase.
2. Four token families (`--color-*`, palette `--ui-*`, `--shell-*`, `--auth-*`) are a deliberate gradual migration. Consolidation has not been decided.
3. The legacy `dashboard`, `analytics`, `scenarios` and `profile` features and the unused shell wrappers are still in the tree. Confirm whether they are to be removed after the mobile layer is migrated.
4. `index.html` loads Inter, Instrument Serif and Newsreader as well as the two brand fonts; which of them are still used is unverified.

## 21. Code map (quick)

| Need | Look at |
|---|---|
| Add a desktop page | new `src/shell/routes/<id>.route.tsx` (id equals file stem), a path in `shell/nav/paths.ts`, a feature folder |
| Add a nav row | `section`, `order`, `icon` in the route file |
| Gate a page by flag | `withAssetFlags` in `registry/buildRegistry.ts` (gold, real estate) or `flagEnabled(me, "...")` |
| Call an endpoint | the feature's `api.ts` using `cachedFetch`, `ApiError`, `getToken` |
| Show a number | the feature's `*Format.ts`; never `parseFloat` |
| A new printable section | `lib/pageSections.ts` entry, `print/sectionRegistry.ts` entry, a print component under `print/groups/` |
| Auth screens | `features/auth/`, `features/auth/redesign/` |
| Admin page | `src/admin/features/<name>/`, route in `AdminApp.tsx`, nav entry in `admin/lib/adminNav.ts`, permission in `admin/lib/permissions.ts` |
