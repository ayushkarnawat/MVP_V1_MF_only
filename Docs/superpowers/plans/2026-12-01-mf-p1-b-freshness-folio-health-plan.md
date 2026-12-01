# MF New Features, Plan P1-b: Freshness, Folio Health and the Notification Screens

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first. This program runs the **orchestrator and workers** strategy of M1 to M4: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.**

**Goal:** Items 04 (Monthly update reminder and data freshness), 06 (Folio health) and the NT screens (bell, notifications page, Profile › Settings › Notifications live) work for CAS-only, MF Central-only and mixed members, with the screens matching the planning page's mockups.

**Architecture:** Freshness is a per-member answer from `member_coverage` (P1-0b) served by one read endpoint and one front-end store; every surface (Home chip, slim bar, analytics pill, top-bar selector dot, Family Members column, reminder email) reads that store, so they never disagree. Folio health is a read model over `folio_facts` (written at import through one source-neutral function the MF Central adapter also calls) plus a like-with-like missing-folio check. Reminders and alerts only call `notify()` (P1-0a); this plan sends nothing itself.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic (unnumbered migration), pytest; React, TypeScript, Vitest (`fireEvent` only), Tailwind tokens, lucide-react. No new dependency.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (v12): item 04 (lines 698 to 740), item NT (742 to 784), item 06 (786 to 804); section 3 (rules T10, T12, scenarios S6, S7, S11); mockup sets `FR` 1 to 10, `04` 1 to 8, `NT` 1 to 3, `FH` 1 to 8, `06` 1 to 5 (all authoritative, packet standard).

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to it, copied from the spec:

- **Bands and schedule come from settings, never code:** `freshness.amber_days` 30, `freshness.red_days` 35, `reminders.day_of_month` 10, `reminders.weekly_cap` 1. Due soon from 30 days (30 counts); outdated over 35 days (36 counts). "Days" = today minus `member_coverage.covered_to`, the newest of the member's sources; a newer statement with no new rows still counts (T10).
- **Quiet UI:** all up to date means the Home chip looks exactly as today and nothing new shows. The slim amber bar shows only while someone is outdated and is dismissible for a week. Numbers are never hidden.
- **MF Central:** every button, popover row, email line and chip asks `mfc_quota.check(member)` through `route_offer`; no MF Central word or button until the `mfcentral` flag is on; **Upload CAS is always offered**; an MF Central answer never leaves a member stuck.
- **Reminder email:** one per account per month, to the Head of Family only, only if someone is due, outdated or has no statement; names and dates, never amounts or fund names; at most one a week per account (a P1-0a rule).
- **Folio health:** folio numbers shown as `••••` plus the last four characters; emails and mobiles masked; nominees shown both ways ("Yes · Priya Sharma (100%)" in the detail, "No nominee" as the chip); colour only on the chip; "Mark request submitted" is confirmed or reopened by the next statement or pull; "We never submit anything for you."
- **Missing folio:** compares like with like (same source value on the same registrar), never closes or deletes the folio, keeps the last known units, and a change of source alone never raises it (S7).
- Standard line on every new screen: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks." (Folio health and Notifications pages carry it in their footer; the packet marks it as a standard-line string, not a mockup string.)

## Review Focus (the failure modes most likely to bite a person)

1. **A false "outdated" for someone who is current.** A newer statement with nothing new must clear the warning (T10); a member current by MF Central but older by CAS must read current; the band edges (29, 30, 35, 36 days) and a statement dated in the future must not flip. [Task 2: `test_status_edges`, `test_newest_source_wins`, `test_future_date_is_up_to_date`; Task 4: `test_nothing_new_moves_coverage_row_is_not_blocking`]
2. **A false missing-folio alarm after a change of source.** A CAS by email then an MF Central pull by mobile give different folio lists; a fully redeemed folio drops out of every later statement; a folio first seen only by the other source. [Task 5: `test_source_change_never_raises`, `test_closed_folio_is_not_missing`, `test_same_source_older_sighting_raises`]
3. **A reminder that should not go out, or goes twice.** Nobody due; the member's reminder switch off; the Head of Family snoozed; the job run twice in a month; the member became current before the send; amounts or fund names leaking into the email facts. [Task 8: `test_nobody_due_sends_nothing`, `test_member_switch_off_is_skipped`, `test_second_run_same_month_is_deduped`, `test_facts_hold_no_amounts_or_fund_names`, `test_still_due_false_after_upload`]
4. **Personal data in the wrong place.** Nominee names, emails and mobiles are third-party personal data: encrypted at rest through `write_fact`, masked in the API, absent from logs and from the preview session in clear text; a fix mark of another account's folio must 404. [Task 3: `test_nominee_names_not_in_log_or_repr`; Task 6: `test_other_accounts_folio_is_404`, `test_api_masks_contacts`]
5. **A fix that never closes, or closes by itself.** "Mark request submitted" must not turn the check green; only a newer statement may clear it, and if the statement still shows the problem the row returns to "How to fix". The same statement also must not flip a dismissed "It was sold" back. [Task 6: `test_mark_submitted_keeps_check_open`, `test_newer_statement_reopens_or_clears`]

## Waits for

P1-0a merged (settings readers, `notify`, preferences routes, outbox); P1-0b merged (`folio_facts`, `member_coverage`, `mfc_quota`, `write_fact`, `read_facts`, `unknown_reasons`; the columns `folios.last_seen_as_of`, `last_seen_source`, `units_check`); P1-a merged (`services/freshness.py` with `member_freshness`, Family Members redraw, `portfolio_insights.py`). **Exception:** AG-4's bell and notifications page start in wave 1 from the NT contract (Tasks 9 to 11); only the settings page (Task 12) and everything else waits. Build order 1.

## Branches and folders (master plan rules)

- Integration `batch/p1-b` cut from `mf-candidate` after P1-a has merged; Codex backend lane `batch/p1-b-be`; red tests `batch/p1-b-rt`; Antigravity clones `ag/p1b-nt` (bell, page, settings; wave 1 for the first two), `ag/p1b-fr` (freshness screens), `ag/p1b-fh` (folio health).
- Worktrees `C:\Users\Dell\lanes\unifolio-p1-b`, `...-p1-b-be`, `...-p1-b-rt`; clones `C:\Users\Dell\ag-p1-b`. `wave-fe-check.sh` lane id `p1b` (case line added in master Task M1) and `ag-p1b-*` for clones.
- Each worker prompt carries above its code block: worker, project folder to open, branch, new or reuse.

## File Structure

Paths verified with Glob on 1 Dec; "modify" means the file exists today.

| File | Create / Modify | Responsibility |
|---|---|---|
| `backend/alembic/versions/p1b_folio_health_and_reminder_columns.py` | Create (unnumbered; Claude numbers at merge) | `folios.fix_marked_at`, `folios.last_seen_import_id`, `folios.missing_dismissed_at`, `household_members.reminders_off_at`; all nullable. |
| `backend/app/models/folio.py`, `backend/app/models/user.py` | Modify | The four columns above. |
| `backend/app/services/freshness.py` | Modify (created by P1-a) | `family_freshness`, `route_offer`, `mfc_is_responding`, row types. |
| `backend/app/api/freshness.py`, `backend/app/services/freshness_schemas.py` | Create | `GET /freshness` and its Pydantic models. |
| `backend/app/services/dashboard/portfolio_insights_schemas.py`, `backend/app/api/portfolio_insights.py` | Modify | `freshness` field on the insights envelope (ownership map). |
| `backend/app/services/import_/people.py`, `parser.py` | Modify | Read KYC, PAN-KYC and nominee lines per folio into `ParsedFolioFacts`; carry them on `ParseResult.folio_facts`. |
| `backend/app/services/import_/folio_observations.py` | Create | `FolioObservation`, `NomineeObservation`, `merge_nominee`, `record_observations` (source-neutral; the MF Central adapter calls it too). |
| `backend/app/services/import_/after_confirm.py` | Create | One call from confirm: observations, last-seen, fix-mark handling, folio-health notification, change summary. |
| `backend/app/services/import_/confirm_people.py`, `backend/app/services/import_/schemas.py` | Modify (one call, one field) | Call `after_confirm`; `PersonConfirmResult.change_summary`. |
| `backend/app/services/import_/change_summary.py` | Create | `ChangeSummary` builder. |
| `backend/app/services/folio_health/{__init__,checks,missing,view,fix,mask}.py` | Create | The checks, the missing-folio rule, the read model, fix marks, masking. |
| `backend/app/api/folio_health.py`, `backend/app/api/reminders.py` | Create | Folio health routes; reminder settings and per-member switch. |
| `backend/app/services/freshness_reminders.py`, `backend/scripts/jobs/send_monthly_reminders.py` | Create | The monthly job built on `notify`. |
| `backend/app/main.py`, `deploy/leapswitch/crontab.leapswitch` | Modify (Claude, at merge) | Three `include_router` lines; the cron line and registry row. |
| `backend/tests/services/{test_freshness_family.py,test_freshness_reminders.py}`, `backend/tests/services/import_/{test_people_folio_facts.py,test_folio_observations.py,test_after_confirm.py,test_change_summary.py}`, `backend/tests/services/folio_health/*`, `backend/tests/api/{test_freshness_route.py,test_folio_health_routes.py,test_reminder_routes.py,test_imports_confirm_change_summary.py}`, `backend/tests/test_migrations_p1b.py` | Create | Tests. |
| `frontend/src/lib/freshness/{types,api,useFreshness,format,freshnessCopy,fixtures}.ts` (+`.test`) | Create | Types, API functions, one store, status helpers, copy, fixtures. |
| `frontend/src/components/freshness/{FamilyDataPopover,UpdateMenu,FreshnessBar,FreshnessPill,LastStatementCell}.tsx` (+css `freshness.module.css`) | Create | Shared UI used by Home, analytics frame, Profile. |
| `frontend/src/features/home/sections/Greeting.tsx` (+test) | Modify | Chip text and the new popover through the shared component. |
| `frontend/src/features/notifications/{types,api,useNotifications,notificationsCopy,fixtures}.ts`, `BellButton.tsx`, `NotificationsPopover.tsx`, `NotificationsPage.tsx`, `NotificationsSettingsPanel.tsx` (+tests) | Create | Contract names `useNotifications()` and `BellButton`; page; settings body. |
| `frontend/src/features/folio-health/{types,api,folioHealthCopy,fixtures}.ts`, `FolioHealthPage.tsx`, `HealthTable.tsx`, `CountsStrip.tsx`, `WhatWeCheckDialog.tsx`, `FixDrawer.tsx` (+tests) | Create | Folio health feature. |
| `frontend/src/components/mf/PostImportNotice.tsx`, `frontend/src/components/mf/ChangeSummaryDialog.tsx`, `frontend/src/features/import/importNotice.ts`, `frontend/src/features/import/types.ts` | Modify / Create | Change summary dialog after an import (notice carries the summaries). |
| `frontend/src/shell/layout/TopBar.tsx`, `FamilySelector.tsx` | Modify (Claude) | Bell; amber dot and "Due soon" line in the selector. |
| `frontend/src/shell/layout/AppLayout.tsx` | Modify (Claude) | Mounts the slim bar above page content (Home and analytics). |
| `frontend/src/features/mutual-funds/frame/MutualFundsFrame.tsx` | Modify (Claude) | "Data as on" row with the amber pill and bar on every tab. |
| `frontend/src/shell/routes/notifications.route.tsx`, `profile-folio-health.route.tsx` (create), `profile-settings-notifications.route.tsx` (modify), `frontend/src/shell/wrappers/{NotificationsSettingsWrapper,FolioHealthWrapper}.tsx` (create), `frontend/src/features/profile-v2/lib/profileNav.ts` (+`ProfileNav.tsx`, modify) | Create / Modify (Claude) | Routes, wrappers, the "Folio health" nav item with its "New" badge. |
| `frontend/src/features/profile-v2/pages/FamilyPage.tsx` / the P1-a member rows | Modify (after P1-a) | "Last statement" column through `LastStatementCell`. |
| `Docs/orchestration/2026-12-xx-p1-b-*-handoff.md`, `...-packet.md` | Create (Claude) | One handoff per Codex task, one packet per Antigravity task. |

## Task list

Sizes in working days; the spec's own size is 5 to 7 (04) plus 6 to 8 (06) plus 2 to 3 (NT screens); this plan totals about 17.

| Id | What | Builder | Size | Gate |
|---|---|---|---|---|
| 0 | Branches, folders, baseline of affected tests, Alembic head | Claude | 0.25 | |
| 1 | Migration and model columns | Codex-BE | 0.5 | G1 |
| 2 | Freshness extension: `family_freshness`, `route_offer`, `GET /freshness`, insights field | Codex-BE | 1 | G1 |
| 3 | Parser: KYC, PAN-KYC and nominee lines per folio | Codex-BE | 0.5 | G1 |
| 4 | Observations, fact writes, last-seen, `after_confirm` hook | Codex-BE | 1 | G1 |
| 5 | Missing-folio check (like with like) | Codex-BE | 0.5 | G1 |
| 6 | Folio health checks, read model, fix marks, routes | Codex-BE | 1.5 | G1 |
| 7 | Import change summary | Codex-BE | 0.75 | G1 |
| 8 | Monthly reminder job, per-member switch, settings route | Codex-BE | 0.75 | G1 |
| 9 | RT-NT: notifications types, API, copy, fixtures, red tests (bell, page, settings) | Codex-RT | 0.75 | |
| 10 | AG: bell and popover (NT 1) | Antigravity | 0.5 | G2, M3 |
| 11 | AG: notifications page (NT 2) | Antigravity | 0.5 | G2, M3 |
| 12 | AG: Profile › Settings › Notifications (NT 3, FR 10) | Antigravity | 0.75 | G2, M3 |
| 13 | Shell for NT: TopBar bell, routes, settings wrapper | Claude | 0.25 | |
| 14 | RT-FR: `lib/freshness`, copy, fixtures, red tests (Home, analytics, family, change summary) | Codex-RT | 1 | |
| 15 | AG: Home chip, family-data popover, update menu, slim bar (FR 1 to 4, 6 to 8; 04 1 to 3) | Antigravity | 1 | G2, M3 |
| 16 | AG: analytics pill and bar (FR 5; 04 5) | Antigravity | 0.5 | G2, M3 |
| 17 | AG: Family Members "Last statement" cell (04 6) | Antigravity | 0.25 | G2, M3 |
| 18 | AG: change summary dialog (04 8) | Antigravity | 0.5 | G2, M3 |
| 19 | Claude wiring: Greeting props, frame row, selector dot, update actions, post-import notice | Claude | 0.75 | |
| 20 | RT-FH: folio-health types, API, copy, fixtures, red tests | Codex-RT | 0.75 | |
| 21 | AG: Folio health page (FH 1 to 5, 8; 06 1, 4, 5) | Antigravity | 1.25 | G2, M3 |
| 22 | AG: fix drawer and toast (FH 6, 7; 06 2, 3) | Antigravity | 0.75 | G2, M3 |
| 23 | Claude: folio-health route, nav item, flag wiring, fidelity gate, screenshots | Claude | 0.5 | M3 |
| 24 | Cron line, registry row, router lines, migration number, merge, whole-branch review | Claude | 0.25 | G3 |

