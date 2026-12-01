# MF P1-0a: Outside Sources, Notifications Core, Encrypted Store, Settings and Flags

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first. This program runs the **orchestrator and workers** strategy: Claude orchestrates; Codex builds the back end; Antigravity builds front-end UI from packets. **This plan has no front end: no Antigravity task, no mockup set, no packet.** The bell, the Notifications page and the Notifications settings screen belong to plan P1-b.

**Goal:** Build the plumbing every later plan stands on: the NSE address fix (N1), the three-layer watch on outside addresses (N2), the notification service with its outbox, templates, unsubscribe, SES feedback and API (NT core, today's direct emails moved onto it), the encrypted per-file document store with crypto-shredding, and the settings and feature-flag tables with their readers.

**Architecture:** Five independent back-end pieces in one branch, in this order: N1 (one file), N2 (`services/source_watch/`, `run-job.sh`, one job), settings and flags (`services/settings.py`), notifications (`services/notifications/`, `api/notifications.py`, two jobs), encrypted store (`services/stored_objects/`). Four new migrations, all additive (new tables only). No existing route changes shape. Ops emails (N2) stay on the direct SES sender so they still work when the database is down; user emails (NT) go through the outbox.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic, Pydantic, pytest, httpx, `cryptography` (AES-256-GCM, already used by PAN encryption), boto3 (`ses`, `sesv2`). No new dependency.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (v12): N1 (lines 416 to 437), N2 (440 to 469), NT (742 to 784), item 05 "Encryption model" and "Locked PDFs" (908 to 925), AD "Rules & settings", "Feature flags" and Database (1117 to 1190). Contract names: `2026-12-01-mf-cross-plan-contracts.md` (Settings and flags, Notifications, Encrypted object store).

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to it, copied from the spec:

- N1: `nse_filings_base_url` default `https://www.nseindia.in`; XBRL host allow-list `nseindia.com`, `nseindia.in` and their subdomains, https only, no username or password; keep "no redirects"; a 3xx gives the reason `moved_to:<host>`; new alert `no_readable_filings` when the list call succeeds but 0 rows survive parsing for every symbol in a run.
- N2: the hook logs `SOURCE_MOVED source=<name> from=<host> to=<host>`; `run-job.sh` sends one ATTENTION email when a run that exited 0 prints `_ALERT` or `SOURCE_MOVED`; job `source-check-daily` at **05:15 IST**; core sources and user-facing registrar pages daily, the fund-house sites weekly on Sundays; a change is emailed once, appears in a Monday reminder, and a "resolved" email follows; table `source_checks`. Sample email subject: `ATTENTION: 2 outside sources changed (source check, 29 Nov 2026)`.
- NT quiet rules: at most one non-required email a week per account (`reminders.weekly_cap` 1); anything that can wait joins the monthly email; nothing between 21:00 and 08:00 IST (`notify.quiet_from` "21:00", `notify.quiet_until` "08:00"); a reminder is skipped if the member became up to date before it went out. Outbox: 3 tries with back-off; idempotent per dedupe key. In-app items kept 90 days. No open-tracking pixel; emails name members and dates, never amounts or fund names. One-click unsubscribe (`List-Unsubscribe`) on every non-required email; required kinds (`security_account`) never.
- Store (spec "Encryption model"): a random 256-bit key per file, AES-256-GCM; the file key wrapped by `VAULT_MASTER_KEY` with its version stored on the row; authenticated data binds the document id and the family id; deleting destroys the wrapped key and the file; rotation re-wraps keys only; duplicate detection by HMAC with a server pepper, never a plain hash; no PAN in metadata or logs.
- Settings and flags: keys and values fixed by the contracts file (`freshness.amber_days` 30 ... `notify.quiet_until` "08:00"); flags `mfcentral`, `vault_forwarding`, `scenario_hypotheticals`; cached at most 60 s.

## Review Focus

1. **A silent drop that looks like success:** an `.in` XBRL link rejected by the allow-list, or a changed address that leaves the job green with no filings. [Task 2: `test_in_xbrl_link_accepted`, `test_run_where_every_row_is_dropped_raises_no_readable_filings`]
2. **An outside address nobody watches:** a new `https://` host in `backend/app` with no registry entry, or an alert email sent every day while a source stays changed. [Task 5: `test_every_outside_address_in_app_is_in_the_registry`; Task 7: `test_changed_source_emails_once_then_resolved`]
3. **An email that leaks or loops:** an OTP, undo token or reset link stored in an outbox row, an unsubscribe link scanned by a mail filter that switches things off, a bounce loop sending again, or the same dedupe key sending twice. [Task 11: `test_delivery_rows_never_hold_codes_or_links`; Task 12: `test_get_unsubscribe_does_not_change_anything`; Task 13: `test_hard_bounce_suppresses_and_sends_nothing_more`; Task 9: `test_same_dedupe_key_never_sends_twice`]
4. **A file readable by the wrong account, or not really deleted:** a document decrypted under another family's id, a deleted file whose key survives, a rotation that rewrites files. [Task 15: `test_read_with_another_owner_is_refused`, `test_aad_binds_object_and_owner`, `test_delete_destroys_key_and_bytes`, `test_rotation_rewraps_keys_only`]
5. **A setting read stale or a flag open to everyone:** a newer `effective_from` ignored, a future-dated row used early, a flag with an allow-list reaching all accounts. [Task 6: `test_newest_effective_from_on_or_before_wins`, `test_flag_allow_list_limits_reach`]

## Waits for

Nothing: wave 1, first in the build order (spec build order 1, batch P1-0). Merges first or second (with P1-0b) into `mf-candidate`. P1-ad-1 later adds the writers for settings and flags, the job-recording change to `run-job.sh`, and `content_versions` for template editing; P1-b builds the bell, page and settings screen and registers its reminder relevance check; P1-0b, P1-c2, P2-a, P2-b2 and P2-b1 (X) call `notify`.

## Branches and folders

- Integration branch `batch/p1-0a` from `mf-candidate`; Codex lane `batch/p1-0a-be`. Worktrees `C:\Users\Dell\lanes\unifolio-p1-0a` and `C:\Users\Dell\lanes\unifolio-p1-0a-be`. Lane: Codex-1, wave 1. No red-test lane and no Antigravity clone (no front end).
- Every Codex prompt carries above its code block: worker (Codex-BE), project folder to open, branch, new or reuse.
- Handoffs: `Docs/orchestration/2026-12-xx-p1-0a-<task>-handoff.md` from `.claude/skills/model-orchestration/references/handoff-doc-template.md`, one line each in `Docs/orchestration/delegation-log.md`.
- Backend test commands run from `backend/`. Codex cannot run TestClient, async or Postgres tests: it writes them, tries once, reports BLOCKED, and Claude runs them.

## Conflicts noted while reading (full list at the end)

The contracts file types `account_id`, `owner_user_id`, `user_id` and `member_id` as `int`; the live `users.id` and `household_members.id` are `Uuid`. This plan writes `uuid.UUID` everywhere (see "Conflicts to resolve with the owner", item 1).

## File Structure

| File | Create / Modify | Responsibility |
|---|---|---|
| `backend/app/config.py` | Modify (Claude, Task 1) | New settings: `nse_filings_base_url`, `vault_master_key`, `vault_master_key_version`, `vault_master_key_previous`, `vault_master_key_previous_version`, `vault_hmac_pepper`, `unsubscribe_secret`, `ses_feedback_topic_arn`, `source_check_enabled` |
| `backend/app/main.py` | Modify (Claude, Task 1) | `app.include_router(notifications.router)`; startup key check (`decode_key`) for the vault keys when `environment != "development"` |
| `backend/app/models/__init__.py` | Modify (Claude, Task 1) | Import the four new model modules |
| `backend/app/services/analytics/filings_book_value.py` | Modify | N1: base URL from config, host allow-list, `moved_to`, `no_readable_filings` |
| `backend/scripts/jobs/refresh_filings_book_value.py` | Modify | Pass the alert through; exit code unchanged semantics |
| `backend/app/services/source_watch/__init__.py` | Create | Package marker |
| `backend/app/services/source_watch/hooks.py` | Create | Shared redirect hook for httpx clients (`SOURCE_MOVED`) |
| `backend/app/services/source_watch/registry.py` | Create | The registry: one `SourceEntry` per outside address |
| `backend/app/services/source_watch/check.py` | Create | The probe (no redirects, status, host, kind, key fields) |
| `backend/app/services/source_watch/state.py` | Create | The `source_checks` state machine (once, Monday reminder, resolved) |
| `backend/app/services/source_watch/mail.py` | Create | Builds the ops email text; sends through the direct SES sender |
| `backend/app/models/source_checks.py` | Create | `SourceCheck` model |
| `backend/scripts/jobs/check_sources_daily.py` | Create | The `source-check-daily` job |
| `backend/scripts/send_job_failure_alert.py` | Modify | Pure `build_message(job, code, output)`; `ATTENTION` mode |
| `deploy/leapswitch/scripts/run-job.sh` | Modify | Layer 2: warning email on a clean run with `_ALERT` / `SOURCE_MOVED` |
| `deploy/leapswitch/tests/test-deploy.sh` | Modify | Layer 2 cases, same style as the disk alert |
| `deploy/leapswitch/crontab.leapswitch` | Modify | Cron lines in the table at the end |
| `backend/app/models/app_settings.py` | Create | `AppSetting`, `FeatureFlag` |
| `backend/app/services/settings.py` | Create | `get_setting`, `flag_enabled`, `KNOWN_SETTING_KEYS`, `KNOWN_FLAG_KEYS` |
| `backend/app/models/notifications.py` | Create | `NotificationKind`, `Notification`, `NotificationDelivery`, `NotificationPreference`, `EmailSuppression` |
| `backend/app/services/notifications/kinds.py` | Create | The 13 kind rows as data (`KIND_SEED`), `KindDef` |
| `backend/app/services/notifications/service.py` | Create | `notify`, `send_required_now`, `register_relevance_check` |
| `backend/app/services/notifications/rules.py` | Create | Channels, preferences, snooze, quiet hours, weekly cap, digest hold |
| `backend/app/services/notifications/outbox.py` | Create | `run_outbox(db, now, provider)`: pick up, render, send, retry |
| `backend/app/services/notifications/templates.py` | Create | Default templates per kind (HTML and text), `render` |
| `backend/app/services/notifications/tokens.py` | Create | Signed unsubscribe tokens |
| `backend/app/services/notifications/preferences.py` | Create | Read and write preferences, snooze |
| `backend/app/services/notifications/feedback.py` | Create | SNS message verification and SES bounce / complaint handling |
| `backend/app/services/notifications/cleanup.py` | Create | 90-day purge, deletion cascade, data export rows |
| `backend/app/api/notifications.py` | Create | The routes in the contracts file, plus `POST` on the unsubscribe path |
| `backend/app/services/auth/email_provider.py` | Modify | `send_with_headers(...) -> str` on both providers (SES v2 for headers) |
| `backend/app/services/auth/otp.py` | Modify (about line 177) | Email OTP through `send_required_now` |
| `backend/app/services/auth/head_change.py` | Modify (about lines 925 to 955 and 1558 to 1582) | Head-change notices through `send_required_now` |
| `backend/app/services/auth/contact_change_events.py` | Modify (about line 160) | Contact-change notice through `send_required_now` |
| `backend/app/services/auth/account_deletion.py` | Modify (in `hard_delete_expired_accounts`) | Call the notification and stored-object purges in the cascade |
| `backend/scripts/jobs/send_notifications.py` | Create | The `notification-outbox` job |
| `backend/scripts/jobs/purge_notifications.py` | Create | The `notifications-purge-daily` job |
| `backend/app/models/stored_objects.py` | Create | `StoredObject` |
| `backend/app/services/stored_objects/envelope.py` | Create | Key generation, wrapping, AAD, HMAC |
| `backend/app/services/stored_objects/store.py` | Create | `put`, `read`, `delete`, `usage_bytes`, `delete_all_for_user`, `rewrap_all` |
| `backend/alembic/versions/` | Create 4 files | Unnumbered, see Migration list |
| Tests | Create | `backend/tests/services/analytics/test_filings_book_value.py` (modify), `tests/services/source_watch/test_{hooks,registry,check,state}.py`, `tests/scripts/test_send_job_failure_alert.py`, `tests/scripts/test_check_sources_daily.py`, `tests/services/test_settings.py`, `tests/services/notifications/test_{kinds,service,rules,outbox,templates,tokens,feedback,cleanup}.py`, `tests/api/test_notifications_routes.py`, `tests/services/auth/test_required_emails.py`, `tests/services/stored_objects/test_{envelope,store}.py`, `tests/test_p1_0a_migrations.py` |

Verify before writing: `Glob backend/app/services/analytics/filings_book_value.py`, `backend/scripts/send_job_failure_alert.py`, `deploy/leapswitch/scripts/run-job.sh`, `deploy/leapswitch/tests/test-deploy.sh`, `backend/app/services/auth/{otp,head_change,contact_change_events,account_deletion,email_provider}.py` (all exist as of 1 Dec). `backend/app/services/source_watch/`, `settings.py`, `notifications/` and `stored_objects/` do not exist yet.

## Task list

| ID | What | Builder | Size (days) | Gate |
|---|---|---|---|---|
| 0 | Branches, folders, baseline test run, Alembic head recorded | Claude | 0.25 | none |
| 1 | Config, `main.py` router and startup lines, models import | Claude | 0.25 | none |
| 2 | N1: NSE address fix | Codex-BE | 1 | G1 |
| 3 | N2 layer 1: redirect hook on the 14 clients | Codex-BE | 1 | G1 |
| 4 | N2 layer 2: warning email from `run-job.sh` | Codex-BE | 0.5 | G1 |
| 5 | N2 layer 3a: source registry and the "every address is listed" test | Codex-BE | 1 | G1 |
| 6 | Settings and flags: tables, readers | Codex-BE | 1 | G1 |
| 7 | N2 layer 3b: probe, `source_checks`, repeat rule, emails, job | Codex-BE | 1.5 | G1 |
| 8 | NT: tables, kind catalogue, migration | Codex-BE | 1 | G1 |
| 9 | NT: `notify` and the rules | Codex-BE | 2 | G1 |
| 10 | NT: templates, SES headers, outbox worker, job | Codex-BE | 2 | G1 |
| 11 | NT: `send_required_now`, today's emails moved onto it | Codex-BE | 1 | G1 |
| 12 | NT: tokens, preferences, API, unsubscribe | Codex-BE | 1.5 | G1 |
| 13 | NT: SES feedback endpoint, suppression, purge, cascade | Codex-BE | 1.5 | G1 |
| 14 | Claude: run every API, async and Postgres test; review fixes | Claude | 1 | G1 |
| 15 | Encrypted store with crypto-shredding | Codex-BE | 2.5 | G1 and the Opus gate (master Task M4) |
| 16 | Claude: migration review, deploy-guide inputs, merge | Claude | 0.5 | M2 |

Spec sizes: N1 not sized (one file, about 1 d); N2 3 to 4 d (tasks 3, 4, 5, 7); NT backend 7 to 9 d less the screens (service, rules, outbox 3 d; templates and unsubscribe 1 to 2 d; moving emails 1 d: tasks 8 to 13). Settings and flags (1 d) and the store (2.5 d) are sized here; the spec sizes the store inside item 05 ("Vault core 5 to 6 d").

---

### Task 0: Lane setup (Claude)

- [ ] **Step 1:** Cut `batch/p1-0a` and `batch/p1-0a-be` from `mf-candidate`; create the two worktrees. Run `cd backend && pytest tests/services/analytics/test_filings_book_value.py tests/scripts tests/api/test_email_otp_routes.py tests/api/test_head_change_routes.py tests/api/test_contact_change_routes.py -q` and record the pass count as the baseline. Confirm `alembic heads` prints `0054 (head)`.
- [ ] **Step 2:** `Glob` the "Modify" paths above and note any drift in the execution log.

### Task 1: Shared-file lines (Claude)

**Files:** Modify `backend/app/config.py`, `backend/app/main.py`, `backend/app/models/__init__.py`.

**Interfaces — Produces** (names every later task reads):

```python
# config.py, class Settings
nse_filings_base_url: str = "https://www.nseindia.in"
vault_master_key: str = ""                 # base64, 32 bytes; required outside development
vault_master_key_version: int = 1
vault_master_key_previous: str = ""        # set only during a rotation
vault_master_key_previous_version: int = 0
vault_hmac_pepper: str = ""                # base64, 32 bytes; duplicate-detection hash
unsubscribe_secret: str = ""               # base64, 32 bytes; signs unsubscribe tokens
ses_feedback_topic_arn: str = ""           # the one SNS topic the feedback endpoint accepts
source_check_enabled: bool = True
```

- [ ] **Step 1:** Add the lines above. In `main.py` add `app.include_router(notifications.router)` after the `legal` router, and in startup call `decode_key(value, name)` (from `app.services.import_.crypto`) for `vault_master_key`, `vault_hmac_pepper` and `unsubscribe_secret` when `settings.environment != "development"`, mirroring how `PAN_ENCRYPTION_KEY` is checked. Add `app_settings, notifications, source_checks, stored_objects` to `models/__init__.py`.
- [ ] **Step 2:** Add to `backend/tests/conftest.py` an autouse fixture setting fixed valid test values for the four keys, beside `_default_test_pan_keys` (two distinct values per key pair, same reasoning as the existing comment). Commit: `git add backend/app/config.py backend/app/main.py backend/app/models/__init__.py backend/tests/conftest.py` then `git commit -m "p1-0a: settings and router lines"`.

The modules imported in `main.py` and `models/__init__.py` land in Tasks 6 to 15; Claude commits these lines last on the lane, or guards the imports until then. The four keys are generated once per environment with `python -c "import os,base64;print(base64.b64encode(os.urandom(32)).decode())"` and written into the root-owned `.env` by the manager's Claude (deploy guide, Task 16). They never enter a repository file.

---

### Task 2: N1, NSE address fix (Codex-BE)

**Files:**
- Modify: `backend/app/services/analytics/filings_book_value.py` (lines 38 to 40 the three URL constants; 139 to 149 `_safe_xbrl_url`; 83 to 90 `FilingSourceError`; 390 to 411 `_get`; 450 to 510 `refresh_filings_book_values`), `backend/scripts/jobs/refresh_filings_book_value.py`.
- Test: `backend/tests/services/analytics/test_filings_book_value.py` (add, keep every existing test green).

**Interfaces:**
- Consumes: `settings.nse_filings_base_url` (Task 1).
- Produces:

```python
ALLOWED_XBRL_DOMAINS: tuple[str, ...] = ("nseindia.com", "nseindia.in")
def filings_urls(base: str | None = None) -> tuple[str, str]: ...   # (handshake_url, list_url) from settings.nse_filings_base_url
class FilingSourceError(Exception): reason: str                       # now may be "moved_to:<host>"
# FilingsRunResult.stopped gains the values "moved" and "no_readable_filings"
```

- [ ] **Step 1: Write the failing tests** (use the file's existing fake-transport helpers for `NseFilingsClient`; no network):

```python
def test_301_gives_the_moved_to_reason():
    # transport answers 301 with Location https://www.nseindia.in/x
    with pytest.raises(FilingSourceError) as exc:
        asyncio.run(client_with(redirect("https://www.nseindia.in/x")).handshake())
    assert exc.value.reason == "moved_to:www.nseindia.in"

def test_a_3xx_without_a_location_is_status_reason():
    ...  # 302, no Location -> reason "status_302"

def test_base_url_comes_from_settings(monkeypatch):
    monkeypatch.setattr(settings, "nse_filings_base_url", "https://www.nseindia.example")
    assert filings_urls()[0].startswith("https://www.nseindia.example/companies-listing")

def test_in_xbrl_link_accepted():
    assert _safe_xbrl_url("https://nsearchives.nseindia.in/corporate/xbrl/a.xml") == "https://nsearchives.nseindia.in/corporate/xbrl/a.xml"

@pytest.mark.parametrize("url", [
    "https://evilnseindia.in/a.xml", "https://nseindia.in.evil.com/a.xml",
    "http://nsearchives.nseindia.in/a.xml", "https://user:pw@nsearchives.nseindia.in/a.xml",
    "https://example.org/a.xml"])
def test_foreign_or_unsafe_xbrl_host_still_rejected(url):
    assert _safe_xbrl_url(url) is None

def test_com_xbrl_link_still_accepted():
    ...  # nsearchives.nseindia.com still passes (both hosts answer today)

def test_run_where_every_row_is_dropped_raises_no_readable_filings(caplog):
    # fake source: list_filings returns [] for every symbol because rows existed but none parsed;
    # the client reports the raw row count via FilingsSource.last_raw_rows (see Produces)
    result = asyncio.run(refresh_filings_book_values(store, [("INE1","TCS"),("INE2","INFY")], source_all_dropped, today=D))
    assert result.success is False and result.stopped == "no_readable_filings"
    assert "FILINGS_BOOK_VALUE_ALERT no_readable_filings" in caplog.text

def test_some_symbols_with_readable_rows_never_raise_it(caplog):
    ...  # one symbol parses, one drops: success True, no no_readable_filings line

def test_symbol_with_genuinely_no_filings_does_not_count_as_dropped():
    ...  # list returned 0 raw rows (not "rows dropped"): normal skip, no alert
```

For the dropped-row signal: `list_filings` keeps returning `list[FilingRow]`; `NseFilingsClient` additionally records `self.last_raw_row_count: int` (rows in the answer before parsing). `refresh_filings_book_values` reads it through `getattr(source, "last_raw_row_count", None)`; a symbol counts as "dropped" when raw count > 0 and parsed rows == 0. The alert fires when `considered >= 1`, every considered symbol was "dropped" and none returned a parsed row.

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/analytics/test_filings_book_value.py -k "moved_to or in_xbrl or base_url or no_readable or foreign_or_unsafe" -v`. Expected: `AttributeError: ... filings_urls` / `assert 'status_301' == 'moved_to:www.nseindia.in'`.
- [ ] **Step 3: Implement.** Replace the three constants with `filings_urls()`; `NseFilingsClient` reads them at construction (a setting change needs no code change). `_safe_xbrl_url` accepts `host == d or host.endswith("." + d)` for `d in ALLOWED_XBRL_DOMAINS`, still `https` only and no userinfo. In `_get`, for status 300 to 399 raise `FilingSourceError(f"moved_to:{host}")` where `host` is the lower-cased hostname of the `Location` header (absolute or relative; a relative `Location` means same host, reason `moved_to:<request host>`), falling back to `status_<code>` when there is no Location. Log `FILINGS_BOOK_VALUE_ALERT moved_to host=<host>` once per run (first occurrence) and return `FilingsRunResult(False, stopped="moved")` immediately: a move stops the run like a block, since every later request would move too. `follow_redirects` stays `False`. Add the `no_readable_filings` rule above after the loop, returning `success=False`.
- [ ] **Step 4: Run, expect PASS:** same command, then the whole file `pytest tests/services/analytics/test_filings_book_value.py -q` (all prior tests green).
- [ ] **Step 5: Commit:** `git add backend/app/services/analytics/filings_book_value.py backend/scripts/jobs/refresh_filings_book_value.py backend/tests/services/analytics/test_filings_book_value.py && git commit -m "p1-0a: N1 NSE address from config, .in allow-list, moved_to and no_readable_filings alerts"`.
- [ ] **Step 6 (Claude, at deploy):** the staging re-run "confirm it processes stocks" is a row in the QA list and the deploy guide (Task 16); it cannot run in a sandbox (NSE blocks AWS and Codex).

Not a mixed-source item: nothing here reads imports or folio facts (state this in the handoff).

---

### Task 3: N2 layer 1, the shared redirect hook (Codex-BE)

**Files:**
- Create: `backend/app/services/source_watch/__init__.py`, `hooks.py`.
- Modify (one line each, passing `event_hooks=`): the 14 outside-call clients. The 14 are fixed by grep at task start and written into the handoff: `amfi_aaum_client.py`, `amfi_factsheet_client.py` (two clients, lines 336 and 1050, counted once), `amfi_market_cap_client.py`, `amfi_ter_client.py`, `filings_book_value.py`, `nse_indices_client.py`, `nse_symbol_fill.py`, `portfolio_disclosure_client.py`, `scheme_universe.py`, `stock_fundamentals_client.py`, `dashboard/arn_lookup.py`, `dashboard/nav.py`, `import_/enrich.py`, `news/ingest.py` (all under `backend/app/services/`). If the grep finds a client not in this list, add it and say so in the report.
- Test: `backend/tests/services/source_watch/test_hooks.py`.

**Interfaces:**
- Produces:

```python
def moved_hook(source: str) -> Callable[[httpx.Response], Awaitable[None]]: ...
def client_hooks(source: str) -> dict[str, list]: ...     # {"response": [moved_hook(source)]}, pass as httpx event_hooks=
def log_if_moved(source: str, request_host: str, location_or_final_host: str | None) -> bool: ...
```

- [ ] **Step 1: Write the failing tests** (httpx `MockTransport`, async):

```python
def test_redirect_to_another_host_logs_source_moved(caplog):
    # transport: GET https://old.example/a -> 301 Location https://new.example/a ; follow_redirects=True; then 200
    ... ; assert "SOURCE_MOVED source=nse_test from=old.example to=new.example" in caplog.text

def test_same_host_redirect_logs_nothing(caplog):
    # http -> https on the same host, and /a -> /b on the same host
    assert "SOURCE_MOVED" not in caplog.text

def test_relative_location_is_same_host():
    assert log_if_moved("s", "a.example", "/path") is False

def test_followed_redirect_ending_on_another_host_is_logged_once(caplog):
    # two hops, only the first changes host: exactly one SOURCE_MOVED line
    assert caplog.text.count("SOURCE_MOVED") == 1

def test_hook_never_raises_and_never_changes_the_response():
    # Location header garbage -> no exception, response untouched

def test_hook_does_not_log_the_query_string_or_path(caplog):
    # request https://a.example/p?token=abc -> the log line holds hosts only
    assert "token" not in caplog.text and "/p" not in caplog.text

def test_each_of_the_14_clients_is_built_with_the_hook():
    # parametrised over the 14 modules: build the client through its constructor/factory with a monkeypatched
    # httpx.AsyncClient that records kwargs; assert "response" hook present
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/source_watch/test_hooks.py -v` → `ModuleNotFoundError: app.services.source_watch`.
- [ ] **Step 3: Implement.** The hook is an httpx response event hook, so it fires for every hop of a followed redirect and for the unfollowed reply of a no-redirect client. For a 3xx response it compares the request host with the `Location` host; for a non-3xx response it compares `response.history[0].request.url.host` with the final host. Log with `logger.warning("SOURCE_MOVED source=%s from=%s to=%s", ...)`, hosts only. Wrap the body in `try/except Exception` and swallow (a watch must never break a fetch). Add `event_hooks=client_hooks("<source name>")` to each of the 14 constructors; the source name is the registry name (Task 5) so the log and the registry agree. Clients that follow redirects keep following; `filings_book_value` keeps refusing them. Clients that accept an injected client (tests) are unchanged.
- [ ] **Step 4: Run, expect PASS:** same command plus `pytest tests/services/analytics -q -x` (no client regressed).
- [ ] **Step 5: Commit** explicit paths: `backend/app/services/source_watch/__init__.py backend/app/services/source_watch/hooks.py` and the 14 client files and `backend/tests/services/source_watch/test_hooks.py`.

---

### Task 4: N2 layer 2, warning email from `run-job.sh` (Codex-BE)

**Files:**
- Modify: `deploy/leapswitch/scripts/run-job.sh`, `backend/scripts/send_job_failure_alert.py`, `deploy/leapswitch/tests/test-deploy.sh`.
- Create: `backend/tests/scripts/test_send_job_failure_alert.py`.

**Interfaces:**
- Produces: `build_message(job_name: str, code: str, output: str, *, host_label: str = "LeapSwitch staging") -> tuple[str, str]` (subject, body) in `send_job_failure_alert.py`. `code == "ATTENTION"` gives subject `[LeapSwitch staging] <job> needs attention` and a body listing only the matching lines (the caller already filtered); any numeric code keeps today's subject `[LeapSwitch staging] <job> failed (exit <code>)` and body byte for byte. `main()` accepts `ATTENTION` as the second argument.
- `run-job.sh` ordering: a nonzero exit sends the failure email as today and nothing else; a zero exit scans `$output` and, when any line matches `[A-Z_]+_ALERT( |$)` or `SOURCE_MOVED`, sends **one** ATTENTION email containing those lines (at most 50, each cut at 400 characters) through `send_job_failure_alert.py "$job_name" ATTENTION`. The send never changes the job's exit status.

- [ ] **Step 1: Write the failing tests.**

Python (`test_send_job_failure_alert.py`):

```python
def test_failure_message_is_unchanged():
    assert build_message("nav-daily", "1", "boom") == ("[LeapSwitch staging] nav-daily failed (exit 1)",
        "nav-daily exited 1 on LeapSwitch staging.\n\nLast output:\nboom")

def test_attention_message_lists_the_lines_and_says_exit_was_zero():
    s, b = build_message("filings-book-value", "ATTENTION", "FILINGS_BOOK_VALUE_ALERT many_stocks_skipped skipped=9 considered=20")
    assert s == "[LeapSwitch staging] filings-book-value needs attention"
    assert "FILINGS_BOOK_VALUE_ALERT many_stocks_skipped" in b and "finished with exit 0" in b

def test_attention_body_is_capped_at_8000_characters():
    ...
def test_main_attention_mode_needs_no_exit_code_number(monkeypatch, capsys): ...  # stub provider records one send
```

Shell (`test-deploy.sh`, new section "10. warning email (run-job.sh)"; extend the fake `docker` so `compose run --rm -T backend python scripts/jobs/*` prints `$FAKE_JOB_OUT` and exits `${FAKE_JOB_RC:-0}`, and `compose run ... send_job_failure_alert.py` copies its stdin to `$LOG.stdin`):

```sh
FAKE_JOB_OUT="all fine" job cleanrun                       ; lacks "$work/cleanrun.log" "send_job_failure_alert" "clean run -> no email"
FAKE_JOB_OUT="X_ALERT many_stocks_skipped skipped=9" job alertrun ; has "$work/alertrun.log" "send_job_failure_alert.py filings-book-value ATTENTION" "run with an _ALERT line -> one ATTENTION email"
FAKE_JOB_OUT="SOURCE_MOVED source=nse from=a to=b" job movedrun   ; has "$work/movedrun.log" "ATTENTION" "SOURCE_MOVED line -> ATTENTION email"
FAKE_JOB_OUT="boom" FAKE_JOB_RC=1 job failrun              ; has "$work/failrun.log" "send_job_failure_alert.py filings-book-value 1" "failed run -> failure email"
                                                             lacks "$work/failrun.log" "ATTENTION" "failed run -> no second email"
FAKE_JOB_OUT="A_ALERT x\nB_ALERT y" job tworun             ; [ "$(grep -c 'send_job_failure_alert' "$work/tworun.log")" = 1 ] && ok "two alert lines -> still one email" || bad "one email"
has "$work/alertrun.log.stdin" "X_ALERT many_stocks_skipped" "the alert line is in the email body"
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/scripts/test_send_job_failure_alert.py -v` → `ImportError: cannot import name 'build_message'`; `sh deploy/leapswitch/tests/test-deploy.sh` → `FAIL - run with an _ALERT line -> one ATTENTION email`.
- [ ] **Step 3: Implement** as in Interfaces. `run-job.sh` stays POSIX sh (`grep -E`, `head -n 50`, `cut -c1-400`); it must still `printf '%s\n' "$output"` first and `exit "$status"`. P1-ad-1 later adds job recording after these lines; leave a one-line comment `# P1-ad-1 adds record_job start/end here` and do not pre-build it.
- [ ] **Step 4: Run, expect PASS:** both commands above; the whole `test-deploy.sh` ends `N passed, 0 failed`.
- [ ] **Step 5: Commit:** `git add deploy/leapswitch/scripts/run-job.sh deploy/leapswitch/tests/test-deploy.sh backend/scripts/send_job_failure_alert.py backend/tests/scripts/test_send_job_failure_alert.py`.

---

### Task 5: N2 layer 3a, the source registry (Codex-BE)

**Files:**
- Create: `backend/app/services/source_watch/registry.py`.
- Test: `backend/tests/services/source_watch/test_registry.py`.

**Interfaces:**
- Produces:

```python
class SourceKind(StrEnum): HTML="html"; JSON="json"; PDF="pdf"; ZIP="zip"; CSV="csv"; EXCEL="excel"; TEXT="text"

@dataclass(frozen=True)
class SourceEntry:
    name: str                         # e.g. "nse_filings_list"; also the SOURCE_MOVED source=<name>
    url: str                          # the address probed
    expected_host: str                # exact host, or "*.suffix" for a regional pattern
    kind: SourceKind
    used_by: str                      # the job or screen, plain words
    users_sent_here: bool = False     # a page users are sent to (CAMS request page, KFintech and CAMS SOA pages)
    cadence: Literal["daily", "weekly"] = "daily"
    expected_status: int = 200        # a known-blocked source (HDFC 403, JM 406) lists its steady answer
    json_keys: tuple[str, ...] = ()   # fields that must still be present (JSON sources only)
    url_setting: str | None = None    # settings attribute the address is read from, e.g. "nse_filings_base_url"

REGISTRY: tuple[SourceEntry, ...]
IGNORED_HOSTS: dict[str, str]         # host -> reason it is not a backend outside call
def entry_for(name: str) -> SourceEntry: ...
def fingerprint(entry: SourceEntry) -> str: ...      # sha256 hex of the expected fields; changes when the registry is edited
```

Cadence rule: `users_sent_here` and the core hosts (NSE four hosts, AMFI two, mfapi, niftyindices, Yahoo, Screener, GDELT, web.archive.org, SNS signing-certificate host pattern `sns.*.amazonaws.com`) are `daily`; the roughly 60 fund-house factsheet and disclosure sites are `weekly`.

- [ ] **Step 1: Write the failing tests.**

```python
def test_every_outside_address_in_app_is_in_the_registry():
    hosts = hosts_found_in_python_literals(APP_DIR)          # regex https?://([A-Za-z0-9.-]+) over backend/app/**/*.py, excluding tests
    listed = {entry.expected_host for entry in REGISTRY} | set(IGNORED_HOSTS)
    missing = sorted(h for h in hosts if not covered(h, listed))   # covered() handles "*.suffix" entries
    assert missing == [], f"add these hosts to source_watch/registry.py: {missing}"

def test_registry_test_fails_when_an_address_is_missing(tmp_path):
    # write a throwaway module containing "https://new-source.example/x" and run the same scan over it:
    assert hosts_found_in_python_literals(tmp_path) == {"new-source.example"}
    assert not covered("new-source.example", {e.expected_host for e in REGISTRY})

def test_every_entry_host_matches_its_url_and_is_used_in_the_code():
    for e in REGISTRY:
        assert urlsplit(e.url).hostname == e.expected_host or e.expected_host.startswith("*.")
        assert e.url_setting is not None or e.expected_host in hosts_found_in_python_literals(APP_DIR) or e.expected_host.startswith("*.")

def test_names_are_unique_and_lowercase_snake():
    ...
def test_config_driven_addresses_follow_the_setting(monkeypatch):
    monkeypatch.setattr(settings, "nse_filings_base_url", "https://www.nseindia.example")
    assert resolved_url(entry_for("nse_filings_list")).startswith("https://www.nseindia.example")

def test_user_facing_pages_are_daily_and_marked():
    assert entry_for("cams_request_page").users_sent_here and entry_for("cams_request_page").cadence == "daily"

def test_fund_house_sites_are_weekly():
    assert all(e.cadence == "weekly" for e in REGISTRY if e.used_by.startswith("factsheets") or e.used_by.startswith("disclosures"))

def test_ignored_hosts_each_carry_a_reason():
    assert all(len(reason) > 10 for reason in IGNORED_HOSTS.values())

def test_fingerprint_changes_when_expected_fields_change():
    ...
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/source_watch/test_registry.py -v` → `ModuleNotFoundError: ...registry`.
- [ ] **Step 3: Implement.** Build the entries from the live code, not memory: run `grep -rhoE "https?://[A-Za-z0-9.-]+" backend/app --include=*.py | sort -u` and give each non-ignored host an entry (the 1 Dec count is about 84 hosts: NSE 4, AMFI 2, mfapi, niftyindices, Yahoo, Screener, GDELT, web.archive.org and about 60 fund-house sites; plus `camsonline.com` from `cams_portal.py:18` as `cams_request_page`, and the KFintech and CAMS SOA pages of item 05 as two entries with `users_sent_here=True` once their URLs are fixed by plan P2-b2: until then they are listed in the handoff as "added by P2-b2" and the registry test is the guard). `IGNORED_HOSTS` holds `localhost`, `127.0.0.1`, XML namespace hosts, and `fonts.googleapis.com` (loaded by the reader's mail client, not by the backend), each with a one-line reason. `json_keys` is filled for the JSON APIs (NSE filings list, mfapi, NSE indices) from the keys the parsers read. `kind` and `expected_status` come from one manual `curl -s -o /dev/null -w "%{http_code} %{content_type}"` pass the worker runs where it can; where it cannot, it uses `HTML` / 200 and flags the entry `# unverified` in the handoff for Claude to check from the VM.
- [ ] **Step 4: Run, expect PASS** (same command).
- [ ] **Step 5: Commit:** `registry.py`, `test_registry.py`.

---

### Task 6: Settings and flags (Codex-BE)

**Files:**
- Create: `backend/app/models/app_settings.py`, `backend/app/services/settings.py`, `backend/alembic/versions/p1_0a_settings_flags.py` (unnumbered, see Migration list).
- Test: `backend/tests/services/test_settings.py`.

**Interfaces:**
- Produces (names fixed by the contracts file):

```python
class AppSetting(Base):   # table app_settings
    id: int (pk); key: str(100, index); value: JSON; effective_from: date; set_by: str | None
    approved_by: str | None; reason: str | None; created_at: datetime(tz)
class FeatureFlag(Base):  # table feature_flags, unique (key, environment)
    id: int (pk); key: str(100); environment: str(32); on: bool; allow_list: JSON (list[str] of account ids)
    set_by: str | None; approved_by: str | None; at: datetime(tz)

def get_setting(db: Session, key: str, default: T, *, on: date | None = None) -> T: ...
def flag_enabled(db: Session, key: str, *, account_id: uuid.UUID | None = None) -> bool: ...
def clear_settings_cache() -> None: ...                  # tests and the Admin writers call it
KNOWN_SETTING_KEYS: dict[str, tuple[Any, str]]            # key -> (default, unit); the contracts' list, for Admin to show
KNOWN_FLAG_KEYS: tuple[str, ...] = ("mfcentral", "vault_forwarding", "scenario_hypotheticals")
```

Rules (decided here from the spec lines; none contradicts the contracts file): newest `effective_from <= on` wins, ties broken by the higher `id`; `on` defaults to today in IST; the value is returned as `type(default)` (`Decimal` from its string form, `int`, `bool`, `str`, `date` from ISO text, `list`/`dict` as stored); a stored value that cannot become that type returns `default` and logs `SETTING_BAD_VALUE key=<key>` (never the value); a missing key returns `default`; a missing flag is `False`. Flag semantics: **`on` turns the flag on for everyone; `allow_list` turns it on for the listed account ids even when `on` is false** (trial on production by a few accounts; the kill switch is `on=false` with an empty list). The flag row read is the one whose `environment == settings.environment`. Readers cache per `(key, on)` for 60 seconds on a monotonic clock injected in tests (`_clock`), and the cache never survives longer than 60 s.

- [ ] **Step 1: Write the failing tests:**

```python
def test_missing_key_returns_default(db_session): assert get_setting(db_session, "freshness.amber_days", 30) == 30
def test_newest_effective_from_on_or_before_wins(db_session):
    add(db_session, "freshness.amber_days", 28, date(2026,1,1)); add(db_session, "freshness.amber_days", 25, date(2026,6,1))
    assert get_setting(db_session, "freshness.amber_days", 30, on=date(2026,7,1)) == 25
    assert get_setting(db_session, "freshness.amber_days", 30, on=date(2026,3,1)) == 28
def test_future_dated_row_is_not_used_early(db_session): ...   # effective_from tomorrow -> default
def test_tie_on_effective_from_takes_the_later_row(db_session): ...
def test_decimal_default_returns_decimal_not_float(db_session):
    add(db_session, "xray.change_pct", "0.25", date(2026,1,1)); v = get_setting(db_session, "xray.change_pct", Decimal("0.25"))
    assert v == Decimal("0.25") and isinstance(v, Decimal)
def test_bad_value_falls_back_and_logs_without_the_value(db_session, caplog): ...
def test_cache_expires_after_60_seconds(db_session, monkeypatch): ...   # change row, still old at 59 s, new at 61 s
def test_cache_is_per_on_date(db_session): ...
def test_flag_missing_is_false(db_session): assert flag_enabled(db_session, "mfcentral") is False
def test_flag_on_is_true_for_everyone(db_session): ...
def test_flag_allow_list_limits_reach(db_session):
    set_flag(db_session, "mfcentral", on=False, allow_list=[str(RAHUL_ACCT)])
    assert flag_enabled(db_session, "mfcentral", account_id=RAHUL_ACCT) is True
    assert flag_enabled(db_session, "mfcentral", account_id=PRIYA_ACCT) is False
    assert flag_enabled(db_session, "mfcentral") is False
def test_flag_row_of_another_environment_is_ignored(db_session, monkeypatch): ...
def test_known_keys_match_the_contracts_file():
    assert KNOWN_SETTING_KEYS["freshness.red_days"][0] == 35 and KNOWN_SETTING_KEYS["notify.quiet_from"][0] == "21:00"
    assert KNOWN_SETTING_KEYS["vault.upload_max_mb"][0] == 10 and KNOWN_SETTING_KEYS["overview.small_holding_pct"][0] == 2
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/test_settings.py -v` → `ModuleNotFoundError: app.services.settings`.
- [ ] **Step 3: Implement** the models, the migration (two `create_table` calls, index on `app_settings(key, effective_from)`), and the readers. `KNOWN_SETTING_KEYS` holds exactly the contracts' list with units; `mfc.quota.*` keys are P1-0b's and are not listed here. Seed no rows: every default lives in the call site, and Admin (P1-ad-1) shows `KNOWN_SETTING_KEYS` beside stored rows.
- [ ] **Step 4: Run, expect PASS** (same command).
- [ ] **Step 5: Commit:** `backend/app/models/app_settings.py backend/app/services/settings.py backend/alembic/versions/p1_0a_settings_flags.py backend/tests/services/test_settings.py`.

---

### Task 7: N2 layer 3b, probe, `source_checks`, repeat rule, emails, job (Codex-BE)

**Files:**
- Create: `backend/app/models/source_checks.py`, `source_watch/check.py`, `state.py`, `mail.py`, `backend/scripts/jobs/check_sources_daily.py`, `backend/alembic/versions/p1_0a_source_checks.py`.
- Test: `tests/services/source_watch/test_check.py`, `test_state.py`, `tests/scripts/test_check_sources_daily.py`.

**Interfaces:**
- Consumes: `REGISTRY`, `SourceEntry`, `fingerprint` (Task 5); `get_setting` is not used here.
- Produces:

```python
class SourceCheck(Base):  # table source_checks
    id: int; source_name: str(100, unique); state: str  # "ok" | "changed"
    reason: str | None            # moved_to:<host> | status_<code> | kind_changed:<kind> | keys_missing:<a,b> | unreachable
    last_status: int | None; last_host: str | None; last_kind: str | None
    failures_in_a_row: int; first_seen_at: datetime | None; last_checked_at: datetime
    last_ok_at: datetime | None; last_emailed_at: datetime | None; reminder_sent_on: date | None
    registry_fingerprint: str(64)

@dataclass(frozen=True)
class ProbeResult: status: int | None; host: str | None; kind: SourceKind | None; missing_keys: tuple[str, ...]; error: str | None
async def probe(entry: SourceEntry, client: httpx.AsyncClient) -> ProbeResult: ...   # GET, follow_redirects=False, reads at most 64 KB
def diff(entry: SourceEntry, result: ProbeResult) -> str | None: ...                  # None = unchanged, else the reason string
def apply_results(db: Session, results: Mapping[str, ProbeResult], *, now: datetime, entries=REGISTRY) -> CheckOutcome: ...
@dataclass(frozen=True)
class CheckOutcome: new_changes: list[ChangeLine]; resolved: list[ChangeLine]; reminders: list[ChangeLine]; unchanged: int
async def run_source_check(db: Session, *, now: datetime, client=None, sender=None, entries=REGISTRY) -> CheckOutcome: ...
def build_email(outcome: CheckOutcome, *, now: datetime) -> tuple[str, str] | None: ...   # (subject, body); None when nothing to say
```

Rules: due entries are `daily` on every run and `weekly` entries only on Sunday IST (`now` in IST). The probe never follows redirects and sends the same polite headers as the clients, one request at a time, at least 1 s apart per host. `diff`: unchanged when status equals `expected_status`, host equals `expected_host` (a 3xx's `Location` host counts as the host answered; reason `moved_to:<host>`), the kind equals `kind` (from `Content-Type` and the first bytes: `%PDF`, `PK\x03\x04`, `{`/`[`, `<!doctype`/`<html`), and every `json_keys` field is present. Transport errors (timeout, connection) become `unreachable` and only count as a change on the **second consecutive check** (`failures_in_a_row >= 2`), so one network blip is not an email; status, host, kind and key changes are emailed at once. State machine in `apply_results`: ok to changed, email once (`new_changes`); changed with the same reason, nothing (appears in the Monday reminder: on Monday IST, one aggregated `reminders` list, at most once per source per Monday, tracked by `reminder_sent_on`); changed with a different reason, a new change email; changed to ok, one `resolved` entry; a changed `registry_fingerprint` (the registry was edited) re-baselines silently, and if the source was `changed` and now matches the new expectation it is `resolved`. The email follows the spec sample (numbered items with "Used by:", "Users sent here: yes/no", "What to do:"; closing line `<n> other sources unchanged. Next check: tomorrow 05:15 IST.`). It is sent to `OPS_ALERT_EMAIL` through the direct SES sender (`SesEmailProvider`) with subject `ATTENTION: <n> outside sources changed (source check, <d Mon yyyy>)`; a run with nothing new, nothing resolved and no Monday reminders sends nothing. The job prints `SOURCE_CHECK_ALERT ...` lines for every new change (so layer 2 also catches a failed send), exits 0, and exits 1 only on an unexpected exception. `source_check_enabled=False` exits 0 doing nothing.

- [ ] **Step 1: Write the failing tests** (httpx `MockTransport`; a fake sender recording emails; `db_session`):

```python
def test_probe_does_not_follow_redirects_and_reports_the_new_host():
    r = run(probe(entry_nse, client_answering(301, location="https://www.nseindia.in/x")))
    assert (r.status, r.host) == (301, "www.nseindia.in") and diff(entry_nse, r) == "moved_to:www.nseindia.in"

def test_unchanged_source_is_none(): assert diff(entry_nse, ProbeResult(200, "www.nseindia.com", SourceKind.JSON, (), None)) is None
def test_404_is_a_status_change(): assert diff(e, ProbeResult(404, e.expected_host, SourceKind.HTML, (), None)) == "status_404"
def test_known_blocked_source_with_its_steady_403_is_unchanged(): ...   # expected_status=403
def test_html_where_json_was_expected_is_kind_changed(): ...
def test_json_key_missing_is_keys_missing(): ...
def test_one_timeout_is_not_a_change_two_in_a_row_is(db_session): ...
def test_changed_source_emails_once_then_resolved(db_session):
    o1 = apply_results(db_session, {"nse_filings_list": moved}, now=D1)         # new_changes == 1
    o2 = apply_results(db_session, {"nse_filings_list": moved}, now=D1+1day)    # nothing new
    o3 = apply_results(db_session, {"nse_filings_list": ok},    now=D1+2days)   # resolved == 1
    assert (len(o1.new_changes), len(o2.new_changes), len(o2.reminders), len(o3.resolved)) == (1, 0, 0, 1)
def test_monday_reminder_lists_still_changed_sources_once(db_session): ...   # Monday run -> 1 reminder; second Monday run same day -> 0
def test_a_different_reason_is_emailed_again(db_session): ...
def test_registry_edit_rebaselines_without_an_email(db_session): ...
def test_weekly_sources_are_probed_only_on_sunday(db_session): ...          # run_source_check with Wednesday now: none of the weekly entries probed
def test_email_matches_the_spec_sample_shape(): ...                           # subject, "Used by:", "Users sent here:", "What to do:", "other sources unchanged"
def test_nothing_changed_sends_nothing(db_session): ...
def test_job_prints_alert_lines_and_exits_zero_on_changes(db_session, capsys): ...
def test_email_holds_hosts_and_names_only_no_query_strings(): ...
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/source_watch tests/scripts/test_check_sources_daily.py -v` → `ModuleNotFoundError: app.services.source_watch.check`.
- [ ] **Step 3: Implement** as specified. Migration `p1_0a_source_checks` creates `source_checks` only.
- [ ] **Step 4: Run, expect PASS** (same command; async tests are written, tried once and reported BLOCKED if the sandbox cannot run them, then Claude runs them in Task 14).
- [ ] **Step 5: Commit:** the model, three modules, job, migration, three test files.

---

### Task 8: NT tables, kind catalogue, migration (Codex-BE)

**Files:**
- Create: `backend/app/models/notifications.py`, `backend/app/services/notifications/__init__.py`, `kinds.py`, `backend/alembic/versions/p1_0a_notifications.py`.
- Test: `backend/tests/services/notifications/test_kinds.py`.

**Interfaces — Produces:**

```python
class NotificationKind(Base):      # notification_kinds
    key: str (pk); label: str; channels: JSON (subset of ["in_app","email"]); default_on: JSON ({"in_app": bool, "email": bool})
    can_turn_off: bool; email_mode: str           # "immediate" | "digest" | "weekly_capped" | "none"
    template_key: str; sort_order: int
class Notification(Base):          # notifications
    id: UUID pk; account_id: UUID (fk users.id, index); kind: str (fk notification_kinds.key); title: str; body: str
    link: str | None; facts: JSON; dedupe_key: str; show_in_app: bool; created_at; read_at: datetime | None
    # UNIQUE (account_id, dedupe_key)
class NotificationDelivery(Base):  # notification_deliveries
    id: UUID pk; notification_id: UUID | None (fk, nullable: a pre-account OTP has none); account_id: UUID | None
    kind: str; channel: str; status: str  # pending|held_for_digest|sending|sent|delivered|bounced|complaint|suppressed|skipped|failed
    attempts: int; next_attempt_at: datetime | None; send_after: datetime | None; provider_id: str | None
    sent_at: datetime | None; error: str | None; to_hash: str | None; to_masked: str | None; dedupe_key: str; created_at
class NotificationPreference(Base):# notification_preferences; UNIQUE (account_id, kind, channel, member_id)
    id; account_id: UUID; kind: str; channel: str; on: bool; member_id: UUID | None; snooze_until: datetime | None
class EmailSuppression(Base):      # email_suppressions (shared with Admin, plan P1-ad-2)
    id; address_hash: str(64, unique); address_masked: str; reason: str   # "hard_bounce"|"complaint"|"manual"
    first_seen_at: datetime; source_provider_id: str | None
KIND_SEED: tuple[KindDef, ...]     # the 13 kind keys of the contracts file, in the spec table's order
```

`KIND_SEED` encodes the spec table: `monthly_reminder` (in app yes, email `digest`... see rules: the 10th email itself is the monthly email, so mode `immediate` on its own day but subject to weekly cap exemption: the reminder is the monthly email), `statement_imported` (email only when the user left; mode `immediate`, default email on), `import_needs_you` (in app and email, `can_turn_off` false), `cas_forwarded` (in app and email, cannot turn off), `registrar_request_update` (both, can turn off), `report_ready` (email only if the user left), `journal_review_due` (both), `folio_health_change` (in app; email `digest`), `tax_lot_turning_long_term` (in app; email off by default), `xray_changes` (in app; email `digest`), `vault_storage_full` (in app and email once, cannot turn off), `product_notice` (in app only, banner; no turn off), `security_account` (email `immediate`, required, never off, no in-app). "Only if you left the page" is a fact the caller passes (`facts["user_left"]`); the rule is in Task 9.

- [ ] **Step 1: Write the failing tests:**

```python
def test_seed_has_exactly_the_13_contract_keys():
    assert [k.key for k in KIND_SEED] == ["monthly_reminder","statement_imported","import_needs_you","cas_forwarded","registrar_request_update","report_ready","journal_review_due","folio_health_change","tax_lot_turning_long_term","xray_changes","vault_storage_full","product_notice","security_account"]
def test_security_account_is_required_email_only():
    k = kind("security_account"); assert not k.can_turn_off and k.channels == ["email"] and k.email_mode == "immediate"
def test_required_kinds_are_exactly_the_ones_the_spec_marks_not_turn_off():
    assert {k.key for k in KIND_SEED if not k.can_turn_off} == {"import_needs_you","cas_forwarded","vault_storage_full","product_notice","security_account"}
def test_tax_lot_email_is_off_by_default(): assert kind("tax_lot_turning_long_term").default_on["email"] is False
def test_every_kind_has_a_template_key_present_in_templates():   # imports templates.DEFAULT_TEMPLATES (Task 10); skipped until then via importorskip
def test_dedupe_is_unique_per_account(db_session): ...           # same (account, dedupe_key) twice -> IntegrityError
def test_seed_rows_are_inserted_by_the_migration(tmp_path, monkeypatch): ...   # alembic upgrade on SQLite, select 13 rows
def test_notification_rows_carry_no_amount_or_fund_name_columns(): ...         # facts JSON only; asserts no column named amount/fund
```

- [ ] **Step 2: Run, expect FAIL:** `pytest tests/services/notifications/test_kinds.py -v` → `ModuleNotFoundError`.
- [ ] **Step 3: Implement** models and migration (create the five tables, insert the 13 `notification_kinds` rows with `op.bulk_insert`; downgrade drops the tables). Deletion cascade comes in Task 13.
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit:** `backend/app/models/notifications.py backend/app/services/notifications/__init__.py backend/app/services/notifications/kinds.py backend/alembic/versions/p1_0a_notifications.py backend/tests/services/notifications/test_kinds.py`.

---

### Task 9: `notify` and the rules (Codex-BE)

**Files:**
- Create: `backend/app/services/notifications/service.py`, `rules.py`.
- Test: `backend/tests/services/notifications/test_service.py`, `test_rules.py`.

**Interfaces:**
- Consumes: models and `KIND_SEED` (Task 8), `get_setting` (Task 6).
- Produces:

```python
def notify(db: Session, *, account_id: uuid.UUID, kind: str, facts: Mapping[str, Any], dedupe_key: str,
           now: datetime | None = None) -> Notification | None: ...          # contract signature, account type uuid
def register_relevance_check(kind: str, fn: Callable[[Session, Notification], bool]) -> None: ...
def relevance_ok(db: Session, notification: Notification) -> bool: ...      # True when no check registered
class UnknownKind(LookupError): ...
@dataclass(frozen=True)
class Plan: show_in_app: bool; email: Literal["off","immediate","digest","held","later"]; send_after: datetime | None
def plan_delivery(db: Session, *, account_id: uuid.UUID, kind: KindDef, facts: Mapping[str, Any], now: datetime) -> Plan | None: ...
def is_quiet(now: datetime, *, quiet_from: str, quiet_until: str) -> bool: ...   # IST, window crosses midnight
def next_quiet_end(now: datetime, *, quiet_until: str) -> datetime: ...
```

`notify` writes at most one `notifications` row (title and body from `render_inapp(kind, facts)`, link from `facts["link"]` which must start with `/`; any other link is replaced by `/`), and one `notification_deliveries` row per email delivery with the status the plan decides. It never sends. It returns `None` when the dedupe key already exists for the account (existing row untouched), when the kind is snoozed for the account (non-required only), or when both channels are off for it. An unknown kind raises `UnknownKind` (a programming error, loud).

`plan_delivery` rules, in this order, all values from `get_setting`:
1. In-app: shown when `in_app` is in the kind's channels and the account's preference (member-scoped preference first, then the account row, then `default_on`) is on; required kinds ignore preferences.
2. Email: needs `email` in the channels and the preference on (required: always). `facts["user_left"]` false and kind in {`statement_imported`, `report_ready`} means no email (the user saw it on screen).
3. Snooze: any `notification_preferences` row (kind `"*"`, channel `"*"`) with `snooze_until > now` returns `None` for a non-required kind.
4. Email mode: `immediate` sends; `digest` creates the delivery with status `held_for_digest` (joins the monthly email); `weekly_capped` becomes `held_for_digest` when this account already has `reminders.weekly_cap` (1) non-required emails in `pending`, `sending`, `sent` or `delivered` in the last 7 days.
5. Quiet hours: a non-required immediate email inside 21:00 to 08:00 IST gets `send_after` = the next 08:00 IST (required kinds are never delayed).
6. Weekly cap does not apply to `monthly_reminder` (it is the monthly email) nor to required kinds.
Both-ways-in: the facts carry `source` in `{"cas","mfcentral","mixed"}` for `statement_imported` and `import_needs_you`; the rules and the in-app text never branch on it, and the tests prove that.

- [ ] **Step 1: Write the failing tests:**

```python
def test_notify_writes_one_row_and_never_sends(db_session, spy_provider):
    n = notify(db_session, account_id=SHARMA, kind="report_ready", facts={"user_left": True, "link": "/mutual-funds/vault"}, dedupe_key="r1")
    assert n is not None and spy_provider.sent == [] and delivery_count(db_session, "r1") == 1
def test_same_dedupe_key_never_sends_twice(db_session):
    assert notify(...dedupe_key="k") is not None; assert notify(...dedupe_key="k") is None; assert delivery_count(db_session, "k") == 1
def test_dedupe_is_per_account(db_session): ...                         # same key, another account -> row written
def test_unknown_kind_raises(db_session): with pytest.raises(UnknownKind): notify(..., kind="nope", ...)
def test_switched_off_kind_returns_none_and_writes_nothing(db_session): ...      # preference on=False for both channels
def test_required_kind_ignores_preferences_and_snooze(db_session): ...           # security_account with snooze and off prefs still delivers
def test_snoozed_account_gets_none_for_optional_kinds(db_session): ...
def test_in_app_off_but_email_on_still_writes_a_hidden_row(db_session): ...      # show_in_app False, one delivery
def test_member_scoped_preference_overrides_account_row(db_session): ...         # "Remind me about Asha" off, Priya on
def test_user_who_stayed_gets_no_statement_imported_email(db_session): ...       # user_left False -> no delivery, in-app row yes
def test_weekly_cap_holds_the_second_optional_email(db_session): ...             # first sent, second status held_for_digest
def test_weekly_cap_does_not_apply_to_required_or_monthly_reminder(db_session): ...
def test_cap_window_is_seven_days(db_session): ...
@pytest.mark.parametrize("hhmm,expected", [("20:59", False), ("21:00", True), ("07:59", True), ("08:00", False)])
def test_is_quiet_boundaries_ist(hhmm, expected): ...
def test_quiet_hours_queue_to_next_0800_ist_but_not_required(db_session): ...
def test_quiet_window_reads_settings(db_session): ...                             # app_settings notify.quiet_from changed to "22:00"
def test_link_must_be_an_in_app_path(db_session): ...                             # "https://evil.example" -> "/"
def test_title_and_body_hold_no_amounts_or_fund_names(db_session): ...           # facts with fund_name / amount keys are ignored by render_inapp
@pytest.mark.parametrize("source", ["cas", "mfcentral", "mixed"])
def test_statement_imported_reads_the_same_for_every_source(db_session, source): ...
def test_relevance_check_hides_nothing_at_notify_time(db_session): ...           # registered check is consulted by the outbox only (Task 10)
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/notifications/test_service.py tests/services/notifications/test_rules.py -v` → `ImportError: cannot import name 'notify'`.
- [ ] **Step 3: Implement.** `notify` does not commit (the caller's transaction owns it; a failed outer transaction removes the notification too). The dedupe check is `SELECT` plus the unique index as the backstop (an `IntegrityError` from a race returns `None`). Quiet-hour arithmetic uses `zoneinfo.ZoneInfo("Asia/Kolkata")`; times are stored UTC.
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit:** `service.py rules.py test_service.py test_rules.py` (explicit paths).

---

### Task 10: Templates, SES headers, outbox worker, job (Codex-BE)

**Files:**
- Create: `backend/app/services/notifications/templates.py`, `outbox.py`, `backend/scripts/jobs/send_notifications.py`.
- Modify: `backend/app/services/auth/email_provider.py`.
- Test: `tests/services/notifications/test_templates.py`, `test_outbox.py`, `tests/services/auth/test_email_provider_headers.py`.

**Interfaces:**
- Produces:

```python
# email_provider.py (both providers; EmailProvider Protocol gains the method)
def send_with_headers(self, to: str, subject: str, body: str, html_body: str | None = None, *,
                      headers: Mapping[str, str] | None = None) -> str: ...    # returns the provider message id; Stub returns "stub-<n>"
# SesEmailProvider uses boto3 client "sesv2" send_email(Content={"Simple": {"Subject","Body","Headers":[{"Name","Value"}]}}) so List-Unsubscribe can be sent.
# The existing send_email keeps its signature and behaviour (used by Task 11 only through send_required_now).

@dataclass(frozen=True) class RenderedEmail: subject: str; text: str; html: str
def render_email(kind: str, facts: Mapping[str, Any], *, unsubscribe_url: str | None, manage_url: str) -> RenderedEmail: ...
def render_inapp(kind: str, facts: Mapping[str, Any]) -> tuple[str, str]: ...    # (title, body)
DEFAULT_TEMPLATES: dict[str, EmailTemplate]       # one per kind with an email channel
def template_source(kind: str) -> EmailTemplate: ...   # the seam P1-ad-1/ad-2 replaces to read content_versions; today returns DEFAULT_TEMPLATES[kind]

def run_outbox(db: Session, *, now: datetime | None = None, provider: EmailProvider | None = None, batch: int = 100) -> OutboxResult: ...
@dataclass(frozen=True) class OutboxResult: sent: int; retried: int; failed: int; skipped: int; suppressed: int; deferred: int
BACKOFF_MINUTES: tuple[int, ...] = (5, 30, 120)    # the 3 tries
```

Template rules: plain, mobile-friendly HTML plus a text part; a single column, system font stack; every link is `settings.frontend_base_url + path` (the app signs the user in first if needed); **no tracking pixel and no image beyond none**; text names members and dates only (facts keys `member_names`, `dates`, `count`); non-required kinds carry a footer with "Manage notifications" (`/profile/settings/notifications`) and the unsubscribe link; required kinds carry no unsubscribe. `render_email` raises `TemplateFactsError` for a missing required fact (tests pin this).

Outbox rules: pick `pending` deliveries with `(send_after is null or send_after <= now)` and `(next_attempt_at is null or next_attempt_at <= now)`, oldest first. For each: load its notification; call `relevance_ok` (skip with status `skipped`, error `no_longer_relevant` when false); resolve the recipient from the account's `users.email` (Head of Family; an account without an email is `skipped`, error `no_address`); non-required kinds: if `email_suppressions` has the address hash then `suppressed`, nothing sent; build the unsubscribe URL and the headers `List-Unsubscribe: <https://.../notifications/unsubscribe/<token>>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` for non-required kinds; send through `provider.send_with_headers`; on success set `sent`, `provider_id`, `sent_at`, `attempts+1`; on `EmailSendError` or any exception set `attempts+1`, `next_attempt_at = now + BACKOFF_MINUTES[attempts-1]` and keep `pending`, and after the third failure set `failed` with the error class name (never the message text, which can hold the address). Idempotent: a delivery already `sent` or `delivered` is never picked up; two concurrent workers cannot send one delivery twice (`UPDATE ... SET status='sending' WHERE id=? AND status='pending'` claims it; zero rows updated means skip). A `sending` row older than 15 minutes is returned to `pending` at the start of a run (a crashed worker).

- [ ] **Step 1: Write the failing tests:**

```python
def test_no_tracking_pixel_and_no_remote_images_in_any_default_template():
    for kind, t in DEFAULT_TEMPLATES.items():
        out = render_email(kind, sample_facts(kind), unsubscribe_url="https://app.example/u/x", manage_url="https://app.example/m")
        assert "<img" not in out.html and "pixel" not in out.html.lower()
def test_every_link_is_an_app_link(): ...                                # all hrefs start with settings.frontend_base_url
def test_non_required_email_has_unsubscribe_and_manage_links_required_has_neither(): ...
def test_emails_name_members_and_dates_but_never_amounts_or_fund_names():
    out = render_email("monthly_reminder", {"member_names": ["Asha"], "dates": ["10 Dec 2026"], "amount": "1,00,000", "fund_name": "Alpha Equity"}, ...)
    assert "Asha" in out.text and "1,00,000" not in out.html and "Alpha" not in out.html
def test_missing_required_fact_raises(): ...
def test_text_part_exists_and_matches_the_subject_topic(): ...
def test_provider_sends_list_unsubscribe_headers_through_sesv2(botocore_stubber): ...   # Stubber on sesv2 send_email: params hold both headers; returns MessageId
def test_stub_provider_returns_an_id_and_sends_nothing(): ...
def test_send_email_old_signature_is_unchanged(): ...                    # SES v1 call params identical to before (regression)

def test_outbox_sends_pending_records_provider_id_and_commits_status(db_session, fake_provider): ...
def test_outbox_retries_with_backoff_then_fails_after_three(db_session, flaky_provider):
    # tries at t0, t0+5m, t0+35m ; third failure -> failed, attempts == 3 ; a fourth run sends nothing
def test_outbox_never_sends_a_sent_delivery_again(db_session, fake_provider): ...
def test_two_workers_cannot_claim_one_delivery(db_session): ...           # second claim updates 0 rows
def test_stale_sending_rows_are_released(db_session): ...
def test_outbox_respects_send_after_and_next_attempt_at(db_session): ...
def test_outbox_skips_when_the_relevance_check_says_no(db_session): ...   # member became up to date -> skipped, nothing sent
def test_outbox_skips_account_without_email(db_session): ...
def test_outbox_suppressed_address_gets_nothing_for_optional_kinds_only(db_session): ...
def test_held_for_digest_is_never_picked_up(db_session): ...
def test_error_column_holds_a_class_name_never_the_address(db_session, raising_provider): ...
def test_job_script_exits_zero_and_prints_one_summary_line(db_session, capsys): ...   # "NOTIFICATION_OUTBOX sent=.. retried=.. failed=.."; prints NOTIFICATION_ALERT when failed > 0 (layer 2 mails it)
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/notifications/test_templates.py tests/services/notifications/test_outbox.py tests/services/auth/test_email_provider_headers.py -v` → `ModuleNotFoundError`.
- [ ] **Step 3: Implement.** Default templates live in code (a dict per kind: subject, headline, lines, link path); the Admin Content module (P1-ad-2) edits versions later through `template_source`. Copy for the 13 kinds is **new text not in any mockup**: Claude lists the sentences for the owner at the P1-b packet step (the spec gives topics, not wording); this plan fixes only the rules above. The job script `send_notifications.py` calls `run_outbox` once and exits 0.
- [ ] **Step 4: Run, expect PASS.**
- [ ] **Step 5: Commit:** templates, outbox, job, provider change, three test files.

---

### Task 11: `send_required_now` and today's emails moved onto the outbox (Codex-BE)

**Files:**
- Modify: `backend/app/services/notifications/service.py` (add), `backend/app/services/auth/otp.py` (about line 177), `head_change.py` (about 925 to 955 and 1558 to 1582), `contact_change_events.py` (about 160).
- Test: `tests/services/auth/test_required_emails.py`, plus the existing `tests/api/test_email_otp_routes.py`, `test_head_change_routes.py`, `test_contact_change_routes.py`, `test_guard_send_failure.py` stay green unchanged.

**Interfaces:**
- Produces:

```python
SECRET_FACT_KEYS: frozenset[str] = frozenset({"otp", "token", "url", "undo_url", "reverse_url", "code"})
def send_required_now(db: Session, *, kind: str, to: str, subject: str, text: str, html: str | None,
                      dedupe_key: str, account_id: uuid.UUID | None = None,
                      provider: EmailProvider | None = None) -> NotificationDelivery: ...
```

Behaviour: the caller still renders subject, text and html with its **existing** template functions (`email_templates.py`, unchanged: the wording of codes and notices is not touched in this release). `send_required_now` (1) writes a `notification_deliveries` row with `kind="security_account"`, `channel="email"`, `status="sending"`, `to_hash` (HMAC of the lower-cased address, using `pan_lookup_pepper` through the existing `hash_pan`-style helper `hash_identifier`, added to `import_/crypto.py` only if absent: reuse `crypto` primitives, do not add a second pepper), `to_masked` (`a***@d***.com`), the dedupe key, and **no subject, text, html, code, token or link** anywhere in the row; (2) sends immediately through `provider.send_with_headers` (no unsubscribe headers: required); (3) records `sent` and the provider id, or `failed` and the error class; (4) **re-raises `EmailSendError` exactly as today** so every caller keeps its current clean-error or log-and-continue behaviour. It never retries (the body holds a secret that is not stored). A dedupe key already `sent` is not sent again and returns the existing row (a double-submitted request cannot send two codes; the OTP caller passes `f"otp:{otp_request_id}"`). The delivery is committed in its own savepoint so a rolled-back outer transaction still leaves the audit of what was sent. Callers: `otp.py` passes `account_id=None` before the account exists; `head_change.py` and `contact_change_events.py` pass the account id of the family.

- [ ] **Step 1: Write the failing tests:**

```python
def test_otp_email_is_sent_once_and_recorded_without_the_code(db_session, spy_provider):
    request_email_otp(db_session, "rahul@example.test", ...)     # existing entry point
    row = only_delivery(db_session)
    assert spy_provider.sent[0].to == "rahul@example.test" and row.kind == "security_account" and row.status == "sent"
    dump = repr(row.__dict__) + str(row.error)
    assert spy_provider.last_code not in dump and "rahul@example.test" not in dump
def test_delivery_rows_never_hold_codes_or_links(db_session, spy_provider):
    for path in (otp_path, head_change_path, contact_change_path): path(db_session)
    for row in all_deliveries(db_session):
        assert all(secret not in repr(row.__dict__) for secret in spy_provider.secrets_seen)   # codes, undo and reverse tokens
def test_send_failure_still_raises_email_send_error_for_otp(db_session, failing_provider):
    with pytest.raises(EmailSendError): request_email_otp(...); assert only_delivery(db_session).status == "failed"
def test_head_change_failure_is_logged_not_raised_and_still_recorded(db_session, failing_provider, caplog): ...
def test_contact_change_notice_goes_through_the_outbox_table(db_session, spy_provider): ...
def test_double_submit_with_the_same_dedupe_key_sends_one_email(db_session, spy_provider): ...
def test_required_email_carries_no_unsubscribe_header(db_session, spy_provider): assert "List-Unsubscribe" not in spy_provider.sent[0].headers
def test_recipient_hash_is_stable_and_not_the_address(db_session): ...
def test_every_existing_direct_send_call_site_is_gone():          # source scan of otp.py, head_change.py, contact_change_events.py
    assert ".send_email(" not in source_of("otp.py", "head_change.py", "contact_change_events.py")
def test_existing_otp_head_change_and_contact_change_suites_still_pass(): ...   # run as the Step 4 command, not a test body
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/auth/test_required_emails.py -v` → `ImportError: cannot import name 'send_required_now'`.
- [ ] **Step 3: Implement.** Replace each direct `get_email_provider().send_email(...)` call with `send_required_now(...)` carrying the same `to`, subject, text, html; keep each caller's existing `try/except` shape. The OTP caller keeps its surrounding stub-versus-real branching (a stub provider still logs only "Stub email suppressed").
- [ ] **Step 4: Run, expect PASS:** `pytest tests/services/auth/test_required_emails.py tests/api/test_email_otp_routes.py tests/api/test_head_change_routes.py tests/api/test_contact_change_routes.py tests/api/test_guard_send_failure.py -q` (the four existing files must pass unchanged; any needed change to an existing assertion is reported, not made).
- [ ] **Step 5: Commit:** the four service files and the new test, explicit paths.

---

### Task 12: Tokens, preferences, API, unsubscribe (Codex-BE)

**Files:**
- Create: `backend/app/services/notifications/tokens.py`, `preferences.py`, `backend/app/api/notifications.py`.
- Test: `tests/services/notifications/test_tokens.py`, `tests/api/test_notifications_routes.py`.

**Interfaces:**
- Produces:

```python
def make_unsubscribe_token(account_id: uuid.UUID, kind: str) -> str: ...        # base64url(payload) + "." + HMAC-SHA256 hex, key = unsubscribe_secret
def read_unsubscribe_token(token: str) -> tuple[uuid.UUID, str] | None: ...      # constant-time compare; None on any defect
def unsubscribe_url(account_id: uuid.UUID, kind: str) -> str: ...                # settings.frontend_base_url's API twin: settings.export_api_origin + path, falling back to frontend_base_url

class NotificationOut(BaseModel): id: UUID; kind: str; title: str; body: str; link: str | None; read_at: datetime | None; created_at: datetime
class PreferenceItem(BaseModel): kind: str; channel: Literal["in_app","email"]; on: bool; member_id: UUID | None = None
class PreferencesOut(BaseModel): kinds: list[KindPref]; snooze_until: datetime | None; monthly_day: int   # read-only today, from reminders.day_of_month
class KindPref(BaseModel): kind: str; label: str; required: bool; in_app: ChannelPref | None; email: ChannelPref | None
class ChannelPref(BaseModel): on: bool; locked: bool
class PreferencesIn(BaseModel): items: list[PreferenceItem] = []; snooze_until: datetime | None | Literal["keep"] = "keep"

# api/notifications.py router (prefix "/notifications"), data user = get_data_user, db = get_db
GET  /notifications?unread=&kind=&limit=      -> list[NotificationOut]      # newest first, only show_in_app rows, only last 90 days, limit 1..200 default 50
GET  /notifications/unread-count               -> {"count": int}
POST /notifications/{id}/read                  -> 204   # idempotent; another account's id -> 404
POST /notifications/read-all                   -> {"updated": int}
GET  /notifications/preferences                -> PreferencesOut
PUT  /notifications/preferences                -> PreferencesOut         # required kinds: 422 when asked to turn off; unknown kind 422
GET  /notifications/unsubscribe/{token}        -> small HTML page, changes nothing, has a button that POSTs
POST /notifications/unsubscribe/{token}        -> 200 small HTML "You will not get <label> emails." Turns that kind's email preference off; RFC 8058 one-click target
POST /notifications/ses-feedback               -> Task 13
```

The `POST` on the unsubscribe path is an **additive route not in the contracts file** (flagged in the report): Gmail and Yahoo require the one-click header to point at a POST; a GET that changed state would be triggered by mail scanners that prefetch links. The HTML pages are server-rendered strings with no script and no external resource; their wording ("You will not get these emails any more.", "Unsubscribe", "Manage notifications") is new text for the owner to approve.

- [ ] **Step 1: Write the failing tests:**

```python
def test_token_round_trips_and_binds_account_and_kind(): ...
@pytest.mark.parametrize("bad", ["", "abc", "x.y", tampered_signature, tampered_payload, other_secret_signed])
def test_bad_tokens_return_none(bad): ...
def test_token_for_a_required_kind_is_refused_at_issue_time(): ...         # make_unsubscribe_token(acct, "security_account") raises ValueError
def test_get_unsubscribe_does_not_change_anything(client, db_session): ...  # preference rows identical after GET; page contains a form with method POST
def test_post_unsubscribe_turns_off_only_that_kinds_email(client, db_session): ...   # in-app stays on; other kinds untouched
def test_post_unsubscribe_needs_no_login_and_no_csrf_but_a_valid_token(client): ...
def test_post_unsubscribe_with_a_bad_token_is_404_and_changes_nothing(client, db_session): ...
def test_list_is_newest_first_and_only_own_visible_items(client, two_accounts): ...
def test_list_filters_unread_and_kind_and_hides_items_older_than_90_days(client, db_session): ...
def test_unread_count_matches_list(client, db_session): ...
def test_mark_read_is_idempotent_and_404_for_another_account(client, two_accounts): ...
def test_read_all_marks_only_the_callers_items(client, two_accounts): ...
def test_routes_need_a_signed_in_data_user_and_reconsent(client): ...     # 401 / 403 like other data routes
def test_preferences_show_required_kinds_locked_and_on(client): ...
def test_turning_off_a_required_kind_is_422(client): ...
def test_preference_put_is_idempotent_and_member_scoped_rows_are_separate(client, db_session): ...
def test_snooze_sets_and_clears(client, db_session): ...
def test_pause_until_is_stored_as_a_kind_star_channel_star_row(db_session): ...
def test_monthly_day_is_read_only_and_comes_from_settings(client, db_session): ...
def test_response_item_shape_is_exactly_the_contract(client): assert set(first.keys()) == {"id","kind","title","body","link","read_at","created_at"}
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/notifications/test_tokens.py tests/api/test_notifications_routes.py -v` → 404 on every route (router not mounted) / `ModuleNotFoundError`.
- [ ] **Step 3: Implement.** Routes are plain `def` where they do not await; no new auth dependency. The unsubscribe endpoints are unauthenticated by design (the signed token is the credential); they are rate-limited by the existing request guard pattern only if it applies without a login (otherwise not, and Claude notes it in review).
- [ ] **Step 4: Run, expect PASS** (async/TestClient tests: written, tried once, BLOCKED report if needed; Claude runs).
- [ ] **Step 5: Commit:** the four new source files and two test files.

---

### Task 13: SES feedback endpoint, suppression, 90-day purge, deletion cascade (Codex-BE)

**Files:**
- Create: `backend/app/services/notifications/feedback.py`, `cleanup.py`, `backend/scripts/jobs/purge_notifications.py`.
- Modify: `backend/app/api/notifications.py` (add the route), `backend/app/services/auth/account_deletion.py` (in `hard_delete_expired_accounts`, with the other per-user deletes).
- Test: `tests/services/notifications/test_feedback.py`, `test_cleanup.py`, plus route tests appended to `tests/api/test_notifications_routes.py`.

**Interfaces:**
- Produces:

```python
@dataclass(frozen=True) class FeedbackEvent: provider_id: str; kind: Literal["delivered","bounce","complaint"]; at: datetime; permanent: bool
def verify_sns_message(message: Mapping[str, Any], *, fetch_cert: Callable[[str], bytes] | None = None) -> None: ...   # raises SnsVerificationError
def apply_feedback(db: Session, message: Mapping[str, Any], *, now: datetime | None = None) -> list[FeedbackEvent]: ...
# apply_feedback is the function plan P1-ad-2 calls to fill email_events; it also updates deliveries and suppressions.
def purge_old(db: Session, *, now: datetime, days: int = 90) -> int: ...                 # deletes notifications older than 90 days and their deliveries; returns rows removed
def delete_for_user(db: Session, user_id: uuid.UUID) -> None: ...                         # notifications, deliveries, preferences of the account (deletion cascade)
def export_for_user(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]: ...         # data export rows: kind, title, body, link, created_at, read_at (no addresses)
# route: POST /notifications/ses-feedback  -> 200 {"ok": true}; 403 on a bad signature, an unknown topic, or a wrong message type
```

Verification (no new dependency, `cryptography` only): accept `Type` in `SubscriptionConfirmation`, `Notification`; require `TopicArn == settings.ses_feedback_topic_arn` (empty setting rejects everything); `SigningCertURL` must be `https`, host matching `^sns\.[a-z0-9-]+\.amazonaws\.com(\.cn)?$`, path ending `.pem`; fetch the certificate through an httpx client wearing the Task 3 hook (its host pattern is a registry entry, `sns_signing_cert`); build the canonical string per AWS (fields in order `Message, MessageId, Subject (only if present), Timestamp, TopicArn, Type` for Notification; `Message, MessageId, SubscribeURL, Timestamp, Token, TopicArn, Type` for confirmation; each as `Name\nValue\n`); verify `Signature` (base64) with SHA1 for `SignatureVersion` 1 and SHA256 for 2, PKCS1v15. A `SubscriptionConfirmation` is confirmed by a GET to `SubscribeURL` only when its host also matches the SNS pattern. Handling: an SES `Bounce` with `bounceType == "Permanent"` writes `email_suppressions(reason="hard_bounce")` for every bounced address (hash and mask only) and sets the matching delivery (by `provider_id` = SES `mail.messageId`) to `bounced`; a transient bounce changes nothing but is returned as an event; a `Complaint` suppresses with `reason="complaint"` and sets `complaint`; `Delivery` sets `delivered`. Unknown event types and unknown message ids are ignored with a log line (`SES_FEEDBACK_IGNORED`), never an error (SNS would retry forever). Suppression never touches required kinds (Task 10 rule).

- [ ] **Step 1: Write the failing tests** (tests sign messages with a locally generated RSA key and a self-signed certificate; `fetch_cert` is injected; no network):

```python
def test_valid_signed_notification_is_accepted(): ...
def test_tampered_message_is_rejected(): ...
def test_wrong_topic_is_rejected_and_empty_topic_setting_rejects_all(monkeypatch): ...
@pytest.mark.parametrize("url", ["http://sns.ap-south-1.amazonaws.com/c.pem","https://evil.example/c.pem","https://sns.ap-south-1.amazonaws.com.evil.example/c.pem","https://sns.ap-south-1.amazonaws.com/c.txt"])
def test_signing_cert_url_must_be_sns_https_pem(url): ...
def test_signature_version_2_uses_sha256(): ...
def test_subscription_confirmation_only_follows_an_sns_host(): ...
def test_hard_bounce_suppresses_and_sends_nothing_more(db_session, fake_provider):
    # deliver one email; feedback Permanent bounce for it; address now suppressed; the next optional notify's email -> status suppressed, provider not called
def test_complaint_suppresses_and_marks_the_delivery(db_session): ...
def test_transient_bounce_does_not_suppress(db_session): ...
def test_delivery_event_marks_delivered(db_session): ...
def test_unknown_message_id_is_ignored_not_an_error(db_session, caplog): ...
def test_suppression_stores_hash_and_mask_not_the_address(db_session): ...
def test_required_kind_still_attempts_a_suppressed_address(db_session, fake_provider): ...
def test_feedback_route_returns_403_without_a_valid_signature_and_200_with(client): ...
def test_purge_old_removes_items_older_than_90_days_and_keeps_89(db_session): ...
def test_delete_for_user_removes_every_row_of_the_account_only(db_session, two_accounts): ...
def test_account_deletion_cascade_calls_it(db_session): ...                   # hard_delete_expired_accounts leaves no notification rows
def test_export_rows_have_no_address_and_no_hash(db_session): ...
def test_purge_job_prints_the_count_and_exits_zero(db_session, capsys): ...
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/notifications/test_feedback.py tests/services/notifications/test_cleanup.py -v` → `ModuleNotFoundError`.
- [ ] **Step 3: Implement.** Add the registry entry `sns_signing_cert` (Task 5 file; one new line, the registry test then passes) so the new outside address is listed.
- [ ] **Step 4: Run, expect PASS**, then `pytest tests/test_p1_0a_migrations.py tests/api/test_account_deletion_routes.py -q`.
- [ ] **Step 5: Commit** explicit paths (feedback, cleanup, job, route, deletion change, tests, registry line).

---

### Task 14: Claude, run the blocked tests and review (Claude)

- [ ] **Step 1:** In the lane worktree run, in the backend venv: `pytest tests/services/source_watch tests/services/test_settings.py tests/services/notifications tests/api/test_notifications_routes.py tests/services/auth tests/scripts -q`, then the functional Postgres set for the new tables (`pytest tests/functional_postgres -q -k "notification or source_check or app_settings"` with `TEST_DATABASE_URL` set), and `sh deploy/leapswitch/tests/test-deploy.sh`.
- [ ] **Step 2:** G1 adversarial review of tasks 2 to 13 (owner-relayed `/codex:adversarial-review` or an independent Sonnet reviewer) with Review Focus 1 to 3 and 5 pasted into the brief. Fixes go test-first.
- [ ] **Step 3:** Confirm the existing OTP and sign-in suites pass untouched (Review Focus 3), and read one real outbox row in a throwaway database to confirm no secret appears.

---

### Task 15: Encrypted store with crypto-shredding (Codex-BE)

**Files:**
- Create: `backend/app/models/stored_objects.py`, `backend/app/services/stored_objects/__init__.py`, `envelope.py`, `store.py`, `backend/alembic/versions/p1_0a_stored_objects.py`.
- Modify: `backend/app/services/auth/account_deletion.py` (call `delete_all_for_user` before the user row is removed; the same function Task 13 touches, so this edit comes after Task 13's commit).
- Test: `tests/services/stored_objects/test_envelope.py`, `test_store.py`.

**Interfaces:**
- Consumes: `FileStorage` (`app/services/import_/file_storage.py`: `save(key, data) -> reference`, `read(reference)`, `delete(reference)`, the local/S3 default `default_file_storage`); `decode_key` (`import_/crypto.py`); settings from Task 1.
- Produces (contract names, `uuid.UUID` ids):

```python
class StoredObject(Base):   # table stored_objects
    id: UUID pk; owner_user_id: UUID (fk users.id, index); member_id: UUID | None (fk household_members.id)
    kind: str  # "vault_document" | "journal_attachment" | "report"
    name: str; mime: str; size_bytes: int; storage_ref: str | None; wrapped_key: bytes | None; key_version: int
    nonce: bytes; content_hmac: str(64); created_at: datetime; deleted_at: datetime | None
    # after delete: storage_ref, wrapped_key and nonce are NULL, deleted_at set; the row stays as a tombstone with name/mime/size cleared to "" / "" / 0

class ObjectNotFound(LookupError): ...      # wrong owner, unknown id and deleted all raise this (same type: no existence leak)

def put(db: Session, *, owner_user_id: uuid.UUID, data: bytes, name: str, mime: str,
        kind: Literal["vault_document","journal_attachment","report"], member_id: uuid.UUID | None = None,
        storage: FileStorage | None = None) -> StoredObject: ...
def read(db: Session, object_id: uuid.UUID, *, user_id: uuid.UUID, storage: FileStorage | None = None) -> bytes: ...
def delete(db: Session, object_id: uuid.UUID, *, user_id: uuid.UUID, storage: FileStorage | None = None) -> None: ...
def usage_bytes(db: Session, user_id: uuid.UUID, *, kinds: Sequence[str] | None = None) -> int: ...   # live (not deleted) plaintext size; kinds filters for the Vault meter's "Journal attachments"
def delete_all_for_user(db: Session, user_id: uuid.UUID, *, storage: FileStorage | None = None) -> int: ...
def find_duplicate(db: Session, *, owner_user_id: uuid.UUID, data: bytes) -> StoredObject | None: ...   # by content_hmac, same owner only
def rewrap_all(db: Session, *, batch: int = 500) -> int: ...      # moves every key wrapped under the previous master version to the current one; files untouched

# envelope.py
def new_file_key() -> bytes: ...                                    # os.urandom(32)
def aad_for(object_id: uuid.UUID, owner_user_id: uuid.UUID) -> bytes: ...   # b"unifolio.store.v1|" + object_id + "|" + owner_user_id
def encrypt_blob(data: bytes, file_key: bytes, aad: bytes) -> tuple[bytes, bytes]: ...   # (nonce, ciphertext) AES-256-GCM
def decrypt_blob(nonce: bytes, ciphertext: bytes, file_key: bytes, aad: bytes) -> bytes: ...
def wrap_key(file_key: bytes, *, version: int, aad: bytes) -> bytes: ...    # AES-256-GCM under the master key of that version; nonce prefixed
def unwrap_key(wrapped: bytes, *, version: int, aad: bytes) -> bytes: ...
def master_key(version: int) -> bytes: ...                         # current or previous per settings; unknown version raises KeyVersionUnavailable
def content_hmac(data: bytes) -> str: ...                          # HMAC-SHA256 hex with vault_hmac_pepper
```

Rules: `put` generates the id first (the AAD needs it), encrypts in memory, saves the ciphertext to storage under `stored/<owner_user_id>/<object_id>` (never a name derived from the file name), wraps the file key with the **current** master version, writes the row, returns it; the plaintext never touches disk or a log. `read` checks the owner first (`ObjectNotFound` otherwise), unwraps with the row's `key_version`, decrypts with the AAD, returns bytes; the caller streams them with `no-store` caching (P2-b2). `delete` removes the stored file, then nulls the wrapped key and nonce and sets `deleted_at` in one transaction; a repeat delete is a no-op; an object that is already deleted reads as `ObjectNotFound`. No method ever returns or logs the wrapped key, the file key or the master key. `name` is stored as given, but `put` rejects a name containing a 10-digit-letter PAN pattern (`[A-Z]{5}[0-9]{4}[A-Z]`, case-insensitive) with `ValueError("name looks like it contains a PAN")` so a PAN is never written into document metadata (spec: "PAN is never written into document metadata or logs"). Statement passwords (spec "Locked PDFs") are not stored here: P2-b2 stores them with `put`'s envelope helpers (`wrap`/`encrypt_blob`) in its own `statement_passwords` table; this plan only provides `encrypt_small(secret: bytes, *, aad: bytes) -> bytes` and `decrypt_small(...)` built on the same master key for that use (tested here).

Both ways in: not applicable (the store holds opaque files and knows nothing of imports); the handoff says so.

- [ ] **Step 1: Write the failing tests:**

```python
def test_round_trip_returns_the_same_bytes(db_session, storage): ...
def test_stored_bytes_are_ciphertext_not_plaintext(db_session, storage):
    obj = put(..., data=b"Rahul Sharma folio 123 units 10.5"); assert b"Rahul" not in storage.read(obj.storage_ref)
def test_every_object_gets_its_own_key(db_session, storage): ...            # two puts of the same bytes: different wrapped_key, nonce, ciphertext
def test_read_with_another_owner_is_refused(db_session, storage): with pytest.raises(ObjectNotFound): read(db_session, obj.id, user_id=PRIYA_FAMILY)
def test_aad_binds_object_and_owner(db_session, storage):
    # copy obj A's ciphertext + wrapped key onto obj B's row (a mixed-up-rows bug): read(B) raises (InvalidTag surfaces as ObjectNotFound or a StoreIntegrityError), never returns A's bytes
def test_delete_destroys_key_and_bytes(db_session, storage):
    saved_ref, saved_ct = obj.storage_ref, storage.read(obj.storage_ref)
    delete(db_session, obj.id, user_id=OWNER)
    row = db_session.get(StoredObject, obj.id)
    assert row.wrapped_key is None and row.nonce is None and row.storage_ref is None and row.deleted_at is not None
    with pytest.raises(FileNotFoundError): storage.read(saved_ref)
    with pytest.raises(ObjectNotFound): read(db_session, obj.id, user_id=OWNER)
    assert row.name == "" and row.size_bytes == 0                             # metadata cleared
def test_a_leaked_ciphertext_copy_is_unreadable_after_delete(db_session, storage):
    # keep the ciphertext; after delete there is no wrapped key anywhere in the database row; try every master key version: no plaintext
def test_double_delete_is_a_noop(db_session, storage): ...
def test_usage_bytes_counts_live_objects_only_and_filters_by_kind(db_session, storage): ...
def test_usage_is_per_user(db_session, storage, two_accounts): ...
def test_rotation_rewraps_keys_only(db_session, storage, monkeypatch):
    before_ct = storage.read(obj.storage_ref)
    set previous = v1 key, current = v2 key; n = rewrap_all(db_session)
    assert n == 1 and db_session.get(StoredObject, obj.id).key_version == 2 and storage.read(obj.storage_ref) == before_ct
    assert read(db_session, obj.id, user_id=OWNER) == original
def test_rotation_leaves_already_current_objects_alone_and_is_resumable(db_session, storage): ...
def test_missing_master_key_version_raises_key_version_unavailable_not_garbage(db_session, monkeypatch): ...
def test_wrong_master_key_cannot_unwrap(db_session, monkeypatch): ...
def test_duplicate_detection_uses_the_keyed_hash_same_owner_only(db_session, storage, two_accounts):
    assert find_duplicate(db_session, owner_user_id=A, data=b"x") is not None and find_duplicate(db_session, owner_user_id=B, data=b"x") is None
    assert obj.content_hmac != hashlib.sha256(b"x").hexdigest()               # not a plain hash
def test_hmac_changes_with_the_pepper(monkeypatch): ...
def test_name_with_a_pan_pattern_is_refused(db_session): with pytest.raises(ValueError): put(..., name="ABCDE1234F-statement.pdf")
def test_nothing_secret_is_logged(db_session, storage, caplog): ...            # caplog at DEBUG after put/read/delete: no key bytes, no file name, no plaintext
def test_delete_all_for_user_removes_every_object_and_only_theirs(db_session, storage, two_accounts): ...
def test_account_deletion_cascade_shreds_objects(db_session, storage): ...
def test_encrypt_small_round_trip_binds_aad(): ...
def test_tamper_one_byte_of_ciphertext_fails_closed(db_session, storage): ...
def test_empty_and_large_files(db_session, storage): ...                       # 0 bytes and 10 MB (vault.upload_max_mb is the caller's check, not the store's)
def test_each_member_scoped_object_keeps_member_id(db_session, storage): ...
def test_backups_note_is_documented():                                          # pins the conflict text: store.py module docstring mentions that database backups hold wrapped keys
```

- [ ] **Step 2: Run, expect FAIL:** `cd backend && pytest tests/services/stored_objects -v` → `ModuleNotFoundError: app.services.stored_objects`.
- [ ] **Step 3: Implement** per the Interfaces. The migration creates `stored_objects` with an index on `(owner_user_id, kind, deleted_at)` and on `(owner_user_id, content_hmac)`. The module docstring of `store.py` states the backup limit in one honest sentence (see Conflicts, item 2). Reuse `decode_key` for the master key and pepper validation; do **not** reuse the PAN key for anything here.
- [ ] **Step 4: Run, expect PASS**, then `pytest tests/api/test_account_deletion_routes.py -q`.
- [ ] **Step 5: Commit:** model, three source files, migration, two test files, the deletion edit.
- [ ] **Step 6 (Claude): Opus security gate** (master Task M4, owner told first): the brief carries Review Focus 4, the key lifecycle, and the Conflicts item 2 below. No Vault or report task starts until it passes.

---

### Task 16: Claude, migration review, deploy-guide inputs and merge

- [ ] **Step 1:** Write `backend/tests/test_p1_0a_migrations.py` (Claude, with Codex's draft): for each of the four migration files, assert its `upgrade()` contains only `create_table`, `create_index` and `bulk_insert` (no `drop_*`, `alter_column`, `add_column`), that `alembic upgrade head` then `downgrade` back to the previous head works on SQLite, that the old routes (`/health`, the sign-in OTP route, `/dashboard/...` summary) still answer after the upgrade, and that `alembic heads` prints one head. The existing test that pins `0054 (head)` in `tests/test_migrations.py` is updated by Claude at numbering time (it is a shared file).
- [ ] **Step 2:** At merge, number the four migrations in merge order (master Task M2), record them in `Docs/orchestration/mf-migration-ledger.md`, and chain `down_revision`.
- [ ] **Step 3:** Hand the deploy-guide inputs below to the master deploy guide (Task M5). Merge `batch/p1-0a` into `mf-candidate` `--no-ff`.

## Migration list (unnumbered; Claude numbers at merge)

| File (unnumbered name) | Creates | Additive check |
|---|---|---|
| `p1_0a_settings_flags` | `app_settings`, `feature_flags` | new tables only |
| `p1_0a_source_checks` | `source_checks` | new table only |
| `p1_0a_notifications` | `notification_kinds` (+13 seed rows), `notifications`, `notification_deliveries`, `notification_preferences`, `email_suppressions` | new tables and seed rows only |
| `p1_0a_stored_objects` | `stored_objects` | new table only |

Suggested order at merge: settings_flags, source_checks, notifications, stored_objects. None of them touches an existing table, so the old staging link (same database) is unaffected.

## Deploy-guide inputs

**New required settings (root-owned `.env`; secrets are generated on the VM and never written to a repository file):**

| Setting | Value | Notes |
|---|---|---|
| `VAULT_MASTER_KEY` | base64 of 32 random bytes | required; startup fails closed outside development; never shown in Admin |
| `VAULT_MASTER_KEY_VERSION` | `1` | |
| `VAULT_MASTER_KEY_PREVIOUS`, `VAULT_MASTER_KEY_PREVIOUS_VERSION` | empty, `0` | set only during a rotation |
| `VAULT_HMAC_PEPPER` | base64 of 32 random bytes | duplicate-detection hash |
| `UNSUBSCRIBE_SECRET` | base64 of 32 random bytes | signs unsubscribe links; rotating it invalidates old links |
| `SES_FEEDBACK_TOPIC_ARN` | the SNS topic ARN | one topic only; set after the topic exists |
| `NSE_FILINGS_BASE_URL` | `https://www.nseindia.in` (default) | change here when NSE moves again |
| `SOURCE_CHECK_ENABLED` | `true` (default) | |
| `OPS_ALERT_EMAIL` | already set | now also receives source-check and ATTENTION mail |

**AWS steps (the manager's Claude, owner present):** create an SNS topic for SES feedback; add an SES configuration set that publishes `Bounce`, `Complaint` and `Delivery` events to it; subscribe `https://<api origin>/notifications/ses-feedback` (HTTPS) and let the endpoint confirm the subscription; confirm the SES IAM user may call `ses:SendEmail` through SES v2 (same action name as v1: verify with one test send); ask SES to use the configuration set by default for the sending identity. The `ses-feedback` route needs no `ALLOWED_ORIGINS` entry (server to server).

**Cron lines (to add to `deploy/leapswitch/crontab.leapswitch`; each also needs a `job_registry` row that Claude adds when P1-ad-1 merges):**

```
15 5  *  *  *              $RUN source-check-daily            scripts/jobs/check_sources_daily.py
*/5 *  *  *  *             $RUN notification-outbox           scripts/jobs/send_notifications.py
30 3  *  *  *              $RUN notifications-purge-daily     scripts/jobs/purge_notifications.py
```

`source-check-daily` at 05:15 IST sits before the 05:20 symbol fill (Sundays) and the 05:40 to 06:35 batch window; it also runs the weekly fund-house checks when the IST day is Sunday and the Monday reminder when it is Monday. `notification-outbox` every five minutes keeps quiet-hour releases (08:00 IST) and retries timely. Registry rows: `source-check-daily` expected 15 minutes, late after 06:00; `notification-outbox` expected 1 minute, late after 30 minutes; `notifications-purge-daily` expected 1 minute.

**Deploy order:** back end, migrations, `.env` keys, restart, SES and SNS steps, cron lines, then the stored-results rebuild as in the master guide. First real checks: run `source-check-daily` by hand once and read its email; run `refresh_filings_book_value.py` by hand once (Sunday run still due) and confirm it processes stocks; send one test notification through `notify` in a Python shell and watch the outbox send it.

## QA rows

1. Run the filings job by hand on the VM: it reaches the `.in` address, downloads XBRL files from `nsearchives.nseindia.in`, and processes stocks (not "0 processed", no `moved_to` alert).
2. Temporarily set `NSE_FILINGS_BASE_URL` to the old `.com` address: the run stops and the job's email says `moved_to:www.nseindia.in`; set it back.
3. Run `source-check-daily` by hand: one email (or none if everything matches), listing real sources; run it again at once: no second email.
4. Edit a registry URL to a dead path on a throwaway branch (or block one host): the next check emails once, the day after it does not, Monday lists it, fixing it sends one "resolved" email.
5. Make a cron job print a line with `_ALERT` and exit 0 (the Sunday filings job with a test flag, or a one-line test script): one ATTENTION email arrives; a clean run sends none.
6. Sign in with an email code, trigger a head-of-family change and a contact change on a test family: every email still arrives and reads as before; the outbox table shows one `security_account` row each, with no code or link in it.
7. Create a test notification of an optional kind: it appears in the list API, the outbox sends one email, the email has a footer with "Manage notifications" and an unsubscribe link and no pictures; open the unsubscribe link: the page asks, pressing the button turns that kind's email off, in-app stays; send the same kind again: no email.
8. Create two optional notifications in one week for one account: the second email is held for the monthly email. Create one at 22:00 IST: it goes out at 08:00 IST.
9. Send a test hard bounce through SES's bounce simulator address: the address lands in the suppression list and the next optional email to it is marked suppressed.
10. Store a test file through the store (shell), read it back, then delete it: the stored object is gone from storage, the row has no key, and a copy of the old ciphertext cannot be opened.
11. Change `reminders.weekly_cap` in a test settings row with a future `effective_from`: not used until that date; with today's date: used within 60 seconds.
12. Check a Postgres backup restore: note which database rows a restored 7-day-old backup contains for a deleted test file (see Conflicts item 2).

## Conflicts to resolve with the owner

1. **Id types.** The contracts file types `account_id`, `owner_user_id`, `user_id` and `member_id` as `int`; the live `users.id` and `household_members.id` are `Uuid` (`models/user.py`). This plan uses `uuid.UUID` throughout, including the contract signatures of `notify`, `put`, `read`, `delete`, `usage_bytes`. Claude updates the contracts file before any other plan consumes them. Decision needed: confirm `uuid.UUID`.
2. **Crypto-shredding versus database backups.** The spec says a deleted document in a 7-day backup "can no longer be opened because its key is gone". The wrapped key is stored on the document's database row, so a database backup taken before the delete still holds the wrapped key, and the master key is still current: that backup plus the ciphertext from an object-storage backup could open the file. Shredding is exact for the live system and for object-storage copies only. Options: (a) accept and word the policy ADR and privacy text honestly ("removed from live systems at once; copies in 7-day backups expire"); (b) keep wrapped keys in a separate small table excluded from the daily dump (restores then lose keys for every file: unacceptable); (c) rotate the master key after the backup window and drop the old version (heavy). This plan builds (a) and pins the sentence in a test; the owner decides before the policy ADR is written.
3. **Who builds the monthly reminder job (10th).** The spec's NT backend line includes "the monthly reminder job (10th) built on it", but the master plan gives reminders and their screens to P1-b (items 04, 06) and this assignment excludes it. This plan provides the pieces it needs (`monthly_reminder` kind, digest hold, `register_relevance_check`, `reminders.*` settings) and **not the job**. Decision needed: confirm P1-b owns the job and its cron line (day of month from `reminders.day_of_month`), and who owns the digest-collection function (a held-for-digest email joining the monthly one): this plan leaves `held_for_digest` deliveries waiting.
4. **SES feedback security.** The contracts file only names the endpoint. This plan verifies the SNS signature and topic (no shared secret, no new dependency). If the owner prefers a simpler shared-secret check, Task 13's verification shrinks, but an unsigned endpoint could be used to suppress any customer's address.
5. **Unsubscribe by GET.** The contracts file lists `GET /notifications/unsubscribe/{token}`; mail scanners prefetch links and Gmail's one-click rule needs a POST. This plan makes GET show a confirmation page and adds `POST` on the same path (additive, not in the contracts file). New text for the owner: the two small server-rendered pages.
6. **Master-plan file path.** The master plan's ownership map names `backend/scripts/run-job.sh`; the live script is `deploy/leapswitch/scripts/run-job.sh` (used here).
7. **Per-account monthly day.** The spec's settings screen shows "the monthly email's day"; the spec's settings table has one global `reminders.day_of_month`. This plan returns it read-only. Decision needed if the owner wants it per account (then `notification_preferences` needs one more column).
8. **Notification wording.** The spec lists topics for the 13 kinds, not sentences; the default email and in-app texts are new strings the owner approves (P1-b packet step).
9. **Staging proof gap.** The staging re-run of the NSE job and the first source check have never run end to end outside tests; they are QA rows 1 to 3, not claims.

## Self-review

- Spec coverage: N1 (config address, allow-list, `moved_to`, `no_readable_filings`, the four listed tests) in Task 2; N2 layer 1 in Task 3, layer 2 in Task 4, layer 3 and the registry test in Tasks 5 and 7, the factsheet/portfolio alert note is covered by layer 2 only (the per-house outcomes table stays in the AMC plan, as the spec says); NT core (tables, `notify`, rules, outbox, templates, unsubscribe, SES feedback, API, 90-day purge, deletion cascade, export, today's emails as required kinds) in Tasks 8 to 13; store in Task 15; settings and flags in Task 6. The bell, page and settings screen are P1-b's.
- No front end, no Antigravity task, no mockup set here.
- Every type or function used is defined in a task or the contracts file; `job_registry`, `email_events`, `content_versions`, writers for settings and flags belong to later plans and are only seams here (`template_source`, `apply_feedback`, `KNOWN_SETTING_KEYS`).
- Both ways in: no task reads imports or folio facts; the `source` fact (`cas`, `mfcentral`, `mixed`) is pinned by `test_statement_imported_reads_the_same_for_every_source`.
- New cross-plan names introduced (flag to Claude for the contracts file): `uuid.UUID` ids; `send_required_now`, `register_relevance_check`, `relevance_ok`, `template_source`, `apply_feedback`, `delete_for_user`, `export_for_user`, `purge_old`, `delete_all_for_user`, `find_duplicate`, `rewrap_all`, `encrypt_small`/`decrypt_small`, `ObjectNotFound`, `KNOWN_SETTING_KEYS`, `clear_settings_cache`, `POST /notifications/unsubscribe/{token}`, `SourceEntry`/`REGISTRY` (P2-b2 adds the KFintech and CAMS SOA entries), settings `vault_master_key*`, `vault_hmac_pepper`, `unsubscribe_secret`, `ses_feedback_topic_arn`, `nse_filings_base_url`.
