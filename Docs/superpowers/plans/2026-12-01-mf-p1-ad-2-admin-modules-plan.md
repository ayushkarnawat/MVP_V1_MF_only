# P1-ad-2: Admin Panel, Part 2 (modules 3 to 15) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. This program runs the **orchestrator and workers** strategy of M1 to M4: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.** Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** Admin modules 3 to 15 on P1-ad-1's core (modules 1, 2, 16, audit log).

**Architecture:** One router per module in `api/admin/` behind `require_admin(permission)`, writes through `audit()`, logic only in the owning service; a later owner (P2-a) plugs in by a registered adapter (404 `not_available` until then). Five new tables. Screens in `frontend/src/admin/features/<module>/` plus a kit `src/admin/ui/`.

**Tech Stack:** as P1-ad-1; no new library.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (`cbcf5189`): AD, NT (banner, templates, SES), T4, T5, T9, T11, Q14, Q16, Q50, Q65; AMC plan `2026-11-27-amc-data-pipelines-plan.html` sections 8-10. Mockups `AD` states 4-13, 15-18.

## Global Constraints

Inherits the master plan's and P1-ad-1's (its matrix is the spec's roles table). Spec values: "PAN is never searchable." Break-glass "lasts 30 minutes, is read-only, emails the Owners and logs every page opened. Statements and the vault stay closed even then." "A Support role can't extend it." Secrets: only "set" or "missing". Backup "alert past 26 hours"; disk "alert at 80%"; undo "for 30 days"; "CSV export on every list."

## Review Focus

1. **Break-glass outliving 30 minutes or unlogged.** [AD2-7: `test_grant_expires_at_30_minutes`, `test_support_needs_owner_ok`, `test_every_breakglass_read_is_audited`]
2. **A held folio resolved twice or shown differently per route mix.** [AD2-3: `test_resolve_is_single_shot`, `test_queue_shows_both_sides_for_every_route_mix`]
3. **A secret, PAN or address shown.** [AD2-2 `test_secrets_report_set_or_missing_only`; AD2-7 `test_search_never_matches_pan`; AD2-9 `test_email_log_masks_recipient`]
4. **Export or erasure missing a table or closing early.** [AD2-8: `test_export_registry_covers_every_user_table`, `test_erasure_closes_only_after_cascade`]
5. **Numbers changed unreviewed.** [AD2-5 `test_drafter_cannot_approve_own_tax_draft`, `test_family_key_validated`]

## Waits for

P1-ad-1, P1-0a, P1-0b merged; P1-c3 for AD2-6 (C3); the AMC intake for AD2-4 only (C1); master M0. Merges after P1-c2, before P2-a.

## Branches and folders

`batch/p1-ad-2` from `mf-candidate`; `-be` (Codex-4), `-rt` (Codex-RT); clone `ag/ad-modules` at `C:\Users\Dell\ag-p1-ad-2` (AG-3); worktrees `C:\Users\Dell\lanes\unifolio-p1-ad-2[-be|-rt]`; `wave-fe-check.sh` lanes `ad2`, `ag-ad-modules`.

## File Structure (under `backend/app/` or `frontend/src/`)

| File | C/M | Responsibility |
|---|---|---|
| `models/admin_modules.py`, `alembic/versions/p1ad2_admin_modules.py`; `models/__init__.py` (M) | C | five tables |
| `services/admin/<area>.py`, `api/admin/<area>.py` (names per task), `api/site_banner.py` | C | services and routes |
| `services/admin/{settings_admin,job_catalog,job_recording}.py`, `worker_server.py`, `scripts/run_analytics_recompute.py` | M | family keys, `@manual` jobs, progress |
| `services/auth/{request_guard,head_change}.py`, `services/legal/consent.py`, `scripts/consent_trail.py`, `scripts/jobs/delete_expired_accounts_daily.py` | M | support hooks, consent trail, erasure close |
| `services/notifications/templates.py`, `api/notifications.py` (P1-0a); `deploy/leapswitch/scripts/host-stats.sh` (C) | M | templates, events (C8); disk |
| `admin/{lib,ui,features/<module>}/*`, `features/site-banner/*` | C | screens |

## Task list

| Id | What | Builder | Days | Gate |
|---|---|---|---|---|
| AD2-0 | Lane setup | Claude | 0.25 | |
| AD2-1 | Tables, CSV | BE | 1 | G1 |
| AD2-2 | Stored results, System | BE | 1.5 | G1 |
| AD2-3 | Data quality, Source checks | BE | 2.5 | G1 |
| AD2-4 | Pipelines gateway | BE | 2 | G1 |
| AD2-5 | Settings, tax adapter, flags, MF Central | BE | 2.5 | G1 |
| AD2-6 | Reference data | BE | 1 | G1 |
| AD2-7 | Users, break-glass, search | BE | 3 | G1, Opus |
| AD2-8 | Privacy, export, erasure | BE | 2.5 | G1, Opus |
| AD2-9 | Email, Content, banner | BE | 2.5 | G1 |
| AD2-10 | Blocked tests, Today, shell lines | Claude | 1.5 | M4 |
| AD2-11 | Foundation, kit | Codex-RT | 1 | |
| AD2-12/13 | Ops (states 4-7) | RT / AG | 1 / 3 | M3 |
| AD2-14/15 | Rules, reference, flags (8-11) | RT / AG | 1 / 3 | M3 |
| AD2-16/17 | Users, privacy (12, 13, 16) | RT / AG | 0.75 / 2 | M3 |
| AD2-18/19 | Email, content, system (15, 17, 18) | RT / AG | 0.75 / 2 | M3 |
| AD2-20 | Routes, merges, M3 | Claude | 1 | M3 |

Spec sizes sum to 27-32 d. **Each Codex-BE task:** write the listed tests (in `backend/tests/services/admin/` unless a path is given); `cd backend && python -m pytest <its tests> -q`, FAIL `ModuleNotFoundError` (TestClient, Postgres: BLOCKED, Claude runs them in AD2-10); implement; PASS; Claude commits by path. Role fixtures and `admin_client(role)` are P1-ad-1's; AD2-1 adds `family_sharma` (Rahul MF Central-only, Asha CAS-only, Priya both) and `NOW` (30 Nov 2026 09:12 IST).

---

## Task AD2-0: Lane setup
- [ ] Branches, worktrees, `wave-fe-check.sh` cases, `ad2 types` once, baseline in the log.

## Task AD2-1: Tables, CSV
**Files:** C `models/admin_modules.py`, the migration, `api/admin/csv.py`; M `models/__init__.py`, `tests/test_migrations.py`, `tests/api/admin/conftest.py`. Test `backend/tests/models/test_admin_modules.py`.
**Produces (ids `uuid.UUID`):** `AdminNote(account_id, note str(2000), by_admin_id, at)`; `ContentVersion(kind consent|tutorial|email_template|registrar_steps, key, version, body JSON, status draft|approved|published|retired, needs_legal_ok, effective_from, created_by, approved_by, published_at)` unique `(kind, key, version)`; `PrivacyRequest(account_id no FK, account_label, kind access|correction|erasure|consent_withdrawal|grievance, detail, received_at, due_at, status open|export_ready|in_grace|done|rejected, closed_at, record JSON)`; `EmailEvent(provider_id, delivery_id, kind delivered|bounce|complaint, permanent, at)` unique `(provider_id, kind, at)`; `SiteBanner(text str(300), tone info|warn, starts_at, ends_at, created_by, ended_at)`; `csv_response(rows, columns: Sequence[tuple[str, str]], filename) -> Response` (BOM; `= + - @` cells get `'`).
```python
def test_five_tables_exist_after_upgrade(alembic_upgrade_head): assert {"admin_notes", "content_versions", "privacy_requests", "email_events", "site_banners"} <= set(inspect(engine).get_table_names())
def test_csv_escapes_formula_cells(): assert b"'=SUM(A1)" in csv_response([{"a": "=SUM(A1)"}], [("a", "A")], "x.csv").body
```

## Task AD2-2: Stored results (3), System (14)
**Files:** C `services/admin/{results,system}.py`, `api/admin/{results,system}.py`, `host-stats.sh`; M `job_recording.py`, `job_catalog.py`, `worker_server.py`, `run_analytics_recompute.py`. Test `test_results_system.py`.
**Produces:** `job_recording.set_progress(db, execution_id: int, **counts: int) -> None` (worker env `JOB_EXECUTION_ID`; `--all` reports every 25 households, ends `JOB_SUMMARY {"done","failed","skipped"}`). `results.rebuild(db, actor, *, scope: Literal["all","family"], account_id: uuid.UUID | None, reason: str) -> RebuildStarted(execution_id, dispatched)` (family: `try_claim_recompute` + `_build_dispatcher().dispatch`); `stuck_claims(db, now, *, older_than_minutes=30)`; `release(db, actor, account_id, *, reason)`. `system.REQUIRED_SECRETS: tuple[str, ...]` (incl. `auth_guard_secret`, the `admin_*` four); `system.snapshot(db, now) -> SystemSnapshot` (backup, disk, memory, version, `secrets{set_count, total, missing}`, cron) from the newest `backup`, `host-stats` runs. Routes `/admin/api/results[/rebuild|/stuck/{id}/release]` (`results.rebuild`), `/admin/api/system` (`system.view`). Catalogue: `close-stuck-cams-requests` `@manual`; `host-stats` every 15 min via `record-wrap.sh`.
```python
def test_rebuild_family_refused_while_claimed(ops, db_session, family_sharma):  # try_claim_recompute(SHARMA) first -> RebuildRefused
def test_secrets_report_set_or_missing_only(db_session, monkeypatch):  # auth_guard_secret "" -> missing == ["AUTH_GUARD_SECRET"]; no set value in the JSON
def test_backup_alert_after_26_hours(db_session, backup_ok_26h_1m_ago): assert snapshot(db_session, NOW).backup.alert is True
```

## Task AD2-3: Imports & data quality (5), Source checks (6)
**Files:** C `services/admin/{quality,sources_admin}.py`, `api/admin/{quality,sources}.py`, `tests/services/admin/conftest.py`. Test `test_quality_sources.py`.
**Produces:** `quality.tiles(db, now) -> QualityTiles`; `quality.queue(db, *, kind, cursor) -> list[QueueRow(id, kind, account_label, folio_label, what, side_a: SideText, side_b: SideText, action)]`, side labels from each row's import (`"CAS says"`, `"MF Central says"`, dated `"CAS of 31 Oct says"` when both share a route; units: closing vs `"Our total"`); `quality.resolve(db, actor, difference_id, *, action: Literal["add","link","discard","seen"], link_to: uuid.UUID | None, reason: str)` over `resolve_difference` (`seen` only for `near_link`; `link_to` same folio). `sources_admin.rows(db, *, view)`, `acknowledge(db, actor, name, *, reason)` ("Mark as known"). Routes `/admin/api/quality[/queue|/{id}/resolve]`, `/admin/api/sources[/{name}/acknowledge]`; "Check now" queues `check-sources-daily`. Fixtures `held_cas_vs_mfc` (Alpha ••••8841: CAS purchase 12 Nov vs MF Central SIP twice 13 Nov), `held_cas_vs_cas` (Asha), `held_mfc_vs_mfc` (Rahul).
```python
def test_queue_shows_both_sides_for_every_route_mix(db_session, held_cas_vs_mfc, held_cas_vs_cas, held_mfc_vs_mfc):
    assert {(r.side_a.label, r.side_b.label) for r in queue(db_session, kind=None, cursor=None)} == {("CAS says", "MF Central says"), ("CAS of 31 Oct says", "CAS of 30 Nov says"), ("MF Central of 28 Oct says", "MF Central of 28 Nov says")}
def test_resolve_is_single_shot(ops, db_session, held_cas_vs_mfc):  # second resolve -> AlreadyResolved; link_to a Crest row -> ValueError
```

## Task AD2-4: Data pipelines (4), waits for the AMC intake
**Files:** C `services/admin/pipelines_gateway.py`, `api/admin/pipelines.py`. Test `test_pipelines_gateway.py`.
**Produces:** `IntakeGateway` Protocol over the AMC `services/intake/*` (one method per AMC `/ops/*` route), `register_intake_gateway(impl)`. `/admin/api/pipelines/*` mirrors the AMC `/ops/*` list (`pipelines.run`); xls, xlsx, zip, pdf, 25 MB; undo after 30 days `409 undo_window_closed`. Today: "Factsheets, Nov" tile, "By hand" lines.
```python
def test_routes_404_until_registered(admin_client): assert admin_client("ops").get("/admin/api/pipelines/due?period=2026-11-30").status_code == 404
def test_undo_after_30_days_refused(admin_client, fake_gateway_committed_31_days_ago):  # 409 {"detail": "undo_window_closed"}
```

## Task AD2-5: Rules & settings (7), tax adapter, flags (9), MF Central (13)
**Files:** C `services/admin/{settings_catalog,tax_admin,mfc_admin}.py`, `api/admin/{settings_view,tax_rules,flags_view,mf_central}.py`; M `settings_admin.py`. Test `test_rules_flags_mfc.py`.
**Produces:** `register_setting_family(prefix: str, spec: SettingSpec) -> None`; family `exit_load.` (`{"pct": "0".."5", "days": 1..1095}` or `{"none": true}`, P3's shape); specs for the seven `mfc.quota.*` keys, `xray.exposure_pct`, `xray.corporate_actions`, `admin.session_*`, `privacy.due_days` 1..90. `settings_catalog.rows(db, today)`, `history(db, key) -> list[HistoryRow(value, from_, by, reason, state: "now"|"scheduled"|"past"|"seed")]`. `TaxRulesAdmin` Protocol (`versions`, `diff`, `case_suite`, `draft`, `approve`, `send_back`, `activate`, `drafted_by`), `register_tax_rules_admin(impl)` (C2); `/admin/api/tax-rules*` (approve 403 `own_draft` when `drafted_by == actor.id`; 404 until registered). `/admin/api/settings[/{key}/history]`; `/admin/api/flags` rows `{key, label, note, cells{local, staging, production}: {on, editable}, last_change}` (C5). `mfc_admin.page(db, now) -> MfcPage(used, limit, pct, by_day, by_member, policy)`; `/admin/api/mf-central` 404 while the `mfcentral` flag is off.
```python
def test_family_key_validated(owner, db_session, alpha):  # {"pct": "7", "days": 365} -> ValueError; {"pct": "1", "days": 365} accepted
def test_drafter_cannot_approve_own_tax_draft(admin_client, fake_tax_admin_drafted_by_reviewer):  # 403 {"detail": "own_draft"}
def test_mf_central_hidden_while_flag_off(admin_client): assert admin_client("owner").get("/admin/api/mf-central").status_code == 404
```

## Task AD2-6: Reference data (8)
**Files:** C `services/admin/reference.py`, `api/admin/reference.py`. Test `test_reference.py`.
**Consumes (P1-c3 names, reconciled 1 Dec, C3):** `list_queue(db, *, status=None)`, `verify_entry(db, entry_id, *, actor, now)`, `fix_entry(...)`, `add_manual_entry(...)` (exact signatures in the P1-c3 plan); "keep old value" has no P1-c3 function yet (C3). **Produces:** `GET /admin/api/reference/{tab}` for `escalation | exit_loads | tax_class_overrides | sebi_registers | arn_cache` (Reviewer only tax classes); `POST /escalation/{id}/verify|keep-old`; `PUT /exit-loads/{scheme_id}` (`propose_setting`, key `exit_load.<scheme_id>`); `PUT /tax-class/{scheme_id}` via `register_tax_class_admin` (P2-a; 404 until then; no debt answer).
```python
def test_reviewer_sees_only_tax_class_tab(admin_client): assert admin_client("reviewer").get("/admin/api/reference/escalation").status_code == 403
def test_exit_load_is_a_dated_setting(owner, db_session, alpha):  # get_setting(db, f"exit_load.{alpha}", None) == {"pct": "1", "days": 365}
```

## Task AD2-7: Users & support (10), break-glass, search
**Files:** C `services/admin/{users_admin,breakglass}.py`, `api/admin/{users,search}.py`; M `request_guard.py`, `head_change.py`. Test `test_users_breakglass.py`.
**Produces:** `request_guard.unlock_identifier(db, identifier: str, channel: Channel) -> int`; `head_change.reissue_undo_link(db, user, *, now) -> bool`. `users_admin.search(db, q) -> list[UserHit(account_id, email_masked, phone_last4, id_short)]` (PAN-shaped `q` gives `[]`); `account(db, account_id) -> AccountView` (masked; member routes "CAS" | "MF Central" | "CAS and MF Central" | "None yet"; no money field); audited actions `resend_code`, `unlock`, `request_deletion`, `restore_in_grace`, `reissue_undo_link`, `add_note`. `breakglass.request(db, actor, account_id, *, ticket, reason, minutes: Literal[30, 120]) -> uuid.UUID`, `approve(db, owner, request_id, *, reason)`, `open(db, actor, account_id) -> Grant(expires_at)` (others need an Owner's approval; 120 Owner only; C4), `active_grant(db, actor, account_id, now)`; Owners emailed on open. `GET /admin/api/users/{id}/breakglass/portfolio` (each call audited); `GET /admin/api/search?q=`.
```python
def test_search_never_matches_pan(admin_client, family_sharma):  # "ABCDE1234F" -> []; "rahul.s" -> "r••••.s•••••@example.test"; account routes Rahul "MF Central", Asha "CAS", Priya "CAS and MF Central"
def test_grant_expires_at_30_minutes(owner, db_session, family_sharma):  # active at +29m, None at +31m
def test_support_needs_owner_ok(support, owner, db_session, family_sharma):  # open before approve -> PermissionError; minutes=120 -> PermissionError
def test_every_breakglass_read_is_audited(admin_client, owner_grant, fake_email):  # two GETs -> two lines; both Owners emailed
```

## Task AD2-8: Privacy requests (11)
**Files:** C `services/admin/{privacy,user_data}.py`, `api/admin/privacy.py`; M `services/legal/consent.py` (`consent_trail(db, user_id)`), `scripts/consent_trail.py`, `delete_expired_accounts_daily.py`. Test `test_privacy.py`.
**Produces:** `user_data.USER_DATA: tuple[UserTable(model, owner_column, export: bool), ...]`, `EXCLUDED: dict[str, str]`; `export_bytes(db, account_id) -> bytes` (ZIP of JSON, on demand, never stored, no PAN or secret). `privacy.log_request(db, actor, *, account_id, kind, detail, received_at, reason)` (`due_at` from `privacy.due_days`, C6); `start_erasure` (`schedule_account_deletion`); `close_completed_erasures(db, now) -> int` (delete job). Routes (`privacy.manage`) `/admin/api/privacy[/{id}/export.zip|/erase|/close]` (erase body `confirm` equals `account_label`).
```python
def test_export_registry_covers_every_user_table():  # every table with user_id, account_id, owner_user_id or household_member_id is in USER_DATA or EXCLUDED
def test_export_lists_every_route_and_no_pan(db_session, family_sharma):  # Rahul, Asha, Priya imports present; no "pan" key, no "ABCDE1234F"
def test_erasure_closes_only_after_cascade(db_session, erasure_req):  # 0 before hard delete, 1 after; confirm "Family 0000" -> 422
```

## Task AD2-9: Email & messages (12), Content (15), site banner
**Files:** C `services/admin/{email_admin,content,banners}.py`, `api/admin/{email,content}.py`, `api/site_banner.py`; M `templates.py` (`template_source`), `api/notifications.py` (one call). Test `test_email_content.py`.
**Produces:** `email_admin.record_events(db, events: Sequence[FeedbackEvent]) -> int` (idempotent; after `apply_feedback`); `tiles(db, now) -> EmailTiles` (`bounced_pct: str`); `log(db, *, cursor) -> list[EmailLogRow(at, to_masked, email_label, came_back)]`. `content.current(db, kind, key, *, on: date) -> ContentVersion | None`; `publish` refused while `needs_legal_ok` unapproved; `test_send` to the acting admin only; `template_source(kind)` returns the published `email_template`, else the default. Seeded consents `vault_storing`, `vault_forwarding`, `mfcentral_fetch` (no `connect_email`, Q50). `banners.active(db, now)`, `set_banner`, `end_banner`; public `GET /site-banner` -> `{text, tone} | null`.
```python
def test_feedback_fills_email_events_once(client, sns_bounce):  # same message twice -> one EmailEvent, one suppression
def test_email_log_masks_recipient(db_session, delivered_to_rahul): assert log(db_session, cursor=None)[0].to_masked == "r•••@example.test"
def test_publish_refused_without_legal_ok(owner, db_session, vault_consent_draft):  # PermissionError
```

## Task AD2-10: Blocked tests, Today, shell lines
- [ ] `cd backend && python -m pytest tests/models/test_admin_modules.py tests/services/admin tests/api/admin -q`, then `-m postgres`.
- [ ] `main.py` routers; number the migration; ledger `P1-ad-2 | p1ad2_admin_modules | <n> | five tables`; crontab and registry `host-stats`, `@manual` (C9).
- [ ] Today providers after `jobs`: quality, pipelines, privacy, reference, mfcentral, email, system; five tiles show. G1 on AD2-1 to 9; Opus on AD2-7, AD2-8.

## Front end (common)

Ids `mf-ad-<module>-<element>`. **Copy rule:** the copy file holds every visible string of each reference's `.pg` region, verbatim, in reading order; rows go into that state's fixture as shown (C10); unshown strings go under `NEW_` (C7). Run `wsl.exe -d Ubuntu -- bash "<ROOT>/Docs/orchestration/wave-fe-check.sh" ad2 test <paths>`: FAIL `Cannot find module`.

**Reference classes** (cards list extras): `ph` (`h1`, `sub`, right `btn s`, `btn o s`); `seg` mb 16px; tiles `g` `repeat(N,1fr)` gap 12px mb 16px, tile `cd` 16px (`eyebrow`, `mid` +`neg|wrn|pos` mt 6px, `xs mu` mt 4px); table `cd` `8px 12px` or `8px 20px`; `ban b-w|b-i`; chips `k-w`, `k-n`, `k-m`, `k-pos`, `k-i`; `ov`+`drw`; `ov`+`dlg` 540px; `lbl`, `inp`, `hint`, reason `inp ta` 64px with `k-n` "Required" 10.5px; `sw`; `step dn|on`, `stepline`.

## Task AD2-11: Foundation, kit
**Files:** C `admin/lib/adminModulesTypes.ts`, `useSavedFilter.ts` (+test), `admin/ui/ui.test.tsx`. **Produces:** TS mirrors of every response; `useSavedFilter(key)` (try/catch, memory fallback); kit `KpiTiles({tiles, columns})`, `Segmented`, `Drawer`, `ReasonField`, `Switch({on, disabled, label, onToggle})`, `Stepper`, `Banner`, `DataTable({heads, rows, csvHref?})`.
- [ ] Tests: ReasonField shows "Required" and the state 8 hint verbatim; Switch `role="switch"`; Drawer closes on Esc; useSavedFilter survives a throwing localStorage.

## Task AD2-12: Ops red tests
**Files:** `admin/features/{quality,pipelines,sources,results}/{Copy,Api,fixtures,Page.test}`. References `AD/04-imports-data-quality`, `05-data-pipelines-due-list`, `06-intake-dry-run`, `07-source-checks-one-moved`. Fixtures `qualityMockup`, `qualityEmpty`, `dueListMockup`, `intakeDryRun`, `intakeNeedsChoice`, `sourcesOneMoved`, `resultsRunning`, `resultsStuck`.
- [ ] Tests: copy; `mf-ad-quality-tile` x4 (Held `data-tone="neg"`), `-row` x3, resolve posts `{action, reason}`; `mf-ad-pipelines-due-row` x9, Kotak "Late"; commit waits for "Dry run OK"; `mf-ad-results-progress` `aria-valuenow`; Support has no write button.

## Task AD2-13: Ops card
**Reference:** `AD` states 4-7 (each `.html`, `.dark.html`, `.png`, `.dark.png`, `.tree.json`). Routes `/admin/imports`, `/admin/pipelines`, `/admin/pipelines/intake`, `/admin/sources`, `/admin/results`. **Tree:** `admin/ui/*` + `adminUi.css` (kit, first), `features/quality/QualityPage.tsx`, `features/pipelines/{PipelinesPage,DueList,IntakePage,DryRunPanel}.tsx`, `features/sources/SourcesPage.tsx`, `features/results/ResultsPage.tsx`. **Test ids:** `mf-ad-quality-tile|row|resolve`, `mf-ad-pipelines-seg|due-row|drop|intake-file|commit|undo`, `mf-ad-sources-row|ack|check-now`, `mf-ad-results-rebuild|progress|stuck-row`.
**Regions:** 4: tiles N=4, table `8px 20px`. 5: `ban b-w` mb 16px, footer `xs mu` mt 10px. 6: grid `320px 1fr`; `cd dash` centred 22px; file cards `12px 14px` (selected: border `--ac`, `box-shadow:0 0 0 3px var(--posbg)`), name ellipsis; right tiles `margin:10px 0 14px`, `ban b-i` mt 14px. 7: grid `1fr 1fr` mt 16px of two `cd` (`h3`, `sm bd` mt 6px). Results: kit.
**States:** one per fixture plus resolve, choose, undo, acknowledge dialogs (new strings). Left column 320px always; tables scroll in their card below 1280. **Allowed:** these files; **forbidden:** `backend/**`, red tests, `admin/shell/**`, other features. **Gate:** M3.

## Task AD2-14: Rules, reference, flags red tests
**Files:** `admin/features/{settings,reference,flags,mf-central}/*`. References `AD/08-rules-settings-history`, `09-tax-rules-ca-approval`, `10-reference-data-verify-queue`, `11-feature-flags`. Fixtures `settingsMockup` (state 8 values under contract keys, C10: `overview.small_holding_pct` 2.0, `xray.change_pct` 0.25 "0.20 from 1 Jan"), `taxRulesAwaitingCa`, `taxRulesNotAvailable`, `escalationQueue`, `flagsMockup` (no Gmail, Outlook, C5), `mfcOn`, `mfcOff`.
- [ ] Tests: copy; `mf-ad-settings-row` x6; History opens `mf-ad-settings-drawer`; Schedule change needs value, date, reason; `mf-ad-taxrules-approve` `aria-disabled` unless reviewer and not drafter; `mf-ad-flags-switch` `role="switch"`; production asks a second Owner's code; MF Central absent while the flag is off.

## Task AD2-15: Rules, reference, flags card
**Reference:** `AD` states 8, 9, 10, 11. Routes `/admin/settings`, `/admin/settings/tax-rules`, `/admin/reference/:tab`, `/admin/flags`, `/admin/mf-central`. **Tree:** `features/settings/{SettingsPage,SettingDrawer,TaxRulesPage}.tsx`, `features/reference/{ReferencePage,VerifyPanel}.tsx`, `features/flags/FlagsPage.tsx`, `features/mf-central/MfCentralPage.tsx`. **Test ids:** `mf-ad-settings-row|drawer|schedule`, `mf-ad-taxrules-step|approve|send-back`, `mf-ad-reference-seg|row|verify|keep-old`, `mf-ad-flags-switch`, `mf-ad-mfc-tile|member-row`.
**Regions:** 8: keys `mono`; drawer history `cd` `12px 14px`, form grid `1fr 1fr` gap 10px, footer mt auto (`btn` flex 1). 9: stepper gap 8px mb 16px; grid `1.5fr 1fr`; right `cd` column gap 12px, `btn off`. 10: grid `1fr 420px`; right `cd` border `--ac`; compare cards 10px on `--cd` and `--posbg`. 11: `sw`, `ban b-w` mt 16px. MF Central: kit.
**States:** one per fixture plus drawer, verify panel, production confirm (new: own draft, not available, confirm, MF Central). **Allowed / forbidden / gate:** as AD2-13.

## Task AD2-16: Users, privacy red tests
**Files:** `admin/features/{users,privacy}/*`. References `AD/12-users-support-account`, `13-break-glass-access`, `16-privacy-requests-dpdp`. Fixtures `accountMockup` ("r••••.s•••••@example.test", "+91 ••••• ••210 · ID 7f3c…a91e"), `breakglassDialog` ("SUP-1184"), `breakglassWaitingOwner`, `privacyMockup`.
- [ ] Tests: copy; PAN-shaped query not sent; "2 hours" absent for Support; "Open read-only view" needs ticket and reason; `mf-ad-privacy-row` x4; erase needs the typed label.

## Task AD2-17: Users, privacy card
**Reference:** `AD` states 12, 13, 16. Routes `/admin/users`, `/admin/users/:id`, `/admin/privacy`. **Tree:** `features/users/{UsersPage,AccountCard,BreakGlassDialog,ReadOnlyPortfolio,NotesPanel}.tsx`, `features/privacy/{PrivacyPage,LogRequestDialog,EraseDialog}.tsx`. **Test ids:** `mf-ad-users-search|account|action|breakglass-open|breakglass-dialog|note`, `mf-ad-privacy-row|log|export|erase`.
**Regions:** search mb 16px (`inp` max 520px); grid `1fr 1.2fr`; account actions wrap gap 8px, deletion colour `--nt`; right `ban b-i` mt 14px. 13: dialog with `seg` "30 min"/"2 hours", `ban b-w`, `btn` flex 1. 16: table `8px 20px`, `ban b-i` mt 12px.
**States:** one per fixture plus countdown, read-only portfolio, log and erase dialogs (all new). **Allowed / forbidden / gate:** as AD2-13.

## Task AD2-18: Email, content, system red tests
**Files:** `admin/features/{email,content,system}/*`, `features/site-banner/{siteBannerApi,siteBannerCopy}.ts`, `SiteBanner.test.tsx`. References `AD/15-content-consent-versions`, `17-email-messages`, `18-system-read-only`. Fixtures `emailMockup`, `contentConsents`, `systemMockup`, `systemBackupLate`, `bannerWarn`, `bannerNone`.
- [ ] Tests: copy; `mf-ad-system-tile` x6, secrets `neg`; publish `aria-disabled` without legal OK; `mf-site-banner` absent for `null`, `role="status"` otherwise.

## Task AD2-19: Email, content, system card
**Reference:** `AD` states 15, 17, 18. Routes `/admin/email`, `/admin/content`, `/admin/system`. **Tree:** `features/email/{EmailPage,SuppressionsPanel,BannerEditor}.tsx`, `features/content/{ContentPage,VersionPanel,TemplatePreview}.tsx`, `features/system/SystemPage.tsx`, `src/features/site-banner/SiteBanner.tsx`. **Test ids:** `mf-ad-email-tile|row|banner-edit`, `mf-ad-content-seg|row|publish|preview|test-send`, `mf-ad-system-tile`, `mf-site-banner`.
**Regions:** 17: tiles N=4, table `8px 20px`. 15: grid `1fr 1.2fr`; panel `note` mt 12px at 13px, grid `1fr 1fr` gap 10px, `btn off` + `btn o s`. 18: tiles N=3; secrets `mid neg`. Customer banner: one line above the page, `--ui-*`/`--warn*` tokens (owner approves).
**States:** one per fixture plus suppressions, banner editor, template preview (new). **Forbidden:** as AD2-13 plus customer files outside `src/features/site-banner/**`. **Gate:** M3.

## Task AD2-20: Routes, merges, M3
- [ ] `AdminApp.tsx` routes for 13 modules; mount `SiteBanner` in `shell/layout/AppLayout.tsx`.
- [ ] Merge the clone; `wave-fe-check.sh ad2 test src/admin src/features/site-banner`, `types`, `lint`, `build`, `build:admin`.
- [ ] M3 on states 4-13, 15-18 (three sizes, both themes); whole-branch Sonnet review.

## QA rows

1. Quality: a mixed member's hold shows both sides and clears once; a CAS-only hold shows two CAS dates.
2. Stored results: rebuild with progress and summary. Pipelines (after the AMC intake): drop, dry run, commit, undo.
3. Settings: Ops schedules 1.5, Owner approves, History shows both; a 7% exit load is refused; a tax drafter cannot approve.
4. Flags: production needs a second Owner; MF Central hidden while off. Users: PAN finds nothing; Support break-glass needs the Owner, ends at 30 minutes, pages audited.
5. Privacy: export without PAN; erasure ends "Done". Email: one bounce, one suppression. Vault consent blocked before legal OK. Today: five tiles.

## Conflicts to resolve with the owner (STOP, none resolved silently)

- **C1** AMC plan: `/ops/*` on customer sign-in, registry in code; spec: console in Admin, registry "into data". Plan: admin routes over the intake, registry in code; benchmark, TER, scheme-master extras not planned.
- **C2** P2-a (merges later) must implement the AD2-5 and AD2-6 adapters.
- **C3** Verify-queue names now follow P1-c3 (`list_queue`, `verify_entry`, `fix_entry`, `add_manual_entry`); P1-c3 has no "keep old value" action: add one to P1-c3 or drop the button (owner).
- **C4** Break-glass: roles table needs the Owner's OK; mockup 13 shows Support opening directly. Plan follows the table; grants are audit lines.
- **C5** One database per environment: only the current flag column is live; Gmail, Outlook rows dropped (Q50); new keys `tutorial_links`, `monthly_reminder_email`, `news`, `nse_symbol_fill`.
- **C6** DPDP due period (30, placeholder) and export delivery.
- **C7** Every `NEW_` string (unmocked screens, dialogs, empties, "Export CSV").
- **C8** P1-0a files touched: `template_source`, the feedback route.
- **C9** Not planned: "re-run a failed import step", "merge or unmerge members" (no unmerge service); `@manual` jobs need P1-ad-1's crontab test to skip them.
- **C10** State 8 keys (`freshness.due_days`, `xray.change_pp`, others) differ from the contracts and the "pp" rule; state 12 shows a real mail domain. Fixtures use contract keys, `example.test`.
- **C11** "Update address", "Add source" need code changes; not built.
- **C12** New consents live in `content_versions` (P2-b2 reads `content.current`, adds `ConsentDocumentType` values).

## Self-review

Modules 3-15 covered; module 1's lines are Today providers; AD2-3, 7, 8 test all three route mixes; debt only via P2-a's seam. New cross-plan names are the Produces of AD2-2 (`set_progress`), AD2-4, AD2-5 (`register_setting_family`, `TaxRulesAdmin`), AD2-6, AD2-7 (`unlock_identifier`, `reissue_undo_link`), AD2-8 (`consent_trail`, `USER_DATA`), AD2-9 (`content.current`, `record_events`, `GET /site-banner`).