Gate meaning (master M4): G1 adversarial review of a Codex task; G2 Sonnet review of a front-end task; M3 the fidelity gate; G3 whole-branch Sonnet review. Backend tests that use `TestClient`, async code or Postgres are run by Claude; Codex writes them, tries once, reports BLOCKED. Frontend commands: `wsl.exe -d Ubuntu -- bash "/mnt/d/Unifolio code/Docs/orchestration/wave-fe-check.sh" p1b test <paths under src/>`.

## Interfaces

**Consumes (contracts file; the code uses `uuid.UUID` ids, see Conflict 1):** `get_setting`, `flag_enabled`; `notify(db, *, account_id, kind, facts, dedupe_key, now) -> Notification | None`; kind keys `monthly_reminder`, `folio_health_change`; routes `GET/PUT /notifications/preferences`, `GET /notifications?unread=&kind=&limit=`, `GET /notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all` (item `{id, kind, title, body, link, read_at, created_at}`); `write_fact`, `read_facts`, `FolioFactView`; `coverage_for_member -> list[MemberCoverageView]` (`source`, `first_date`, `covered_to`, `last_import_id`, `folios_seen`); `UnknownReason`, `reason_sentence`; `mfc_quota.check(db, member_id, now) -> QuotaAnswer` (`kind`: `allowed | wait_until | budget_low | budget_spent | off`, `wait_until`); `member_freshness(db, member_id, now) -> MemberFreshness` (`status` in `up_to_date | due_soon | outdated | no_statements`, `days`, `last_date`, `source`, `next_due`). Assumptions to confirm at wave start (Conflict 13): coverage `source` and `folio_facts.source` values are `cas_detailed`, `cas_summary`, `mfcentral_detailed`, `mfcentral_summary` (or a prefix match on `cas` and `mfcentral`); `folios.last_seen_source` holds the import's `source_cas_type` value (`cams`, `kfintech`, `mfcentral`).

**Produces (new cross-plan names, listed for Claude to add to the contracts file):**

- `services/freshness.py`: `route_offer(answer: QuotaAnswer, *, last_source: str | None, flag_on: bool, responding: bool) -> RouteOffer`; `family_freshness(db: Session, user_id: uuid.UUID, now: datetime) -> list[FamilyFreshnessRow]`; `mfc_is_responding(db: Session, now: datetime) -> bool` (a seam: returns `True` until the MF Central plan replaces the body).
- `services/import_/folio_observations.py`: `FolioObservation`, `record_observations(db, *, import_id: uuid.UUID, observations: Sequence[FolioObservation]) -> None` (the MF Central adapter calls it with `source="mfcentral_*"`).
- `services/freshness_reminders.py`: `still_due(db: Session, notification: Notification) -> bool` (P1-0a's outbox should call it before sending a `monthly_reminder`; request C-1), `notify_no_statement(db, user_id: uuid.UUID, member_id: uuid.UUID, now: datetime) -> Notification | None` (P1-a's follow-through may call it when a member is added; request C-2).
- Routes: `GET /freshness`, `GET /folio-health`, `POST /folio-health/{folio_id}/{check}/submitted`, `POST /folio-health/{folio_id}/missing/dismiss`, `GET /reminders/settings`, `PUT /reminders/members/{member_id}`.
- Front end: `lib/freshness/useFreshness()`; `features/notifications/` exports `useNotifications()` and `BellButton` (contract) plus `NotificationsSettingsPanel`.
- Requests to P1-0a (contract changes, Conflicts 3 and 9): kind `no_statement_member` (in app, email inside the monthly mail, can turn off); the `GET /notifications/preferences` response shape fixed below in Task 9; a template per kind for the bell titles shown in the mockups; the monthly reminder email template from **FR state 9** (exact text is in Task 8).

---

## Task 0: Branches and baseline (Claude)

- [ ] **Step 1:** after P1-a merges into `mf-candidate`, cut `batch/p1-b`, `-be`, `-rt`; worktrees and clones as above; add the `p1b` case line to `wave-fe-check.sh`.
- [ ] **Step 2:** record the baseline: `cd backend && pytest tests/services/import_ tests/api/test_imports_routes.py tests/api/test_imports_people_routes.py -q` and the front-end files `features/home/sections/Greeting.test.tsx`, `features/home/HomePage.test.tsx`, `features/profile-v2/pages/FamilyPage.test.tsx`, `shell/layout/TopBar.test.tsx`, `shell/layout/FamilySelector.test.tsx`, `features/mutual-funds/guards.test.ts` (count read from the file). Note the Alembic head.
- [ ] **Step 3:** confirm the Consumes list against the merged code (names, the source strings in Conflict 13); any drift goes to the owner before Task 1.

## Task 1: Migration and model columns (Codex-BE)

**Files:** Create `backend/alembic/versions/p1b_folio_health_and_reminder_columns.py`, `backend/tests/test_migrations_p1b.py`. Modify `backend/app/models/folio.py`, `backend/app/models/user.py`.

**Interfaces:** Produces `Folio.fix_marked_at: Mapped[datetime | None]`, `Folio.last_seen_import_id: Mapped[uuid.UUID | None]` (FK `imports.id`, `ondelete="SET NULL"`), `Folio.missing_dismissed_at: Mapped[datetime | None]`, `HouseholdMember.reminders_off_at: Mapped[datetime | None]`. All nullable, no default: additive, so the old staging link keeps working on the shared database.

- [ ] **Step 1: failing test** (`test_migrations_p1b.py`):
  - `test_upgrade_adds_four_nullable_columns`: after upgrade, inspector shows the four columns, all `nullable=True`.
  - `test_downgrade_removes_them` (SQLite batch mode) and `test_old_insert_still_works`: an INSERT into `folios` and `household_members` without the new columns succeeds (the old link's shape).
- [ ] **Step 2:** `cd backend && pytest tests/test_migrations_p1b.py -q`; expected FAIL `ModuleNotFoundError` or a missing-column assertion.
- [ ] **Step 3:** write the migration with `down_revision = None` placeholder `# numbered by Claude at merge`, and the four model columns. Never pick a number.
- [ ] **Step 4:** re-run; expected PASS (or BLOCKED if the Codex sandbox cannot run it; Claude runs it).
- [ ] **Step 5: commit** `git add backend/alembic/versions/p1b_folio_health_and_reminder_columns.py backend/app/models/folio.py backend/app/models/user.py backend/tests/test_migrations_p1b.py` then `git commit -m "p1-b: additive columns for folio health and reminder switch"`.

## Task 2: Freshness extension (Codex-BE)

**Files:** Modify `backend/app/services/freshness.py`, `backend/app/services/dashboard/portfolio_insights_schemas.py`, `backend/app/api/portfolio_insights.py`. Create `backend/app/services/freshness_schemas.py`, `backend/app/api/freshness.py`, `backend/tests/services/test_freshness_family.py`, `backend/tests/api/test_freshness_route.py`.

**Interfaces:** Produces (types in `freshness.py`):

```python
Route = Literal["upload_cas", "fetch_mfcentral"]
@dataclass(frozen=True)
class SourceCoverage: source: Literal["cas", "mfcentral"]; covered_to: date; detail: Literal["detailed", "summary"] | None
@dataclass(frozen=True)
class RouteOffer: routes: tuple[Route, ...]; note: Literal["wait_until", "paused", "not_responding"] | None; wait_until: date | None
@dataclass(frozen=True)
class FamilyFreshnessRow:
    member_id: uuid.UUID; name: str; relation: str; freshness: MemberFreshness
    sources: tuple[SourceCoverage, ...]      # newest first
    last_route: Route | None                  # the route of the newest source, None when no statements
    offer: RouteOffer; reminders_on: bool; fetched_at: datetime | None   # fetched_at: confirmed_at of the newest MF Central import, for "fetched today 10:42"
```

`route_offer` precedence (the table the tests pin): flag off or `off` gives `("upload_cas",)` and no note; `budget_spent` gives `("upload_cas",)`, note `paused`; not responding gives `("upload_cas",)`, note `not_responding`; `wait_until` gives `("upload_cas",)`, note `wait_until`, the date; `allowed` and `budget_low` give both routes, the route used last first (`mfcentral` newest means `("fetch_mfcentral", "upload_cas")`; `cas` or none means `("upload_cas", "fetch_mfcentral")`). `GET /freshness` (`get_data_user`, plain `def`): `{as_of, amber_days, red_days, mfc_live, rows: [{member_id, name, relation, status, days, last_date, source, detail, next_due, sources:[{source, covered_to, detail}], last_route, routes, note, wait_until, fetched_at, reminders_on}]}`; `mfc_live` is `flag_enabled(db, "mfcentral", account_id=user.id)`.

- [ ] **Step 1: failing tests** (`test_freshness_family.py`):

```python
@pytest.mark.parametrize("days,status", [(0, "up_to_date"), (29, "up_to_date"), (30, "due_soon"),
                                         (35, "due_soon"), (36, "outdated")])
def test_status_edges(db, member_with_coverage, days, status): ...   # covered_to = today - days, source cas
def test_future_date_is_up_to_date(...): ...                          # covered_to tomorrow -> days 0, up_to_date
def test_newest_source_wins(...):   # cas to 31 Oct, mfcentral 28 Nov, today 30 Nov
    row = family_freshness(db, user.id, now)[0]
    assert row.freshness.source == "mfcentral" and row.freshness.days == 2
    assert [s.source for s in row.sources] == ["mfcentral", "cas"] and row.last_route == "fetch_mfcentral"
def test_cas_only_member_row(...): ...        # route cas, offer ("upload_cas","fetch_mfcentral") when flag on
def test_mfcentral_only_member_row(...): ...  # last_route fetch_mfcentral, preferred first
def test_mixed_family_is_per_member(...): ... # Rahul mfcentral, Asha cas: each row names its own route (S6)
def test_no_statements_member(...): ...       # status no_statements, days None, sources ()
def test_reminders_on_follows_member_column(...): ...   # reminders_off_at set -> reminders_on False
def test_route_offer_table(...):   # parametrised over (answer.kind, last_source, flag_on, responding) -> expected RouteOffer
    ...  # includes: off+flag_on -> upload only, note None; budget_spent -> paused; wait_until 3 Dec -> note wait_until;
         # responding False + allowed -> not_responding; flag_on False + allowed -> upload only, note None
def test_mfc_is_responding_seam_default_true(...): ...
def test_threshold_settings_are_read(...):    # app_settings amber 20 red 25 -> 21 days is due_soon, 26 outdated
```

  `test_freshness_route.py`: `test_requires_login` (401), `test_only_own_members` (another account's member never listed), `test_flag_off_hides_fetch_route` (every row's `routes == ["upload_cas"]`, `note is None`, `mfc_live False`), `test_flag_on_quota_wait` (note `wait_until`), and `test_insights_freshness_field_equals_endpoint`.
- [ ] **Step 2:** `cd backend && pytest tests/services/test_freshness_family.py tests/api/test_freshness_route.py -q`; expected FAIL `ImportError: cannot import name 'family_freshness'`.
- [ ] **Step 3: implement** the signatures above. `family_freshness` calls `member_freshness`, `coverage_for_member`, `mfc_quota.check`, `flag_enabled`, `mfc_is_responding` once per member (no query inside a loop beyond those). Source kind from a prefix match (`mfcentral` prefix is MF Central, everything else CAS). Add `freshness: list[FreshnessRowOut] = []` to the insights envelope and fill it in `_insights`.
- [ ] **Step 4:** re-run; expected PASS (Claude runs the route file).
- [ ] **Step 5: commit** the files listed above, explicit paths, message `p1-b: family freshness, route offer and /freshness`.

## Task 3: Parser reads KYC, PAN-KYC and nominees (Codex-BE)

**Files:** Modify `backend/app/services/import_/people.py`, `backend/app/services/import_/parser.py`. Create `backend/tests/services/import_/test_people_folio_facts.py`.

**Interfaces:** Produces in `people.py` (a module the preview store already registers, so the session round-trips; Review Focus 4): `NomineeEntry(name: str, share_pct: Decimal | None)`, `ParsedFolioFacts(kyc: Literal["OK","NOT OK"] | None, pan_kyc: Literal["OK","NOT OK"] | None, nominees: list[NomineeEntry] | None, printed: bool)`; `extract_folio_holders` keeps its signature and `FolioHolder` gains `facts: ParsedFolioFacts`; `ParseResult.folio_facts: dict[FolioId, ParsedFolioFacts]` (default `{}`). `nominees=None` means the statement printed no nominee block (unknown); `[]` means it printed the block with empty lines (no nominee); `printed` is that distinction for the summary case.

- [ ] **Step 0 (spike, 20 minutes):** dump `read_pdf_lines` output for two synthetic PDFs in `Docs/CAS Files/synthetic/pdfs/` and one real-shaped sample; write the nominee regex from what is printed (today's `_SKIP_LABEL_RE` already skips lines starting with "Nominee"). The regex, the line fixtures and the share format (a percentage in brackets or a separate column) are pinned in the test file as `LINES_*` constants. If the layout differs between CAMS and KFintech, one fixture each.
- [ ] **Step 1: failing tests:** `test_kyc_ok_and_not_ok_per_folio`; `test_nominee_names_and_shares_read`; `test_empty_nominee_lines_mean_no_nominee` (`nominees == []`); `test_no_nominee_block_means_unknown` (`nominees is None`); `test_holder_name_unchanged` (the existing `extract_folio_holders` results are identical for the old fixtures); `test_preview_state_round_trip` (`serialize`/`deserialize` of a session holding `folio_facts` equals the original and no key is missing from `_TYPES`); `test_nominee_names_not_in_log_or_repr` (caplog empty after parsing, and `repr(ParsedFolioFacts)` hides names: define `__repr__` to print counts only).
- [ ] **Step 2:** `cd backend && pytest tests/services/import_/test_people_folio_facts.py tests/services/import_/test_people.py -q`; expected FAIL `AttributeError: 'FolioHolder' object has no attribute 'facts'`.
- [ ] **Step 3: implement** per the signatures; the existing `_FOLIO_LINE_RE` groups 3 and 4 already capture KYC and PAN-KYC.
- [ ] **Step 4:** re-run; expected PASS.
- [ ] **Step 5: commit** `backend/app/services/import_/people.py backend/app/services/import_/parser.py backend/tests/services/import_/test_people_folio_facts.py`.

## Task 4: Observations, fact writes, last-seen and the confirm hook (Codex-BE)

**Files:** Create `backend/app/services/import_/folio_observations.py`, `backend/app/services/import_/after_confirm.py`, `backend/tests/services/import_/test_folio_observations.py`, `backend/tests/services/import_/test_after_confirm.py`. Modify `backend/app/services/import_/confirm_people.py` (one call after `_write_person_rows`, before `db.commit()`; read the file first).

**Interfaces:** Consumes `write_fact`, `read_facts`, `UnknownReason`. Produces:

```python
@dataclass(frozen=True)
class NomineeObservation: state: Literal["named", "none", "yes_no_only"]; present: bool | None; names: tuple[NomineeEntry, ...] = ()
@dataclass(frozen=True)
class FolioObservation:
    folio_id: uuid.UUID; source: str; as_of: date          # source: cas_detailed | cas_summary | mfcentral_detailed | mfcentral_summary
    nominee: NomineeObservation | None                     # None: this source does not say (written as unknown)
    kyc: str | None; pan_kyc: str | None; email: str | None; mobile: str | None
    email_from_request: bool                               # CAS: the statement's address is the request email
def merge_nominee(existing: dict | None, obs: NomineeObservation) -> dict   # pure; value {"present": bool, "names": [{"name","share"}] | None}
def record_observations(db: Session, *, import_id: uuid.UUID, observations: Sequence[FolioObservation]) -> None
```

`merge_nominee`: `named` replaces; `none` clears names and sets `present False`; `yes_no_only` with `present True` keeps the existing names (the CAS's names survive an MF Central yes/no, spec table 06); with `present False` clears. `record_observations` writes one `write_fact` per fact: nominee (`known`, merged value; unknown with reason `summary_statement` for a summary CAS, `not_in_source` when `nominee is None`), `kyc`, `pan_kyc` (unknown `not_in_source` when absent), `email` (the CAS request email for every folio of the statement, value flagged `from_request`), `mobile` (unknown `not_in_source` for a CAS; known for MF Central), and sets `Folio.last_seen_as_of = as_of`, `last_seen_source = import's source_cas_type value`, `last_seen_import_id = import_id` for every observed folio. `after_confirm(db, *, user_id, people: Sequence[ConfirmedPerson], parse_result, before_values, now) -> dict[uuid.UUID, ChangeSummary]` builds CAS observations from `parse_result.folio_facts` and `ParsedInvestor.email`, calls `record_observations`, then Tasks 5 to 7's steps in order (`clear_fix_marks_for_import`, `notify_folio_health_changes`, `build_change_summary`); `ConfirmedPerson(import_id, member_id, folio_ids)`.

- [ ] **Step 1: failing tests:** `test_cas_detailed_writes_five_facts_per_folio`; `test_summary_cas_nominee_unknown_reason` (`reason == "summary_statement"`); `test_cas_mobile_unknown_not_in_source`; `test_email_recorded_for_every_folio_marked_from_request`; `test_mfcentral_yes_no_keeps_cas_names` (CAS names first, then `yes_no_only` present: names survive; present False: cleared); `test_mfcentral_only_member_nominee_names_unknown_only_yes_no`; `test_mixed_newest_wins_same_date_richer_source` (same date, MF Central KYC detail beats CAS OK/NOT OK); `test_last_seen_set_for_every_observed_folio`; `test_nothing_new_moves_coverage_row_is_not_blocking` (a confirm with 0 new rows and a later statement end still calls `after_confirm`, T10; asserts `member_coverage.covered_to` moved and facts rewritten); `test_after_confirm_writes_no_pan_or_token_to_log` (caplog).
- [ ] **Step 2:** `cd backend && pytest tests/services/import_/test_folio_observations.py tests/services/import_/test_after_confirm.py -q`; expected FAIL `ModuleNotFoundError: app.services.import_.folio_observations`.
- [ ] **Step 3: implement.** `before_values` is the member's pre-import portfolio value (Task 7); pass `{}` here and fill it in Task 7.
- [ ] **Step 4:** re-run; then `pytest tests/services/import_/test_confirm_people.py tests/api/test_imports_people_routes.py -q` to prove confirm still passes (Claude runs the API file); expected PASS.
- [ ] **Step 5: commit** the five files, explicit paths.

## Task 5: Missing-folio check, like with like (Codex-BE)

**Files:** Create `backend/app/services/folio_health/__init__.py`, `backend/app/services/folio_health/missing.py`, `backend/tests/services/folio_health/test_missing.py`.

**Interfaces:** Produces `missing_folios(db: Session, member_id: uuid.UUID) -> list[MissingFolio]` with `MissingFolio(folio_id, last_seen_as_of: date, last_seen_source: str, newer_import_id: uuid.UUID, newer_to: date, last_units: Decimal)`. Rule (spec section 3, T12, S6, S7): a folio is missing when its `last_seen_source` equals the source value of the member's newest confirmed import of that same source value, that import is not the folio's `last_seen_import_id`, that import's `statement_to_date` is later than `last_seen_as_of`, the folio's ledger units at last sighting are above 0.001 (a fully redeemed folio is never missing), and `missing_dismissed_at` is null. A folio last seen by another source value is never compared against this one. `last_units` is the ledger sum, kept as the last known units.

- [ ] **Step 1: failing tests:** `test_same_source_older_sighting_raises` (CAS 30 Sep lists the folio, CAS 31 Oct does not: one result, `last_units` 1204.551); `test_source_change_never_raises` (CAS 30 Sep, then MF Central 28 Nov without the folio, and the folio last seen by CAS: nothing, because the newest MF Central import is compared only against folios last seen by MF Central); `test_mfcentral_vs_mfcentral_raises`; `test_folio_seen_by_other_source_after_is_not_flagged` (last seen by MF Central 28 Nov, newest CAS 31 Oct lacks it); `test_closed_folio_is_not_missing` (units 0); `test_dismissed_is_not_missing`; `test_reappearing_folio_clears` (a later import lists it: `last_seen_import_id` moves, not missing); `test_older_statement_uploaded_later_does_not_raise` (end date not later); `test_cas_only_mfcentral_only_and_mixed_members` (three members in one family, results per member).
- [ ] **Step 2:** `cd backend && pytest tests/services/folio_health/test_missing.py -q`; expected FAIL `ModuleNotFoundError`.
- [ ] **Step 3: implement** one query for the member's newest confirmed import per source value and one for its folios (no query per folio).
- [ ] **Step 4:** re-run; expected PASS. **Step 5: commit** the three files.

## Task 6: Folio health checks, read model, fix marks and routes (Codex-BE)

**Files:** Create `backend/app/services/folio_health/{checks,view,fix,mask}.py`, `backend/app/api/folio_health.py`, `backend/tests/services/folio_health/{test_checks,test_view,test_fix,test_mask}.py`, `backend/tests/api/test_folio_health_routes.py`. Modify `backend/app/services/import_/after_confirm.py` (call `clear_fix_marks_for_import`, `notify_folio_health_changes`).

**Interfaces:** Produces:

```python
CheckKind = Literal["nominee_missing", "nominee_unknown", "kyc_action", "kyc_unknown", "contact_differs", "mobile_unknown", "missing_from_statement", "units_differ"]
Severity = Literal["high", "medium", "info"]     # chips: high k-n, medium k-w, info k-m; "ok" folios have no row
def mask_folio(folio_number: str) -> str          # "••••" + last 4 characters
def mask_email(value: str) -> str                 # "r••••@gmail.com"  (first char, four bullets, domain)
def mask_mobile(value: str) -> str                # "+919800000104" -> "+91 98•••••104"
def health_view(db, *, user_id: uuid.UUID, member_id: uuid.UUID | None, now: datetime) -> FolioHealthOut
def mark_submitted(db, *, user_id: uuid.UUID, folio_id: uuid.UUID, check: CheckKind, now: datetime) -> None   # sets Folio.fix_marked_at
def dismiss_missing(db, *, user_id, folio_id, now) -> None                                                     # sets missing_dismissed_at
def clear_fix_marks_for_import(db, *, import_id: uuid.UUID) -> int
def notify_folio_health_changes(db, *, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID], before: FolioHealthSnapshot, now: datetime) -> None
```

`FolioHealthOut` is `{as_of: date | None, folio_count, counts: {nominee_missing, kyc_action, contact_differs, missing, all_good}, banners: [{kind: "unknown_summary" | "cas_contact", member_name, count, email_masked | None}], rows: [{id, folio_id, check, severity, label, member_id, member_name, initial, fund_house, fund_name, folio_masked, source: {kind: "cas" | "mfcentral", detail: "detailed" | "summary" | None, as_of}, detail, detail_secondary, fix: {state: "open" | "submitted", marked_at} | None}], all_folios: [{folio_id, member_id, member_name, initial, fund_name, folio_masked, nominee: {state: "set" | "none" | "unknown" | "from_date", names: [{name, share}], yes_no_only: bool}, kyc, source, last_seen_note}]}`. Check rules: `nominee_missing` (known, `present False`), `nominee_unknown` (unknown fact, reason from `reason_sentence` in `detail`), `kyc_action` (KYC not valid: CAS `NOT OK` or MF Central status on hold or rejected; the label "KYC not validated" for a CAS, "KYC on hold" and so on from the MF Central status text, the reason as `detail`), `kyc_unknown` (info), `contact_differs` (a folio's email hash differs from the member's most common folio email hash; tie goes to the member's own email; compared by hash, never decrypted for the comparison; `detail` "Folio email a••••@yahoo.com, not r••••@gmail.com like the rest"), `mobile_unknown` (info), `missing_from_statement` (Task 5), `units_differ` (`units_check == differs`; label "Units differ", detail "Units differ from your statement by 0.012"; **new strings**, flagged). All good = folios with no row. "Fix" state: `fix_marked_at` set and no newer sighting means `submitted`. `kyc`'s counts tile counts `kyc_action` only; `contact_differs` tile counts that check only; `units_differ` has no tile (Conflict 11).

Routes (`get_data_user`, plain `def`; mutations commit): `GET /folio-health?member_id=&view=attention|all` (omitted `member_id` means the family); `POST /folio-health/{folio_id}/{check}/submitted` (204); `POST /folio-health/{folio_id}/missing/dismiss` (204). A folio of another account answers 404 for all three.

- [ ] **Step 1: failing tests:** `test_mask_*` (the three formats above, a short folio, a missing `@`); `test_nominee_missing_from_detailed_cas`; `test_nominee_unknown_summary_has_reason_sentence`; `test_names_kept_after_mfcentral_yes_no`; `test_kyc_cas_not_ok_vs_mfcentral_on_hold` (newest wins, label says which source); `test_email_differs_by_hash_only` (no decrypt call: monkeypatch the decrypt to fail); `test_cas_only_member_email_marked_from_request_and_mobile_unknown`; `test_counts_strip_and_all_good_counts`; `test_mark_submitted_keeps_check_open` (the row is still listed, `fix.state == "submitted"`, count unchanged); `test_newer_statement_reopens_or_clears` (after an import dated after `fix_marked_at`: nominee now present clears the mark and the row; still absent clears the mark and the row shows `fix None`, so "How to fix" returns); `test_dismissed_missing_stays_dismissed_after_next_import`; `test_notification_on_new_issue_and_on_fix` (`notify` called once per account with `kind="folio_health_change"`, `dedupe_key=f"folio_health:{user_id}:{import_id}"`, facts hold member names and counts, no fund names or folio numbers); `test_nothing_changed_sends_nothing`; `test_family_scope_and_member_scope`; `test_all_three_ways_in` (CAS-only, MF Central-only, mixed members in one family: rows name each source; S7: a change of source raises no missing row). `test_folio_health_route.py`: `test_other_accounts_folio_is_404` (all three routes), `test_api_masks_contacts` (response text contains no `@gmail.com` local part beyond the first character, no raw mobile, no full folio number), `test_needs_login`.
- [ ] **Step 2:** `cd backend && pytest tests/services/folio_health tests/api/test_folio_health_routes.py -q`; expected FAIL `ModuleNotFoundError: app.services.folio_health.checks`.
- [ ] **Step 3: implement.** Read facts once for all the folios in scope (`read_facts(db, folio_ids)`); no per-folio query.
- [ ] **Step 4:** re-run; expected PASS (Claude runs the route file).
- [ ] **Step 5: commit** the files, explicit paths.

## Task 7: Import change summary (Codex-BE)

**Files:** Create `backend/app/services/import_/change_summary.py`, `backend/tests/services/import_/test_change_summary.py`, `backend/tests/api/test_imports_confirm_change_summary.py`. Modify `backend/app/services/import_/schemas.py` (`PersonConfirmResult.change_summary: ChangeSummaryOut | None = None`), `backend/app/services/import_/after_confirm.py`, `confirm_people.py` (read `before_values`, attach the summary to each result).

**Interfaces:** Produces `ChangeSummaryOut {member_id, member_name, statement_to: date | None, replaces_to: date | None, new_transactions: int, breakdown: {sip_instalments, purchases, redemptions, switches, other}, new_funds: [str], new_folios: int, value_change: Decimal | None, missing_folios: [{folio_masked, fund_name, last_seen_as_of}]}` and `build_change_summary(db, *, import_id, member_id, before_value: Decimal | None) -> ChangeSummaryOut`. `replaces_to` is the member's coverage end for the same source before this import. `new_funds` come from the existing `find_new_funds` (suppressed for an onboarding upload, as today). `value_change` is the member's portfolio value at the latest stored NAV after the import minus the value before it, `None` when the member had no holdings before or the valuation is unavailable (**Conflict 8**: the spec does not define this row; it is built behind this one function so the owner can drop it). `missing_folios` come from Task 5 for this member and this import's source value.

- [ ] **Step 1: failing tests:** `test_counts_and_breakdown` (2 rows: one SIP, one purchase; spec example "3 SIP instalments, 1 redemption, 1 new folio" as a second fixture); `test_new_fund_names_and_new_folio_count`; `test_replaces_to_is_previous_coverage_end`; `test_missing_folio_listed_with_masked_number`; `test_value_change_none_without_prior_holdings`; `test_nothing_new_statement_still_has_summary` (0 new rows, `replaces_to` set: T10); `test_summary_carries_no_pan_or_amount_beyond_value_change`; `test_confirm_response_has_one_summary_per_person` (route, Claude runs); `test_onboarding_upload_has_no_new_funds` (existing behaviour kept).
- [ ] **Step 2:** `cd backend && pytest tests/services/import_/test_change_summary.py tests/api/test_imports_confirm_change_summary.py -q`; expected FAIL `ModuleNotFoundError`.
- [ ] **Step 3:** implement; **Step 4:** re-run, expect PASS (also re-run `tests/api/test_imports_confirm_new_funds.py`); **Step 5:** commit the files.

## Task 8: Monthly reminder job, per-member switch, settings route (Codex-BE)

**Files:** Create `backend/app/services/freshness_reminders.py`, `backend/scripts/jobs/send_monthly_reminders.py`, `backend/app/api/reminders.py`, `backend/tests/services/test_freshness_reminders.py`, `backend/tests/api/test_reminder_routes.py`.

**Interfaces:** Consumes `family_freshness`, `notify`, `get_setting`. Produces:

```python
@dataclass(frozen=True)
class ReminderFacts:   # the exact `facts` mapping given to notify() for kind "monthly_reminder"
    head_first_name: str; month: str                      # "2026-12"
    due: list[dict]            # {member_name, status, last_date, days, last_route, offer_fetch: bool}
    no_statement: list[dict]   # {member_name, added_on}
    up_to_date: list[dict]     # {member_name, source, date}
    worth_noting: list[str]    # at most 3, from worth_noting_facts(); [] until P1-c2
    mfc_live: bool
def build_reminder(db, user_id: uuid.UUID, now: datetime) -> ReminderFacts | None
def send_monthly_reminders(db, now: datetime, *, force: bool = False) -> ReminderRun   # counts only
def still_due(db, notification) -> bool
def notify_no_statement(db, user_id, member_id, now) -> Notification | None
def worth_noting_facts(db, user_id, now) -> list[str]    # seam, returns []
```

`send_monthly_reminders` runs only when `now.day == get_setting(db, "reminders.day_of_month", 10)` or `force`; for each account with at least one member due, outdated or without a statement (members whose `reminders_off_at` is set are skipped) it calls `notify(account_id=user.id, kind="monthly_reminder", facts=asdict(...), dedupe_key=f"monthly_reminder:{user.id}:{now:%Y-%m}")`. Snooze, per-kind switches, the weekly cap, quiet hours and unsubscribe are `notify`'s (P1-0a) and are not re-implemented. `offer_fetch` is true only when `route_offer` for that member includes `fetch_mfcentral`; the email never offers a fetch the quota would refuse. The run also emits `notify(kind="no_statement_member", dedupe_key=f"no_statement:{member_id}:{now:%Y-%m}")` per member with no statement (kind requested in Conflict 3; until it exists in P1-0a's seed the call is skipped and logged once). Routes: `GET /reminders/settings` returns `{head_name, email_masked, email_verified, members: [{member_id, name, last_source, last_date, on}]}`; `PUT /reminders/members/{member_id}` body `{on: bool}` sets `reminders_off_at` (404 for another account's member). Snooze and per-kind switches use `PUT /notifications/preferences` (P1-0a), not this route.

**The reminder email's exact text (FR state 9) is the template for P1-0a's outbox; flagged to Claude.** Subject and body, with example data: "Rahul, 2 people's data needs an update"; "Your family's numbers are only as current as the last statement. Here's who is due this month:"; per due member: name, "Last CAS ran to 24 Oct (47 days ago)" (MF Central: "Last MF Central fetch was on 28 Nov (2 days ago)", new string), button "Upload Priya's CAS" (or "Fetch Priya's data from MF Central", new string, only when `offer_fetch`); per no-statement member: "Not added yet: no statement since you added her on 30 Nov" and button "Add Asha's statement" (gendered "her": use "since you added Asha on 30 Nov", Conflict 6); a line "Faster: Fetch from MF Central with one OTP." only when `mfc_live` and at least one `offer_fetch`; "Rahul is up to date (MF Central, 28 Nov)."; footer "You get this because monthly reminders are on. Change in Settings › Notifications · Snooze for a month · Unsubscribe". From "Unifolio <updates@unifolio.in>"; no pixels, no amounts, no fund names.

- [ ] **Step 1: failing tests:**

```python
def test_nobody_due_sends_nothing(...): ...                    # all members current -> notify never called
def test_member_switch_off_is_skipped(...): ...                # the only due member has reminders_off_at -> nothing
def test_second_run_same_month_is_deduped(...): ...            # run twice on the 10th: notify returns None the 2nd time; one row
def test_runs_only_on_configured_day(...): ...                 # day 9 and day 11 do nothing; app_settings day 12 moves it; force=True runs
def test_facts_hold_no_amounts_or_fund_names(...): ...         # json.dumps(facts) has no "₹", no scheme name, no 4-digit folio tail
def test_due_member_names_route_and_offer(...): ...            # CAS member: last_route upload_cas, offer_fetch False when flag off
def test_offer_fetch_false_when_quota_refuses(...): ...        # budget_spent / wait_until -> offer_fetch False
def test_mfcentral_only_and_mixed_members(...): ...            # Rahul mfcentral current, Priya cas due: one entry, Rahul in up_to_date
def test_still_due_false_after_upload(...): ...                # notification facts list Priya; she becomes current; still_due False
def test_worth_noting_capped_at_three(...): ...                # seam monkeypatched to 5 strings -> 3
def test_no_statement_member_in_facts(...): ...                # Asha, added 30 Nov, no import
def test_head_of_family_is_the_recipient(...): ...             # account_id is the user; head_first_name is the is_head member's
```

  `test_reminder_routes.py`: `test_settings_masks_email`, `test_switch_sets_and_clears_column`, `test_other_accounts_member_is_404`.
- [ ] **Step 2:** `cd backend && pytest tests/services/test_freshness_reminders.py tests/api/test_reminder_routes.py -q`; expected FAIL `ModuleNotFoundError: app.services.freshness_reminders`.
- [ ] **Step 3:** implement; the script is `main()` opening `SessionLocal`, calling `send_monthly_reminders`, printing counts only (never a name or address), `--force` and `--day` arguments for the Admin "run now".
- [ ] **Step 4:** re-run; expected PASS. **Step 5:** commit the files.

---

## Task 9: RT-NT notifications foundation and red tests (Codex-RT)

**Files:** Create `frontend/src/features/notifications/{types.ts,api.ts,notificationsCopy.ts,fixtures.ts,timeLabel.ts}`, tests `api.test.ts`, `timeLabel.test.ts`, `BellButton.test.tsx`, `NotificationsPopover.test.tsx`, `NotificationsPage.test.tsx`, `NotificationsSettingsPanel.test.tsx` (red: components do not exist). Branch `batch/p1-b-rt`. Starts in wave 1 from the contract.

**Interfaces:** Consumes the contract routes. Produces (exact):

```ts
export interface NotificationItem { id: string; kind: string; title: string; body: string; link: string | null; read_at: string | null; created_at: string }
export interface KindPreference { kind: string; in_app: boolean; email: boolean; can_turn_off: boolean; required: boolean }
export interface PreferencesResponse { kinds: KindPreference[]; snooze_until: string | null }   // shape assumed; Conflict 3
export function listNotifications(p: { unread?: boolean; kind?: string; limit?: number }): Promise<NotificationItem[]>
export function getUnreadCount(): Promise<{ count: number }>
export function markRead(id: string): Promise<void>; export function markAllRead(): Promise<void>
export function getPreferences(): Promise<PreferencesResponse>; export function putPreferences(body: Partial<PreferencesResponse> & { kinds?: KindPreference[] }): Promise<PreferencesResponse>
export function useNotifications(opts?: { limit?: number }): { items: NotificationItem[]; unread: number; status: "loading" | "ready" | "error"; markRead(id: string): Promise<void>; markAllRead(): Promise<void>; reload(): void }
export function formatNotificationTime(iso: string, now: Date): string
```

`formatNotificationTime`: under 1 hour "N h ago" with a minimum of "1 h ago" (the mockup shows "2 h ago"; under an hour "Just now" is new), yesterday "Yesterday", older "28 Nov", and with the year when it is not this year ("28 Nov 2025", new). No `Intl`, no `toFixed`. Copy file `notificationsCopy.ts` (every string of the three states, verbatim):

```ts
export const NT = {
  bellLabel: "Notifications", markAll: "Mark all as read", seeAll: "See all", settings: "Settings",
  pageTitle: "Notifications", pageSub: "The last 90 days. Required account and security emails are not listed here.",
  filterAll: "All", filterUnread: (n: number) => `Unread (${n})`, pageMarkAll: "Mark all as read",
  settingsTitle: "Notifications", settingsSub: (head: string) => `Emails go to ${head} (Head of Family). At most one reminder-type email a week; nothing between 9 pm and 8 am.`,
  colWhat: "What", colInApp: "In app", colEmail: "Email", always: "Always",
  requiredNote: "Required: these can't be turned off", remindAbout: "Remind me about", pause: "Pause reminders", pausePlaceholder: "Until… (pick a date)",
  standardLine: "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.",
  // new, not in any mockup (flag for the owner): "No notifications yet", "You are all caught up.", "Notifications could not be loaded.", "Try again", "Just now", "9+" (count cap)
} as const;
export const ROW_LABELS: Record<string, { label: string; sub?: string }> = {
  monthly_reminder: { label: "Monthly update reminder", sub: "On the 10th, only if someone is due" },
  no_statement_member: { label: "Members with no statement yet", sub: "Inside the monthly email" },
  journal_review_due: { label: "Journal review dates" },
  report_ready: { label: "Reports ready", sub: "Email only if you left the page" },
  registrar_request_update: { label: "Statement requests and arrivals (Vault)" },
  folio_health_change: { label: "Folio health", sub: "Inside the monthly email" },
  tax_lot_turning_long_term: { label: "Tax: lots turning long-term, year end" },
  xray_changes: { label: "Top-3 fund changes", sub: "Inside the monthly email" },
  security_account: { label: "Sign-in codes, account and security", sub: "Required: these can't be turned off" },
};
```

`fixtures.ts` holds the mockup's four items (NT 1) plus "Priya's MF Central fetch finished" / "7 folios, 4 new transactions." / "25 Nov" (NT 2), named `fxBellFour`, `fxPageFive`, `fxSettings` (every row on, "Tax" and "Top-3" email switches off as drawn), `fxEmpty`, `fxError`; invented names only.

- [ ] **Step 1: failing tests (write all; they fail because the components are missing):**
  - `BellButton.test.tsx`: `mf-nt-bell` has `aria-label="Notifications"`; `mf-nt-bell-count` shows "2" with two unread and is absent with none; "9+" above nine; click opens `mf-nt-popover`; Esc closes and returns focus to the bell.
  - `NotificationsPopover.test.tsx`: renders `fxBellFour` as four `mf-nt-item`s with the exact titles and bodies and times ("2 h ago", "Yesterday", "28 Nov", "26 Nov"); `mf-nt-item-unread-dot` appears on exactly the first two; unread title has class `font-bold` hook `data-unread="true"`; "Mark all as read" calls `markAllRead` and removes the dots; "See all" navigates to `/notifications`, "Settings" to `/profile/settings/notifications`; clicking an item calls `markRead(id)` then navigates to its `link`; empty state `mf-nt-empty` text "No notifications yet".
  - `NotificationsPage.test.tsx`: header strings; `mf-nt-filter-unread` reads "Unread (2)"; clicking it lists two items; `mf-nt-page-mark-all`; 90-day text; the five items of `fxPageFive`; no kind filter control (the mockup draws none, Conflict 7); error state with "Try again".
  - `NotificationsSettingsPanel.test.tsx`: the nine row labels and subs from `ROW_LABELS` in order; every `mf-nt-switch-<kind>-app` and `-email` present with `role="switch"` and `aria-checked` as in `fxSettings`; the required row shows "—" for in app and the `mf-nt-required-chip` "Always"; toggling a switch calls `putPreferences` with that kind only; a failed save reverts the switch and shows "Could not save. Try again." (new string); the "Remind me about" chips `mf-nt-remind-chip-<memberId>` toggle through `PUT /reminders/members/{id}` (fixture `fxReminderMembers`); the pause date input `mf-nt-pause-input` calls `putPreferences({snooze_until})`; the standard line present.
  - `timeLabel.test.ts`: 2 hours ago, yesterday, a date this year, a date last year, a future time (treated as "Just now").
  - Also assert the guards: every `<button` in the new sources has `data-clickable` and `data-effect`, no banned calls (a `guards.test.ts` in the feature folder in the style of `features/home/guards.test.ts`).
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash "/mnt/d/Unifolio code/Docs/orchestration/wave-fe-check.sh" p1b test features/notifications`; expected FAIL `Cannot find module './BellButton'`.
- [ ] **Step 3:** implement only `types.ts`, `api.ts`, `timeLabel.ts`, `useNotifications` (a small store with a 60-second focus refresh and a refresh after `markRead`), copy and fixtures. Components stay for Tasks 10 to 12.
- [ ] **Step 4:** run `api.test.ts` and `timeLabel.test.ts`; expected PASS; the component tests stay red.
- [ ] **Step 5: commit** the files (explicit paths) on `batch/p1-b-rt`.

## Task 10: Antigravity card, bell and popover (NT state 1)

- **Header:** Antigravity; open `C:\Users\Dell\ag-p1-b`; branch `ag/p1b-nt` (new); cut from `batch/p1-b-rt`. Wave 1.
- **Reference:** set `NT` state 1, files `NT/01-the-bell.html`, `.dark.html`, `.png`, `.dark.png`, `.tree.json`; route `/notifications` (popover over any page). The mockup wins; if it and an owner decision disagree, stop and report.
- **Routes and shell:** none (Claude edits `TopBar.tsx`, Task 13). The component is placed by Claude right of "+ Add data" and left of the divider (Conflict 7).
- **Component tree and files (allowed):** `features/notifications/BellButton.tsx` (button, count, owns open state, closes on Esc and outside press as `Greeting.tsx` does), `NotificationsPopover.tsx` (props `items`, `onMarkAll`, `onOpen`), `NotificationRow.tsx` (shared by popover and page, props `item`, `variant: "popover" | "page"`), `notifications.module.css`. Forbidden: everything else, all `backend/**`, any red test, `TopBar.tsx`.
- **Test ids:** `mf-nt-bell`, `mf-nt-bell-count`, `mf-nt-popover`, `mf-nt-item`, `mf-nt-item-unread-dot`, `mf-nt-mark-all`, `mf-nt-see-all`, `mf-nt-settings`, `mf-nt-empty`. All buttons `data-clickable` plus `data-effect`.
- **States:** (1) loaded, two unread (fixture `fxBellFour`); (2) none unread (no count, no dots, "Mark all as read" hidden); (3) empty; (4) loading (skeleton rows); (5) error (strings in the copy file).
- **Regions, top to bottom, with the reference values:** popover card: class `cd`, `width:400px`, `padding:14px 16px`, `box-shadow:0 12px 32px rgba(0,0,0,.18)`, `z-index:20`; anchored to the bell's right edge (the mockup's `right:150px` is a drawing position, not a rule). Header row `fb`: "Notifications" in the `h3` style (DM Sans 15px 600), "Mark all as read" in the link style (`lnk sm`: 12.5px, 600, `--pos`). Item row `f`: `gap:12px; padding:12px 4px; align-items:flex-start`, top border `1px solid` divider; icon tile 32 by 32, radius 10, card colour, 15px lucide icon (stroke 2); middle block: title `sm` (12.5px) `b7` when unread and `b6` when read, body `xs mu` (11.5px muted) 2px below; right column: time `xs mu`, unread dot 8 by 8, radius 4, accent colour, 6px above. Footer row `fb`: top border, `padding-top:10px`; "See all" left, "Settings" right, both `lnk sm`.
- **Icons by kind (lucide):** `monthly_reminder` and `no_statement_member` Bell (path `M6 16V11a6 6 0 0 1 12 0v5l2 2H4z`), `import_needs_you` TriangleAlert, `report_ready` FileText, `journal_review_due` Pencil; **new, not drawn (flag):** `statement_imported` Download, `cas_forwarded` Mail, `registrar_request_update` Clock, `folio_health_change` ShieldCheck, `tax_lot_turning_long_term` Calendar, `xray_changes` ChartBar, `vault_storage_full` HardDrive, `product_notice` Info, default Bell. The bell button itself is **not drawn in the mockup**: 40 by 40, `ob` look (1px `--bi` border, radius 12, card background), 17px Bell icon, count badge top right (16px circle, accent, white 10px bold). New strings (flagged): "No notifications yet", "You are all caught up.", "Just now", "9+".
- **Accessibility:** the bell is a button with `aria-haspopup="dialog"` and `aria-expanded`; the popover is `role="dialog" aria-label="Notifications"` and takes focus on open; Esc closes and returns focus; the count is announced via the bell's `aria-label` ("Notifications, 2 unread"); the unread dot is `aria-hidden`; reduced motion respected.
- **Fidelity gate:** master Task M3 at 1440x810, 1280x600, 1536x730, light and dark, states 1 to 3 beside `NT/01-the-bell.png`; every difference is returned as selector, expected, found.
- **Commands:** `wave-fe-check.sh ag-p1b-nt test features/notifications/BellButton.test.tsx features/notifications/NotificationsPopover.test.tsx` then `types` and `lint`.

## Task 11: Antigravity card, notifications page (NT state 2)

- **Header:** Antigravity; `C:\Users\Dell\ag-p1-b`; branch `ag/p1b-nt` (reuse); wave 1.
- **Reference:** `NT/02-all-notifications.*`; route `/notifications` (registered by Claude, Task 13; `layout: app`, `scope: none`).
- **Files (allowed):** `features/notifications/NotificationsPage.tsx`, reuse `NotificationRow.tsx`, `notifications.module.css`. Forbidden: everything else.
- **Test ids:** `mf-nt-page`, `mf-nt-filter-all`, `mf-nt-filter-unread`, `mf-nt-page-mark-all`, `mf-nt-page-item`, `mf-nt-item-unread-dot`, `mf-nt-page-empty`.
- **States:** (1) All with five items and two unread; (2) Unread filter (two items); (3) empty; (4) loading; (5) error.
- **Regions:** page header `ph`: `h1` "Notifications" (DM Sans 24px 600), `sub` (14px, `--tb`, 8px below) "The last 90 days. Required account and security emails are not listed here."; at the right a `seg` control (border 1px divider, radius 10, padding 3, gap 2, segments 13px; the active one `--el` background, 600, shadow `0 1px 2px rgba(0,0,0,.08)`) with "All" and "Unread (2)", then a small outline button `btn o s` (32px high, padding 0 12px, radius 9, 13px, 600) "Mark all as read"; below, one `cd` card (padding 20, radius 14, border 1px divider) holding `NotificationRow` items with the page variant (the same row as the popover, no card shadow). Standard line under the card (new placement, flagged).
- **Accessibility:** the segmented control is a `role="tablist"`-free pair of toggle buttons with `aria-pressed`; list is `ul`; links are anchors; focus ring from tokens.
- **Gate and commands:** as Task 10, `NT/02-all-notifications.*`; `wave-fe-check.sh ag-p1b-nt test features/notifications/NotificationsPage.test.tsx`.

## Task 12: Antigravity card, Profile › Settings › Notifications (NT state 3, FR state 10)

- **Header:** Antigravity; `C:\Users\Dell\ag-p1-b`; branch `ag/p1b-nt` (reuse); wave 2 (after P1-0a's preference route exists).
- **Reference:** `NT/03-settings-notifications.*` is the page; `FR/10-settings-notifications.*` and `04/07-notifications.*` draw earlier versions of the same page with different rows (Conflict 3): this task builds NT 3 exactly and **does not** build the extra rows of FR 10 and 04 7 ("Change summary after each import", "Journal prompts", "Send reminders to / Change", the "Snooze…" button) unless the owner says so. Route `/profile/settings/notifications` (existing, today "Coming soon"; Claude switches it to `NotificationsSettingsWrapper`, Task 13).
- **Files (allowed):** `features/notifications/NotificationsSettingsPanel.tsx`, `SettingsSwitchRow.tsx`, `notifications.module.css`. The panel renders inside `ProfileFrame`'s content area (the wrapper supplies the frame). Forbidden: `profile-v2/**`, the old `ComingSoonPage`.
- **Test ids:** `mf-nt-settings-page`, `mf-nt-settings-row-<kind>`, `mf-nt-switch-<kind>-app`, `mf-nt-switch-<kind>-email`, `mf-nt-required-chip`, `mf-nt-remind-chip-<memberId>`, `mf-nt-pause-input`.
- **Regions:** card `cd`: `h2` "Notifications" (18px 600), `sm bd` line (12.5px, `--tb`, 4px below) from `NT.settingsSub`; a table (margin-top 14, 13px, header 11px uppercase 600 `--tm`) with columns What, In app, Email; each row: `<b>` label and an `xs mu` sub-line; switches are 36 by 20 pills, on = accent, off = divider (`sw`, `sw off`); the required row: "—" under In app and a `chip k-m` ("Always", lock icon) under Email; below the table a two-column grid (`1fr 1fr`, gap 14, margin-top 16): left "Remind me about" (`lbl` 13px 600) with one `chip k-pos` per member (selected = green chip, deselected = `k-m` grey chip with the name struck through is **not drawn**: new, flagged; the deselected look is the grey chip), right "Pause reminders" with an input (`inp ph`, 40px high, radius 10) with placeholder "Until… (pick a date)"; a date picker is the existing `DateRangeCalendar`-free native `type="date"`.
- **States:** loaded; saving a switch (optimistic with revert on error); a required row; all reminder members off; paused (date shown); loading skeleton; error.
- **Accessibility:** each switch is `role="switch"` with `aria-checked` and a label "`<row label>`, in app" or "`<row label>`, email"; chips are `aria-pressed` toggle buttons.
- **Gate and commands:** M3 against `NT/03-settings-notifications.*` light and dark; `wave-fe-check.sh ag-p1b-nt test features/notifications/NotificationsSettingsPanel.test.tsx`.

## Task 13: Shell for NT (Claude)

**Files:** Modify `frontend/src/shell/layout/TopBar.tsx` (+ `TopBar.test.tsx`), `frontend/src/shell/routes/profile-settings-notifications.route.tsx`. Create `frontend/src/shell/routes/notifications.route.tsx`, `frontend/src/shell/wrappers/NotificationsSettingsWrapper.tsx` (+test).

- [ ] **Step 1 (tests first):** `TopBar.test.tsx`: `mf-nt-bell` is present between "+ Add data" and the divider; with the mock count 3 the badge reads "3"; the existing buttons and order are unchanged. `wrappers.test.tsx`: `/notifications` resolves to the page route; the settings route resolves to `NotificationsSettingsWrapper`.
- [ ] **Step 2:** run `wave-fe-check.sh p1b test shell/layout/TopBar.test.tsx shell/routes/wrappers.test.tsx`; expect FAIL on the missing bell.
- [ ] **Step 3:** add `<BellButton />` to `TopBar`; route `{ id: "notifications", path: "/notifications", label: "Notifications", icon: Bell, section: null, order: 0, parentId: null, layout: "app", scope: "none", status: "live", title: "Notifications", page: () => import("../../features/notifications/NotificationsPage") }`; the settings route page becomes the wrapper (`ProfileFrame` plus `NotificationsSettingsPanel`, the way `ImportHealthWrapper` composes). Remove the `notifications` variant from `ComingSoonPage` only after its test is updated (the "Today Unifolio only emails you the code" line is retired).
- [ ] **Step 4:** re-run, expect PASS; `types`; `lint`. **Step 5:** commit explicit paths. (The Home bell sits on every page; the `TopBar` edit is queued first in the TopBar ownership order, P1-b then P1-c2.)

---

## Task 14: RT-FR freshness foundation and red tests (Codex-RT)

**Files:** Create `frontend/src/lib/freshness/{types.ts,api.ts,useFreshness.ts,format.ts,freshnessCopy.ts,fixtures.ts}` and tests `api.test.ts`, `format.test.ts`, `useFreshness.test.tsx`, and in `frontend/src/components/freshness/` the red tests `FamilyDataPopover.test.tsx`, `UpdateMenu.test.tsx`, `FreshnessBar.test.tsx`, `FreshnessPill.test.tsx`, `LastStatementCell.test.tsx`; `frontend/src/components/mf/ChangeSummaryDialog.test.tsx`; modify `features/home/sections/Greeting.test.tsx` (the old popover tests move to the new strings; list below). Branch `batch/p1-b-rt`.

**Interfaces (exact):**

```ts
export type FreshnessStatus = "up_to_date" | "due_soon" | "outdated" | "no_statements";
export type Route = "upload_cas" | "fetch_mfcentral";
export interface FreshnessRow { member_id: string; name: string; relation: string; status: FreshnessStatus; days: number | null; last_date: string | null; source: "cas" | "mfcentral" | null; detail: "detailed" | "summary" | null; next_due: string | null; sources: { source: "cas" | "mfcentral"; covered_to: string; detail: "detailed" | "summary" | null }[]; last_route: Route | null; routes: Route[]; note: "wait_until" | "paused" | "not_responding" | null; wait_until: string | null; fetched_at: string | null; reminders_on: boolean }
export interface FreshnessResponse { as_of: string; amber_days: number; red_days: number; mfc_live: boolean; rows: FreshnessRow[] }
export function getFreshness(): Promise<FreshnessResponse>
export function useFreshness(): { data: FreshnessResponse | null; status: "loading" | "ready" | "error"; reload(): void }
export function rowsInScope(rows: FreshnessRow[], scope: { viewMode: "aggregate" | "member"; memberId: string | null }): FreshnessRow[]
export function chipText(rows: FreshnessRow[], dataLine: string | null): { text: string; tone: "ok" | "warn" }
export function barModel(rows: FreshnessRow[]): { names: string[]; rows: FreshnessRow[] } | null   // outdated only
export function ageText(days: number | null): string            // "today" | "1 day" | "37 days"
export function dismissBar(userId: string, now: number): void; export function barDismissed(userId: string, now: number): boolean   // 7 days, localStorage in try/catch
export function formatDayMonth(iso: string): string             // "24 Oct" (reuses lib/format formatDate)
```

`freshnessCopy.ts` (verbatim from the mockups; the strings marked new are flagged for the owner):

```ts
export const FR = {
  popoverTitle: "Family data", popoverSub: "How current each person's numbers are",
  up: "Up to date", soon: "Due soon", out: "Outdated", update: "Update",
  casDetailed: "CAS · detailed", casSummary: "CAS · summary", mfc: "MF Central",
  rowCas: (to: string, age: string) => `CAS · statement up to ${to} · ${age}`,
  rowMfc: (on: string, age: string) => `MF Central · fetched ${on} · ${age}`,
  rowMfcToday: (time: string) => `MF Central · fetched today ${time}`,           // "10:42"
  rowCasToday: (to: string) => `CAS · statement up to ${to} · today`,
  nextFetch: (when: string) => `Next fetch ${when}`,                              // "tomorrow" | "from 3 Dec"
  notResponding: "MF Central isn't responding right now.",
  footnoteDefault: "We email you on the 10th if anyone's data is over 30 days old.", manage: "Manage",
  footnoteMfc: "MF Central fetches are limited because each one costs us (the limit is set in Admin). Uploading a CAS is not limited.",
  footnoteDown: "When MF Central can't be used, Upload CAS always works.", whyLimit: "Why is there a limit?",
  footnoteBoth: "Whichever came in last counts: a CAS statement end date or an MF Central fetch date.",
  newest: (src: string, on: string, age: string) => `Newest: ${src} · ${on} · ${age}`, used: "← used",
  menuTitle: (name: string) => `Update ${name}'s data`, menuUpload: "Upload a new CAS",
  menuUploadSub: (name: string, on: string) => `How ${name} updated last time (${on})`, menuFetch: "Fetch from MF Central",
  chipOne: (name: string, days: number) => `${name}'s data is ${days} days old`,
  barOne: (name: string) => `${name}'s values may be outdated.`, barLink: (name: string) => `Update ${name}'s data`,
  pillOne: (name: string, days: number) => `${name} · ${days} days old`,
  dataAsOn: "Data as on", noData: "No data yet", importStatement: "Import statement",   // the last two are today's live strings, kept
  // new, not in any mockup (flag for the owner): chipMany "N members' data is out of date"; barLast "The last statement is up to {date} ({n} days)." (neutral wording instead of "Her", Conflict 6); barMany "Values may be outdated for {A and B}."; barManyLink "Open Family Members"; waitLine "Next MF Central fetch from {date}. Need it sooner? Upload a CAS."; paused "MF Central fetches are paused for now."; "1 day"; dismiss aria-label "Dismiss for a week"
} as const;
```

Fixtures (invented): `fxAllCurrent` (Rahul, Priya, Asha all current), `fxPriyaOutdated` (Priya CAS to 24 Oct, 37 days; Rahul MF Central 28 Nov, 2 days; Asha CAS to 31 Oct, 30 days, due soon: FR 3), `fxMfcFetchedToday` (FR 6), `fxMfcPausedAndDown` (FR 7: Rahul not responding, Priya next fetch from 3 Dec), `fxBothSources` (FR 8), `fxAshaFiftySeven` (04 set: Asha 57 days, Priya 33 days due soon), `fxNoStatement`, `fxFlagOff` (`routes: ["upload_cas"]`, `mfc_live False`), `fxTwoOutdated`, plus change-summary `fxChangeSummary` (Asha, "Up to 31 Oct 2026", replaces "30 Sep 2026", 2 new transactions, new fund "Delta Short Duration", value change "+₹18,240", missing folio "••••4471" Beacon Liquid).

- [ ] **Step 1: failing tests (exact assertions):**
  - `format.test.ts`: `chipText(fxAllCurrent.rows, "Data from 3 of 3 family members")` is `{ text: "Data from 3 of 3 family members", tone: "ok" }` (unchanged chip, Review Focus 1); `chipText(fxPriyaOutdated.rows, ...)` is `{ text: "Priya's data is 37 days old", tone: "warn" }`; due-soon-only rows are `warn` and name the member; `barModel(fxPriyaOutdated.rows)` names Priya only (Asha 30 days is due soon, no bar); `barModel(fxAllCurrent.rows)` is `null`; `ageText(0)` "today", `ageText(2)` "2 days"; `barDismissed` is false at once, true after `dismissBar`, false again 7 days plus 1 ms later, and false with no throw when `localStorage` throws; `rowsInScope` for a member scope returns that member only.
  - `FamilyDataPopover.test.tsx` (props `rows`, `mfcLive`, `onUpload(memberId)`, `onFetch(memberId)`, `onManage()`): `fxPriyaOutdated`: heading "Family data" and sub; three `mf-fr-row-<id>` with the exact subtitles ("MF Central · fetched 28 Nov · 2 days", "CAS · statement up to 24 Oct · 37 days", "CAS · statement up to 31 Oct · 30 days"); chips "MF Central" and "CAS · detailed"; statuses "Up to date", "Outdated", "Due soon" in `mf-fr-status-<id>`; `mf-fr-update-<id>` only on Priya and Asha; footnote `mf-fr-footnote` equals `footnoteDefault` plus the "Manage" link; `fxMfcFetchedToday`: Rahul's row "MF Central · fetched today 10:42" with `mf-fr-note-<id>` "Next fetch tomorrow" and footnote `footnoteMfc`; `fxMfcPausedAndDown`: Rahul's `mf-fr-note` "MF Central isn't responding right now." beside an Update button and Priya's "Next fetch from 3 Dec"; footnote `footnoteDown` with the "Why is there a limit?" link; `fxBothSources`: both sources listed, "← used" on the MF Central line, footnote `footnoteBoth`; `fxNoStatement`: "No data yet" and an "Import statement" button calling `onUpload(id)`; flag off (`fxFlagOff`): no text contains "MF Central" anywhere in the popover, including notes (Review Focus 3 and spec).
  - `UpdateMenu.test.tsx` (props `row`, `onUpload`, `onFetch`, `onClose`): title "Update Priya's data"; the route used last first and highlighted (`data-preferred="true"`): Priya (CAS last) lists "Upload a new CAS" first, sub "How Priya updated last time (24 Oct)", then "Fetch from MF Central" only when `routes` includes it; a member last updated by MF Central lists the fetch first; `routes == ["upload_cas"]` skips the menu entirely and Update calls `onUpload(id)` at once (FR 4); `note == "wait_until"` shows `waitLine` and no fetch row; Esc closes.
  - `FreshnessBar.test.tsx`: `mf-fr-bar` for `fxPriyaOutdated`: bold "Priya's values may be outdated." then the neutral sentence and the link `mf-fr-bar-link` "Update Priya's data" (calls `onUpdate(memberId)`); dismiss `mf-fr-bar-dismiss` with the aria-label hides it and sets the week; nothing renders for `fxAllCurrent` or only due-soon; `fxTwoOutdated` shows the plural strings and the link "Open Family Members".
  - `FreshnessPill.test.tsx`: `mf-fr-pill` "Priya · 37 days old" for one outdated in view, absent otherwise; with two it shows two pills.
  - `LastStatementCell.test.tsx`: "24 Oct 2026" with a quiet amber "· Due soon" for Priya, "30 Sep 2026" with "· 57 days old" for Asha (04 6), a button "Update" (`mf-fr-update-<id>`, primary style) for due members and "Add statement" (outline) for up-to-date, "No statement yet" (new string) for none.
  - `ChangeSummaryDialog.test.tsx`: title "Asha's statement is in", sub "Up to 31 Oct 2026 · replaces the one up to 30 Sep 2026", eyebrow "Since the last statement", rows "New transactions" `2`, "New fund" `Delta Short Duration`, "Value change" `+₹18,240` with the positive class hook; the warning bar `mf-fr-cs-missing` "Folio ••••4471 (Beacon Liquid) is missing from this statement. It may be registered with a different email or mobile." with link `mf-fr-cs-link` "Check folio health" navigating to `/profile/folio-health`; button `mf-fr-cs-done` "Done"; no "New fund" row when none, no "Value change" row when null, no warning when no missing folio; several people: one dialog at a time, "Done" advances; CAS-only, MF Central-only and mixed fixtures all render.
  - `Greeting.test.tsx` changes: the chip keeps `data-testid="members-chip"`; with `fxAllCurrent` the chip text and classes are as today; with `fxPriyaOutdated` the text is "Priya's data is 37 days old" and `data-tone="warn"`; the popover is `role="dialog"` named "Family data"; the old strings "Data imported" no longer appear (they become the rows above); the old "Import statement" button for a member with no data still calls `onImport(memberId)`.
- [ ] **Step 2:** `wave-fe-check.sh p1b test lib/freshness components/freshness components/mf/ChangeSummaryDialog.test.tsx features/home/sections/Greeting.test.tsx`; expected FAIL `Cannot find module './FamilyDataPopover'`.
- [ ] **Step 3:** implement only `lib/freshness/*` (no components). **Step 4:** run `lib/freshness`; expected PASS; component tests stay red. **Step 5:** commit explicit paths on `batch/p1-b-rt`.

## Task 15: Antigravity card, Home chip, family-data popover, update menu and slim bar

- **Header:** Antigravity; `C:\Users\Dell\ag-p1-b`; branch `ag/p1b-fr` (new); cut from `batch/p1-b-rt`. Wave 2.
- **Reference:** `FR` states 1 to 4, 6, 7, 8 and `04` states 2 and 3: `FR/01-home-today-what-the-chip-is.*`, `FR/02-someone-is-out-of-date.*`, `FR/03-chip-opened-date-and-source.*`, `FR/04-update-the-right-route.*`, `FR/06-mf-central-fetched-today.*`, `FR/07-mf-central-paused-or-not-responding.*`, `FR/08-one-member-both-sources.*`, `04/02-home-someone-outdated.*`, `04/03-home-chip-opened.*` (`.dark.html`, `.png`, `.dark.png`, `.tree.json`). Route `/home`. The `FR` pages show the three-row popover with source chips; the `04` pages show the same popover without chips: **FR wins** (newer).
- **Files (allowed):** `components/freshness/{FamilyDataPopover,UpdateMenu,FreshnessBar}.tsx`, `components/freshness/freshness.module.css`. Forbidden: `Greeting.tsx` and every other file (Claude wires them, Task 19), all red tests.
- **Component tree:** `FamilyDataPopover({ rows, mfcLive, onUpload, onFetch, onManage })` renders `FamilyDataRow` per member and holds the open `UpdateMenu`; `UpdateMenu({ row, onUpload, onFetch, onClose })`; `FreshnessBar({ rows, onUpdate, onOpenFamily, userId })`.
- **Test ids:** `mf-fr-popover`, `mf-fr-row-<memberId>`, `mf-fr-status-<memberId>`, `mf-fr-update-<memberId>`, `mf-fr-note-<memberId>`, `mf-fr-footnote`, `mf-fr-menu`, `mf-fr-menu-upload`, `mf-fr-menu-mfc`, `mf-fr-bar`, `mf-fr-bar-link`, `mf-fr-bar-dismiss`.
- **States table:**

| State | Trigger (fixture) | What changes | Reference |
|---|---|---|---|
| All current | `fxAllCurrent` | chip unchanged (Claude); popover rows all "Up to date" | `FR/01` |
| One outdated | `fxPriyaOutdated` | bar above the greeting; chip amber; popover Update on Priya and Asha | `FR/02`, `FR/03`, `04/02`, `04/03` |
| Update menu | click Update on Priya | menu with the route used last first | `FR/04` |
| Fetched today | `fxMfcFetchedToday` | Rahul "fetched today 10:42", "Next fetch tomorrow"; MF Central footnote | `FR/06` |
| Paused or down | `fxMfcPausedAndDown` | "isn't responding" beside Update; "Next fetch from 3 Dec"; down footnote | `FR/07` |
| Both sources | `fxBothSources` | newest line plus both source lines, "← used" | `FR/08` |
| Flag off | `fxFlagOff` | no "MF Central" text, Update goes straight to the CAS choice | `FR/04` note |

- **Regions, popover (top to bottom):** card `cd`, `position:absolute; right:0; top:46px; width:470px; z-index:4; padding:16px; box-shadow:0 16px 40px rgba(0,0,0,.16)`; title row `fb` (margin-bottom 6): "Family data" `h3` (DM Sans 15px 600) and `xs mu` sub; one row per member: `rw` with `align-items:flex-start; padding:10px 0`: left `f` with an `av s` avatar (initial, colour from the member's palette index `--c1` to `--c7`), then a block: name `b sm`, a line `xs mu` (2px above), a chip line (4px above, chip `k-i` for MF Central or `k-m` for CAS, `font-weight:500`, with a small icon); right `f` (gap 8): status `xs b6 f` (gap 5, `white-space:nowrap`, 6px dot: accent and `--pos` text when up to date, `--wt` amber when due or outdated), note `xs mu` with a clock icon, and the Update button `btn o s` at `height:28px; padding:0 10px; font-size:12px`; footnote `xs mu` with the link. Menu: card `cd` `width:330px; padding:12px; box-shadow:0 16px 40px rgba(0,0,0,.2)`, title `xs mu b6` uppercase 0.06em; two option rows `f` `padding:10px; border-radius:10px` (the preferred row background `--posbg`), icon tile `tile-ic`; strings from the copy file. Bar: `ban b-w` (`background:--wbg; border:1px solid --wbd; border-radius:12px; font-size:13px; line-height:1.45`) with `margin-bottom:16px; align-items:center; padding:9px 14px`; warning icon `--wt`; text `flex:1` with bold lead; link `lnk` (600, `--pos`); a muted X button at the right.
- **Tokens:** values by `Docs/orchestration/mf-mockups/token-map.md` (`--wbg`, `--wbd`, `--wt`, `--posbg`, `--pos`, `--hov`, `--dv`); amber and "k-i" indigo chips map to the live `--warn*` and info tokens; any value with no token is escalated, not invented.
- **Accessibility:** popover `role="dialog"` aria-label "Family data"; the menu is a `role="menu"`; Esc closes the menu first, then the popover; Enter activates; focus returns to the Update button; the bar is `role="status"`.
- **Gate and commands:** M3 for every state above in both themes against the named PNGs; `wave-fe-check.sh ag-p1b-fr test components/freshness/FamilyDataPopover.test.tsx components/freshness/UpdateMenu.test.tsx components/freshness/FreshnessBar.test.tsx`.

## Task 16: Antigravity card, analytics pill and bar (FR 5, 04 5)

- **Header:** Antigravity; `ag-p1-b`; branch `ag/p1b-fr` (reuse). Wave 2.
- **Reference:** `FR/05-analytics-pages.*`, `04/05-analytics-banner.*`; route `/portfolio/mutual-funds/performance` (every tab).
- **Files:** `components/freshness/FreshnessPill.tsx`, `FreshnessStrip.tsx` (the whole "Data as on" row, props `{ navAsOf, statementsTo, rows, onUpdate, onOpenFamily, userId }`), `freshness.module.css`. Forbidden: `MutualFundsFrame.tsx`, `DateStrip.tsx` (Claude places it, Task 19; Conflict 5 lists the live gap).
- **Test ids:** `mf-fr-asof-bar`, `mf-fr-pill`, `mf-fr-bar`, `mf-fr-bar-link`, `mf-fr-bar-dismiss`.
- **Regions:** row `ds`: `display:flex; gap:12px; border:1px solid --dv; background:--el; border-radius:12px; padding:8px 16px; font-size:12px; margin-bottom:16px`: "Data as on" (`mu b6`), "NAV 25 Nov 2026", "·", "Statements up to 31 Oct 2026", then the pill `chip k-w` ("Priya · 37 days old", warning icon; 12px 600, radius 99, padding 2 10); below it the slim bar (`ban b-w`): bold "Values may be outdated for Priya." then the neutral sentence "The last statement is up to 24 Oct 2026 (37 days), so the returns and the family total may be off." (the mockup says "Her last statement ... her returns"; Conflict 6), link "Update Priya's data".
- **States:** nobody outdated (row without pill, no bar); one outdated; two outdated; bar dismissed (pill stays: the pill is not dismissible, only the bar). **Gate and commands:** M3 against both PNGs; `wave-fe-check.sh ag-p1b-fr test components/freshness/FreshnessPill.test.tsx`.

## Task 17: Antigravity card, Family Members "Last statement" cell (04 6)

- **Header:** Antigravity; `ag-p1-b`; branch `ag/p1b-fr` (reuse). Wave 2, **after P1-a's Family Members redraw has merged** (Conflict 4).
- **Reference:** `04/06-profile-family.*` (the column "Last statement" replaces "Data"; the amber note and the Update button); route `/profile/family`.
- **Files:** `components/freshness/LastStatementCell.tsx`, the minimum edit in the member row component P1-a left (named by Claude in the packet), `freshness.module.css`. Forbidden: everything else in `profile-v2`.
- **Regions:** cell text 13px; date "24 Oct 2026" then `xs wrn b6` "· Due soon" or "· 57 days old" (amber `--wt`); action cell right-aligned: Update = `btn s` (primary green, 32px, radius 9) for due members, "Add statement" = `btn o s` for current members (both `data-clickable`). **Ids:** `mf-fr-last-statement-<memberId>`, `mf-fr-update-<memberId>`. **Gate:** M3 against `04/06-profile-family.png`; `wave-fe-check.sh ag-p1b-fr test components/freshness/LastStatementCell.test.tsx features/profile-v2/pages/FamilyPage.test.tsx`.

## Task 18: Antigravity card, change summary dialog (04 8)

- **Header:** Antigravity; `ag-p1-b`; branch `ag/p1b-fr` (reuse). Wave 2.
- **Reference:** `04/08-change-summary.*`; shown over `/portfolio/mutual-funds` after an import.
- **Files:** `components/mf/ChangeSummaryDialog.tsx`, `components/mf/changeSummary.module.css`; modify `components/mf/PostImportNotice.tsx` (open the dialog automatically when the notice carries summaries) and `features/import/importNotice.ts` and `types.ts` (Codex-RT in Task 14 adds the optional `changeSummaries` field and its test; the worker uses it). Forbidden: everything else.
- **Regions:** dialog `dlg`: `width:500px; padding:24px; border-radius:16px; box-shadow:0 24px 64px rgba(0,0,0,.28); gap:16px`, over a `rgba(17,17,17,.45)` overlay; icon tile 48 by 48, radius 14, `--posbg`/`--pos`; `h2` "Asha's statement is in" (18px 600); `sm bd` sub (12.5px); eyebrow "Since the last statement" (11.5px 600 uppercase .05em, `--tm`); `rw` rows (label left, value `b` right; "Value change" value `pos`); warning `ban b-w` with bold "Folio ••••4471 (Beacon Liquid) is missing", a link "Check folio health"; footer right-aligned `btn` "Done". **Ids:** `mf-fr-cs-dialog`, `mf-fr-cs-row-new-transactions`, `mf-fr-cs-row-new-fund`, `mf-fr-cs-row-value-change`, `mf-fr-cs-missing`, `mf-fr-cs-link`, `mf-fr-cs-done`.
- **States:** full (all rows and warning); no new fund; no value change; no missing folio; zero new transactions ("Nothing new: your data is up to date to 31 Oct 2026", new string, flagged); two people. **Accessibility:** `role="dialog"` with `aria-labelledby`, focus on the dialog, focus trap, Esc equals Done. **Gate and commands:** M3; `wave-fe-check.sh ag-p1b-fr test components/mf/ChangeSummaryDialog.test.tsx components/mf/PostImportNotice.test.tsx features/import/importNotice.test.ts`.

## Task 19: Claude wiring for freshness (Claude)

**Files:** Modify `frontend/src/features/home/sections/Greeting.tsx`, `frontend/src/features/home/HomePage.tsx` (pass rows), `frontend/src/shell/layout/FamilySelector.tsx`, `frontend/src/shell/layout/AppLayout.tsx`, `frontend/src/features/mutual-funds/frame/MutualFundsFrame.tsx`, the P1-a member rows, and the matching tests.

- [ ] **Step 1: failing tests:** `Greeting.test.tsx` as written in Task 14; `FamilySelector.test.tsx`: an outdated member shows `mf-fr-dot-<id>` and a "Due soon · up to 24 Oct" or "57 days old · up to 30 Sep" secondary line in its item, the trigger gets a dot when the selected scope contains an outdated member, nothing changes when all are current; `MutualFundsFrame.test.tsx`: the "Data as on" row appears on every tab with the pill and bar only when someone in the scope is outdated; `AppLayout.test.tsx`: the slim bar shows on Home above the greeting when someone is outdated and is gone after dismissal for the same user within a week; a test for the Update action: `onUpload(memberId)` calls the existing `openImport(memberId)`; `onFetch` is rendered only when `mfc_live`, and until the MF Central plan lands it opens the same Add data path with the MF Central choice hidden (no dead button: when no fetch handler is registered the button is not drawn).
- [ ] **Step 2:** `wave-fe-check.sh p1b test features/home/sections/Greeting.test.tsx shell/layout/FamilySelector.test.tsx shell/layout/AppLayout.test.tsx features/mutual-funds/frame/MutualFundsFrame.test.tsx`; expect FAIL.
- [ ] **Step 3:** implement the wiring; `features/mutual-funds/guards.test.ts` file count bumped by the new frame file only if a file is added in that folder (none is: the strip lives in `components/freshness`). **Step 4:** re-run, `types`, `lint`, `build`; expect PASS. **Step 5:** commit explicit paths.

---

## Task 20: RT-FH folio-health foundation and red tests (Codex-RT)

**Files:** Create `frontend/src/features/folio-health/{types.ts,api.ts,folioHealthCopy.ts,fixtures.ts,steps.ts}` and tests `api.test.ts`, `steps.test.ts`, `FolioHealthPage.test.tsx`, `HealthTable.test.tsx`, `CountsStrip.test.tsx`, `WhatWeCheckDialog.test.tsx`, `FixDrawer.test.tsx`, `guards.test.ts`. Branch `batch/p1-b-rt`.

**Interfaces:** mirrors Task 6's `FolioHealthOut` field for field (`types.ts`); `getFolioHealth(p: { memberId?: string; view?: "attention" | "all" })`, `markSubmitted(folioId: string, check: string): Promise<void>`, `dismissMissing(folioId: string): Promise<void>`; `fixSteps(check: string, ctx: { memberName: string; fundName: string; registrar: "CAMS" | "KFintech" | null; mfcLive: boolean }): { title: string; intro: string | null; steps: string[]; links: { label: string; kind: "registrar" | "mfcentral"; href: string | null }[] }`. The steps text per check is copy, written once in `steps.ts` from the mockups: **nominee** (FH 6): title "Add a nominee", intro "Found in Asha's detailed CAS to 31 Oct: the nominee lines for this folio are empty. A nominee lets the units pass to the right person without legal paperwork.", steps "Have Asha's PAN and her registered mobile ready (the OTP goes there)." (names: use "the member's PAN and registered mobile", Conflict 6), "Open KFintech's investor service (Crest MF's registrar) and choose Nomination.", "Add the nominee's name, relationship, date of birth and share, then e-sign.", "A confirmation email follows within 3 working days."; links "Open KFintech investor service" (registrar) and, only when `mfcLive`, "Do it on MF Central"; footer "We never submit anything for you. Your next CAS or MF Central fetch confirms the fix." and button "Mark request submitted". **KYC on hold** (FH 4 dialog): title "KYC on hold", two source cards ("From your CAS (31 Oct)" "KYC: OK" "A CAS shows only OK / NOT OK"; "From MF Central (28 Nov) · used" "On hold · address proof" "Newer and more detailed"), warning "While KYC is on hold, new purchases and SIP instalments in this folio may be rejected. Redemptions usually still work.", text "Update the address proof with any KRA (CVL, NDML, CAMS KRA, KFintech KRA) or at the fund house." with link "Steps", buttons "Close" and "Mark request submitted". **Missing folio** (FH 5): title "Folio missing from the latest statement", rows "Last seen" "CAS to 30 Sep 2026 · 1,204.551 units", "Not in" "CAS to 31 Oct 2026", "Most likely: this folio is registered with a different email or mobile, so it isn't in a CAS requested with p••••@gmail.com.", steps "Request a CAS with the other email Asha may use, or" / "Update this folio's email at Beacon MF's registrar (CAMS) so future statements include it, or" / "If it was fully redeemed, upload a statement that shows it.", buttons "It was sold" and "Mark request submitted". **Contact differs, email**: new strings, flagged ("Update the email at the registrar so it matches the rest, or leave it if it is on purpose."). Steps never say "we will fix" and never use "should" advice wording.

`folioHealthCopy.ts` (verbatim): `title "Folio health"`, `badge "New"`, `sub: (n) => \`Nominees, KYC, contact details and missing folios across ${n} folios. Each check shows where it came from: a CAS you uploaded or an MF Central fetch.\``, segments "Needs attention" and "All folios", button "What we check", tiles "Nominee missing", "KYC needs action", "Contact differs", "Missing from last statement", "All good"; table heads (attention) "Who", "Fund house · fund", "Folio", "Check", "Source", ""; (all folios) "Who", "Fund · folio", "Nominee", "Status", "KYC", "Source"; (contact view) "Email on the folio", "Mobile on the folio"; chips "No nominee", "Nominee set", "Nominee unknown", "Mobile unknown", "KYC on hold", "KYC not validated", "Email differs", "Missing from latest statement", "From 30 Sep" (`From ${date}`); buttons "How to fix", "Why?", "Got it"; the request chip `Request sent ${date}`; toast "Marked as submitted. We'll confirm when Asha's next statement arrives." (name filled in); all-good card "All 12 folios look fine" / "Every folio has a nominee and validated KYC, and none went missing since the last statement. We check again with each new statement."; nominee footer "Nominee names are personal data of other people: shown only here, masked in exports unless you choose otherwise, and deleted with the account."; banners "We can't check nominees for Priya's 3 folios." + "Her last upload was a summary CAS, which doesn't list nominees. Next time, request a detailed CAS." (neutral: "The last upload was a summary CAS...") + link "How to request one"; "Priya's contact details come from her CAS." + "The CAS was sent to p••••@gmail.com, and every folio in it is registered to that email. It doesn't print a mobile per folio, so per-folio mobile checks need MF Central."; "What we check, and from where" dialog with its table (rows Nominee yes / no, Nominee names and shares, KYC, Email per folio, Mobile per folio, Missing folio; columns Detailed CAS, Summary CAS, MF Central; cells exactly as FH 8: Yes/No, "OK / NOT OK", "Full status", "The request email, for all folios in it", "Same", "Yes (summary fetch)", "Yes") and its sub "Each check uses the newest source that can answer it."; source chips "CAS · detailed", "CAS · summary", "MF Central" with a line "in 30 Sep, not in 31 Oct" / "31 Oct 2026" / "28 Nov · yes/no only" / "30 Sep · missing since". Nominee cell: names with shares ("Rahul Sharma (50%), Arjun Sharma (50%)"), "None" muted; the same spec text "Yes · Priya Sharma (100%)" is the all-folios nominee string (**FH 2 prints only the names, not "Yes ·"; mockup wins, Conflict 12**). New strings flagged: "Units differ", the units sentence, "Why?" popover text (from `reason_sentence`), "Nothing is wrong with these folios" none, empty list "No folios yet. Add a statement to see folio health.", loading and error lines.

Fixtures: `fxNeedsAttention` (FH 1 rows: Asha Beacon Liquid missing, Asha Crest no nominee, Rahul Alpha no nominee MF Central, Rahul Evergreen KYC on hold, Rahul Delta email differs; counts 2, 1, 1, 1, 7), `fxAllFolios` (FH 2), `fxContacts` (FH 3), `fxKycCompare` (FH 4), `fxMissing` (FH 5), `fxUnknown` (FH 8: counts 2, 1, 1, 1, 4), `fxIssues06` (06 1: counts 3, 1, 1, 7, source column "Seen in"), `fxSubmitted` (06 3), `fxAllGood` (06 5: 12), `fxEmptyFamily`, `fxFlagOn`, `fxFlagOff`.

- [ ] **Step 1: failing tests (exact):**
  - `CountsStrip.test.tsx`: five `mf-fh-tile-*` with the labels and numbers of `fxNeedsAttention` (2, 1, 1, 1, 7); the first four icon tiles carry the tone hooks `data-tone="neg|warn|warn|warn"` and the last `pos`; the 06 variant with four tiles is **not** built (FH wins, Conflict 11).
  - `HealthTable.test.tsx`: attention view renders six column heads; five `mf-fh-row`s; chips and `mf-fh-source` text per row ("CAS · detailed" with "in 30 Sep, not in 31 Oct"; "MF Central" with "28 Nov 2026"); folio cells `••••4471` etc. in the mono style; the colour is on `mf-fh-chip` only (`tone` attribute) and nowhere else; a submitted row shows "Request sent 20 Nov" instead of "How to fix" (`fxSubmitted`); unknown rows show a quiet "Why?" button; all-folios view shows nominee names per row, "None" muted, "OK" in the KYC column, the footer note; no full folio number, email or mobile anywhere in the DOM text (regex over `document.body.textContent`: no `@` with more than one visible local character, no run of 6 digits).
  - `FolioHealthPage.test.tsx`: header strings; switching the segment calls the API with `view`; member scope follows `useScope()` (family or one member); the "Data as on" strip is present; the banner for `fxUnknown` and `fxContacts` (the banner link exists); `fxAllGood` shows `mf-fh-allgood` and no table; `fxEmptyFamily` and error states; MF Central flag off: no "MF Central" text in links and no `mf-fh-mfc-link`; flag on in the drawer: the link present; CAS-only, MF Central-only and mixed fixtures each render their own source chips; the standard line.
  - `WhatWeCheckDialog.test.tsx`: the table exactly as FH 8, "Got it" closes, Esc closes.
  - `FixDrawer.test.tsx`: for `nominee_missing` the title, the four steps in order (each `mf-fh-drawer-step`), the registrar link `mf-fh-registrar-link` with the registrar's name ("Open KFintech investor service" for KFintech, "Open CAMS investor service" for CAMS, new string), `mf-fh-mfc-link` only when `mfcLive`, footer text, "Mark request submitted" calls `markSubmitted(folioId, check)` and then shows the toast `mf-fh-toast`; for `missing_from_statement` the two rows, "It was sold" calls `dismissMissing(folioId)`; for `kyc_action` the two source cards and the warning; Esc and the X close.
  - `guards.test.ts`: button attributes, no banned calls, no hex colours, no other feature imported.
- [ ] **Step 2:** `wave-fe-check.sh p1b test features/folio-health`; expected FAIL `Cannot find module './FolioHealthPage'`.
- [ ] **Step 3:** implement `types.ts`, `api.ts`, `steps.ts`, copy, fixtures. **Step 4:** run `api.test.ts` and `steps.test.ts`: PASS; UI tests stay red. **Step 5:** commit explicit paths on `batch/p1-b-rt`.

## Task 21: Antigravity card, Folio health page (FH 1 to 5, 8; 06 1, 4, 5)

- **Header:** Antigravity; `C:\Users\Dell\ag-p1-b`; branch `ag/p1b-fh` (new); cut from `batch/p1-b-rt`. Wave 2.
- **Reference:** `FH/01-needs-attention-with-sources.*`, `02-all-folios-nominees-by-name.*`, `03-email-and-mobile-from-a-cas.*`, `04-kyc-cas-vs-mf-central.*`, `05-missing-folio.*`, `08-unknown-and-why.*`; `06/01-issues-found.*`, `06/04-summary-cas-unknown.*`, `06/05-all-good.*` (the older drawing, used only for the all-good card and the toast; FH wins elsewhere, Conflict 11). Route `/profile/folio-health` (inside `ProfileFrame`; nav item "Folio health" with the "New" pill, Task 23).
- **Files (allowed):** `features/folio-health/{FolioHealthPage,HealthTable,CountsStrip,WhatWeCheckDialog}.tsx`, `folioHealth.module.css`. Forbidden: `FixDrawer.tsx` (Task 22), `profile-v2/**`, everything else, all red tests.
- **Component tree:** `FolioHealthPage` (reads `useScope()`, `getFolioHealth`, holds the segment, the open drawer id) renders `CountsStrip`, an optional banner, `HealthTable` (props `rows`, `variant: "attention" | "all" | "contacts"`, `onFix(row)`, `onWhy(row)`) or the all-good card, `WhatWeCheckDialog`.
- **Test ids:** `mf-fh-page`, `mf-fh-seg-attention`, `mf-fh-seg-all`, `mf-fh-what-we-check`, `mf-fh-tile-nominee`, `-kyc`, `-contact`, `-missing`, `-good`, `mf-fh-banner`, `mf-fh-table`, `mf-fh-row`, `mf-fh-chip`, `mf-fh-source`, `mf-fh-fix-<rowId>`, `mf-fh-why`, `mf-fh-allgood`, `mf-fh-check-dialog`, `mf-fh-check-got-it`.
- **States table:**

| State | Trigger | Strings that show | Reference |
|---|---|---|---|
| Needs attention | `fxNeedsAttention`, segment 1 | five tiles, five rows, Source column | `FH/01` |
| All folios | segment 2 | nominee names, KYC, footer note | `FH/02` |
| Contacts from a CAS | `fxContacts` | blue banner, email and mobile columns | `FH/03` |
| KYC compare | `fxKycCompare`, Fix on the KYC row | the KYC dialog (rendered by Task 22's drawer host) | `FH/04` |
| Missing folio | `fxMissing`, Fix on the missing row | the missing-folio dialog (Task 22) | `FH/05` |
| Unknown and why | `fxUnknown`; "What we check" | grey chips, "Why?", the table dialog | `FH/08` |
| All good | `fxAllGood` | "All 12 folios look fine" card | `06/05` |
| Empty, loading, error | fixtures | new strings (flagged) | none |

- **Regions, top to bottom:** header card `cd` (padding 20): `fb` row with `h2` "Folio health" (18px 600) plus the `new` pill (accent background, white 10px 700 uppercase, padding 1 7), `sm bd` sub (12.5px `--tb`), at the right a `seg` ("Needs attention", "All folios") and `btn o s` "What we check" with an icon; counts strip `g` (5 columns, gap 16): five `cd` tiles (`padding:14px`), each `f` with a `tile-ic` (tones `k-n`, `k-w`, `k-w`, `k-w`, `k-pos`) and `mid` number (DM Sans 20px 700) over an `xs bd` label; optional `ban b-i` banner (indigo `--ibg`, `--ibd`); table card `cd` with `padding:8px 20px`: `table` 13px, `th` 11px uppercase 600 `--tm` with the first column `width:52px`, cells `padding:11px 10px`, folio cell class `mono` (12px JetBrains Mono), `chip` per check (`k-n`, `k-w`, `k-m`, `k-pos`), source cell = chip `k-m` or `k-i` (`font-weight:500`, icon) over an `xs mu` line (3px above), action cell `r` with `btn o s` "How to fix" or `btn q s` "Why?". Nominee cell: names `sm`, "None" `mu sm`. Dialog `WhatWeCheckDialog`: `dlg` (500px, padding 24, radius 16): title `h2`, sub `sm mu`, close X, the table, footer `btn` "Got it".
- **Accessibility:** the table is a real `table` with `th scope`; chips carry text, not colour alone; "How to fix" buttons have `aria-label` "How to fix: <check> for <fund>, folio ending <last four>"; dialog traps focus, Esc closes.
- **Gate and commands:** M3 at the three sizes for each state above in light and dark; `wave-fe-check.sh ag-p1b-fh test features/folio-health/FolioHealthPage.test.tsx features/folio-health/HealthTable.test.tsx features/folio-health/CountsStrip.test.tsx features/folio-health/WhatWeCheckDialog.test.tsx`.

## Task 22: Antigravity card, fix drawer and toast (FH 6, 7; 06 2, 3)

- **Header:** Antigravity; `ag-p1-b`; branch `ag/p1b-fh` (reuse). Wave 2, after Task 21's table exists.
- **Reference:** `FH/06-fix-drawer-flag-off.*`, `FH/07-fix-drawer-flag-on.*`, `FH/04` (KYC dialog) and `FH/05` (missing-folio dialog), `06/02-how-to-fix.*`, `06/03-request-submitted.*`. Route unchanged.
- **Files (allowed):** `features/folio-health/FixDrawer.tsx`, `folioHealth.module.css`. Forbidden: the page and table (Task 21), red tests.
- **Test ids:** `mf-fh-drawer`, `mf-fh-drawer-step`, `mf-fh-registrar-link`, `mf-fh-mfc-link`, `mf-fh-submit`, `mf-fh-sold`, `mf-fh-toast`, `mf-fh-drawer-close`.
- **Regions:** overlay `rgba(17,17,17,.45)`; right drawer `drw`: `width:480px; padding:24px; gap:16px; border-left:1px solid --dv; box-shadow:-16px 0 48px rgba(0,0,0,.2)`; header `fb` with `h2` (18px 600), `sm mu` "Crest Mid Cap · folio ••••8820 · Asha Sharma", close X (32 by 32); `ban b-i` intro; steps: `f` rows (`align-items:flex-start; gap:12px`) with a numbered circle `step on` and `sm` text (`padding-top:2px`); links row (`btn o`, 40px, icon) with the registrar link and, only with the flag on, "Do it on MF Central"; footer pinned with `margin-top:auto; padding-top:14px; border-top:1px solid --dv`, `xs mu` note left and `btn` "Mark request submitted" right. KYC and missing-folio variants are centred `dlg` dialogs (500px) per `FH/04` and `FH/05`. Toast: bottom-centre pill from `06/03` (check icon, the toast string), 4 seconds, `role="status"`.
- **States:** nominee drawer flag off (`FH/06`); flag on (`FH/07`); KYC dialog; missing-folio dialog (with "It was sold"); submitted toast; saving (button disabled); error ("Could not save. Try again.", new). The dashed chips "Shown only when MF Central is live" in the mockups are annotations, never built.
- **Gate and commands:** M3 against the six PNGs; `wave-fe-check.sh ag-p1b-fh test features/folio-health/FixDrawer.test.tsx`.

## Task 23: Claude, folio-health route, nav item, flag wiring and the look gate

**Files:** Create `frontend/src/shell/routes/profile-folio-health.route.tsx`, `frontend/src/shell/wrappers/FolioHealthWrapper.tsx` (+test). Modify `frontend/src/features/profile-v2/lib/profileNav.ts`, `ProfileNav.tsx` (+tests), `frontend/src/shell/nav/paths.ts` (`profileFolioHealth: () => "/profile/folio-health"`).

- [ ] **Step 1: failing tests:** `profileNav.test.ts`: "Folio health" sits after "Connected Accounts" and before "Settings" with a `badge: "New"`; `ProfileNav.test.tsx` renders the pill; `wrappers.test.tsx`: the route resolves with `scope: "family-or-member"` (so the selector shows) and renders `FolioHealthPage` inside `ProfileFrame`; flag wiring test: `mfcLive` comes from `GET /freshness` (`mfc_live`), so Folio health and the popover agree.
- [ ] **Step 2:** `wave-fe-check.sh p1b test features/profile-v2/lib/profileNav.test.ts features/profile-v2/ProfileNav.test.tsx shell/routes/wrappers.test.tsx`; expect FAIL. **Step 3:** implement. **Step 4:** PASS, then `types`, `lint`, `build`. **Step 5:** commit.
- [ ] **Step 6 (look gate):** run master M3 for every Antigravity task above; the nine states of Task 21 and Task 22, the three NT states, and every FR and 04 state listed; send each difference back as selector, expected, found.

## Task 24: Cron, registry, routers, numbering and merge (Claude)

- [ ] **Step 1:** add three lines to `backend/app/main.py`: `include_router` for `freshness`, `folio_health`, `reminders` (no plan edits these).
- [ ] **Step 2:** add to `deploy/leapswitch/crontab.leapswitch`: `0  10 *  *  *              $RUN monthly-reminders             scripts/jobs/send_monthly_reminders.py` (daily at 10:00 IST; the job exits at once unless today is `reminders.day_of_month`, Conflict 10) and its `job_registry` row (`name monthly-reminders`, `schedule` "0 10 * * *", owner, `expected_minutes` 2, `late_after` 3 hours) through P1-ad-1's registry seeding. The existing 06:00 `fund-managers-monthly` line on the 10th does not collide.
- [ ] **Step 3:** number the migration (`Docs/orchestration/mf-migration-ledger.md`: `P1-b, p1b_folio_health_and_reminder_columns, <number>, folios.fix_marked_at, folios.last_seen_import_id, folios.missing_dismissed_at, household_members.reminders_off_at`); confirm each column is nullable and additive; run the old-link check (an old-shape insert).
- [ ] **Step 4:** full affected sets (back end: `tests/services/import_`, `tests/services/folio_health`, `tests/services/test_freshness_family.py`, `tests/services/test_freshness_reminders.py`, `tests/api/test_freshness_route.py`, `test_folio_health_routes.py`, `test_reminder_routes.py`, `test_imports_*`; front end: `features/notifications`, `lib/freshness`, `components/freshness`, `components/mf`, `features/folio-health`, `features/home`, `shell`, `features/profile-v2`, `features/mutual-funds`), `npx tsc -b`, `npx oxlint`, `npm run build`, guards green; whole-branch Sonnet review (G3).
- [ ] **Step 5:** merge `batch/p1-b` into `mf-candidate` `--no-ff`; record the delegation-log lines and the decisions-register entries for Conflicts 1 to 14 once the owner answers.

---

## QA rows (for the one QA round)

1. Sign in as a family with Rahul (MF Central), Priya (CAS to 24 Oct) and Asha (CAS to 31 Oct), the date 30 Nov: Home chip reads "Priya's data is 37 days old" in amber, a slim bar sits above the greeting, and the popover shows each source, date and age with Update only on Priya and Asha.
2. Dismiss the bar: it stays away for a week and the chip stays amber. Upload a newer CAS for Priya with no new transactions: the dialog says it is in, the chip returns to normal and the bar is gone (T10).
3. Click Update on Priya: the CAS choice comes first; with the MF Central flag off the menu is skipped and Add data opens directly. With the flag on and a quota wait, the row says when the next fetch is; with the budget spent, only Upload CAS and "MF Central fetches are paused for now."; with MF Central failing, "MF Central isn't responding right now."
4. Every Mutual Funds tab shows "Data as on" with an amber pill for Priya and the bar; numbers are all still visible.
5. The top-bar selector shows an amber dot beside the member who is due, with the date; nothing changes when all are current.
6. Profile › Family Members: "Last statement" column with "· Due soon" or the age, an Update button for due members.
7. After an import, the "statement is in" dialog lists new transactions, a new fund and the value change, and warns about a folio missing from this statement with a link to Folio health; a re-upload of the same file says "already imported" as today.
8. Folio health: counts strip, rows with a Source column, masked folio numbers, nominees by name (names from a CAS kept after an MF Central yes/no), "Unknown" with a reason for a summary file; colour only on chips. "Mark request submitted" shows "Request sent" and the row stays until the next statement; the next statement either clears it or brings "How to fix" back.
9. A CAS by email then an MF Central pull by mobile with a different folio list raises no "missing from last statement"; the same-source gap does. A fully redeemed folio never appears as missing.
10. Bell: the count is right, the popover lists the newest items, "Mark all as read" clears the dots and the count, an item opens its link; the page lists 90 days and filters unread; Settings shows the table and the member chips; turning a switch off stops that notification; the required row is locked.
11. Monthly reminder, run the job with `--force` on staging: one email to the Head of Family only, names and dates, no amounts, no fund names, the MF Central line only with the flag on; run again: no second email; snooze the account and run: none; with a member's reminder switched off that member is absent.
12. Phone UI is untouched; no emoji; the standard line is on the two new pages.

## Conflicts to resolve with the owner (STOP; nothing is silently resolved)

1. **Ids.** The contracts file types `account_id`, `member_id` and `folio_id` as `int`; the live code uses UUIDs everywhere (`users.id`, `household_members.id`, `folios.id`). This plan uses `uuid.UUID` and the string form in JSON. The contracts file should be corrected before P1-0a and P1-0b are written to `int`.
2. **"Freshness on the scope envelope" (spec 04 Backend).** The live scope envelope is built per page (Home, portfolio, insights). To avoid six copies, this plan serves one `GET /freshness` for the whole family (the front end filters to the scope) and also adds a `freshness` field to the insights envelope (ownership map). Say if the owner wants it on every envelope.
3. **The Notifications settings page is drawn three times** (`NT 3`, `FR 10`, `04 7`) with different rows and controls, and its rows do not match the contract's kinds: "Members with no statement yet" has no kind (this plan asks P1-0a for `no_statement_member`), `GET /notifications/preferences` has no fixed shape (assumed in Task 9), "Change summary after each import" and "Journal prompts" appear only in `FR 10` and `04 7`, and "Send reminders to / Change" and "Snooze…" only in `FR 10`. Default: build `NT 3` only; owner to say whether the rest is wanted.
4. **Family Members.** `04 6` draws a table with a "Last statement" column; the live page uses member cards and P1-a redraws it. Task 17 waits for P1-a and adds only the cell. Owner to confirm the table is P1-a's design.
5. **"Data as on" strip.** The live strip shows only on Allocation and Other Analytics; `FR 5` and `04 5` draw it on every tab. Task 19 adds a row on every tab (NAV date, statements up to, pill, bar). Owner to confirm the row on Overview, Performance, Holdings, Transactions and Overlap.
6. **Gendered words.** Mockups write "Her last statement", "her returns", "Asha's PAN and her registered mobile", "since you added her". Members have no gender field; this plan uses neutral wording (marked new). Owner to approve or choose another way.
7. **The bell is not drawn.** `NT 1` shows no bell in the top bar and a popover at a fixed offset. Proposed: a 40 px icon button right of "+ Add data", count badge capped at "9+", popover anchored to the bell; the kind filter named in the spec ("filter by unread or by kind") is not drawn and is not built.
8. **"Value change" in the change summary** (`04 8`) is undefined in the spec and costs two valuations per confirm; the spec's own example ("3 SIP instalments, 1 redemption, 1 new folio") differs from the drawn rows. Default: build the drawn rows, return the breakdown in the API unused, compute the value change behind one function, drop the row on the owner's word.
9. **Where "Asha has no statement yet" comes from** (`NT 1`, shown "2 h ago"): the monthly job, or the moment a member is added (P1-a)? `notify_no_statement` exists for P1-a to call; Claude to tell P1-a or leave it monthly.
10. **Reminder day.** The spec says "monthly cron on the 10th" and "reminders.day_of_month is a setting in Admin". A fixed cron date cannot follow the setting; the job runs daily at 10:00 and acts only on the configured day (and with `--force` for "run now").
11. **`06` against `FH`.** `06` draws four tiles and a "Seen in" column; `FH` draws five tiles (adds "Contact differs") and a "Source" column. `FH` wins everywhere; `06` is used for the all-good card and the toast. A units mismatch (T9, S14) has no tile in either: it appears as a row ("Units differ", new string) and counts only toward "All good" being false.
12. **Nominee display.** The spec says "Yes · Priya Sharma (100%)" or "No nominee"; `FH 2` shows the names and a separate "Nominee set" chip with no "Yes ·". Mockup wins.
13. **Source strings and last-seen values** are assumed (Interfaces, Consumes): the strings in `member_coverage.source` and `folio_facts.source`, and that `folios.last_seen_source` holds the import's source value. P1-0b must confirm at Task 0.
14. **Policy text in a mockup.** `FR 4` says "One OTP, no PDF · once a day": "once a day" is the placeholder quota, which the spec says lives in settings. Default: drop "once a day"; owner to say if the policy value should be shown.
15. **Spec table versus the contract for `off`.** The spec's quota table says `budget_spent or off` shows "MF Central fetches are paused for now."; the contract makes `off` mean the flag is off, where no MF Central word may appear at all. Default: `off` shows nothing, `budget_spent` shows the paused line.
16. **A mockup that breaks the band.** `FR 7` calls Rahul at 34 days "Outdated", but the band is over 35 days (the same page calls 33 days "Due soon" in `04`). Tests use the band; owner to confirm the mockup is only an illustration.
17. **New storage:** `household_members.reminders_off_at` (the spec says "no separate reminder columns", but `notification_preferences` has no member dimension) and `folios.missing_dismissed_at` ("It was sold" has no behaviour in the spec). Both nullable and additive; ledger lines added.
18. **Summary CAS.** Today's parser refuses a summary CAS (`summary_cas` error), yet `FH 8` and `06 4` show a member whose last upload was a summary. Until the owner decides to accept summary files, "unknown because of a summary statement" can only come from MF Central summary pulls and from fixtures; the plan handles the facts either way.
19. **Requests to other plans:** P1-0a to call `still_due` before sending a monthly reminder, to seed `no_statement_member`, to fix the preferences response, and to use the FR 9 text as the reminder template; the MF Central plan to replace `mfc_is_responding` and to call `record_observations`.
20. **Nominee layout.** The exact nominee lines of a real CAS are unknown to this plan; Task 3 Step 0 pins them from the synthetic PDFs before any code is written.

## Self-review

- **Spec coverage:** 04 chip, popover, slim bar, route-aware Update with every quota answer (Tasks 2, 14, 15, 19), per-member freshness and T10 (Tasks 2, 4), monthly job on `notify` (8), import change summary (7, 18), missing-folio check (5), selector dot and Family column (19, 17); 06 facts, checks, health route, page, drawers, masking, fix confirmation (3, 4, 6, 20 to 22); NT bell, page, settings (9 to 13). Not here by design: the notification service, templates and outbox (P1-0a), MF Central fetching (its own plan), the Overview synopsis (P1-a).
- **Both ways in:** Tasks 2, 4, 5, 6, 8 each carry CAS-only, MF Central-only and mixed tests; Tasks 14, 20 and the QA rows repeat it for screens.
- **Every type used** is defined in a task or in the contracts file; no "TBD"; the unknowns are in the Conflicts list with a default.
- **Debt plan:** nothing here picks a debt answer.
- **Risks left:** the real nominee layout (Conflict 20), the source-string assumption (13), and the cost of the value-change row (8).
