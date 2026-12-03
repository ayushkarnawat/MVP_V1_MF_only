# MF: Codex items queued for the next prompts (owner, 1 Dec: hold Codex prompts until the reports arrive, then fold these in)

## Codex-7: SENT 1 Dec (round 13 prompt)
1. `frontend/src/admin/guards.test.ts`: widen the colour-token regex to also allow `--info-*`, `--c1`..`--c7`, `--shadow-sm`, `--shadow-md`; raw rgba/hex stay banned.
2. `jobsCopy.ts`: key for "{name} didn't start" (JobsPage Missed note).
3. Shell copy: keys for the sidebar brand "Unifolio" and the "Admin" badge.
4. `auditCopy.ts`: key for the count suffix "entries" (AuditFilters).
5. `AuditPage.test.tsx` line ~38: match "Scheduled xray.change_pct" with a function matcher on the row text (so the action can sit in a mono span as AD state 14 draws it); then AG-2 restores the mono span.

## Codex-8: SENT 1 Dec (round 16)
1. Rewrite the 19 older Holdings tests that expect the stacked default (HoldingsPage.test.tsx lines ~49-112, HoldingsPage.search.test.tsx, route.test.tsx holdings case, frame/sectionGuard.test.tsx 'holdings') for the new By fund default: keep each test's intent under `?view=across` where it is about the stacked cards and search.

## Codex-3: SENT 1 Dec (round 13 prompt)
1. `contactsCopy.ts`: a "Cancel" key for the delete confirmation (ContactMenu uses `retry` today).

## Antigravity follow-ups that wait on the items above
- AG-2: swap the "didn't start" literal in JobsSummary.tsx and "entries" in AuditFilters.tsx for the new keys.
- AG-3: swap "Unifolio" / "Admin" in AdminSidebar.tsx for the new keys.
- AG-1: ContactMenu delete-confirm dismiss label -> the new Cancel key.

## Codex-3: SENT 1 Dec (round 16)
1. `lib/freshness/freshnessCopy.ts`: a key for the age suffix ("{n} days old" / "1 day old") that LastStatementCell.test.tsx expects, so the component stops typing " old"; then AG-4 swaps it in.

## Standing rule for every Codex prompt (1 Dec)
- Async tests: this repo has no pytest-asyncio. Never `@pytest.mark.asyncio`; write a plain test that calls `asyncio.run(...)` (401 existing tests do).

## Codex-4: SENT 1 Dec (round 16)
1. Resolve the merge conflict in `deploy/leapswitch/scripts/run-job.sh` (merge of P1-0a into P1-ad-1 in progress): keep P1-0a's ATTENTION/_ALERT warning layer and wrap it with AD1-8's recording.
2. Rewrite `tests/api/test_home_news_job_seam.py` without `@pytest.mark.asyncio`.
3. Then AD1-7 (readers fixed in P1-0a, merged).

## Codex-6: SENT 1 Dec (round 16)
1. Rewrite the 8 async tests in `test_register_copy.py` and `test_lookup.py` without `@pytest.mark.asyncio`.
2. The emit_summary TODO in `sebi_register_weekly.py` is wired at the P1-c3 merge (P1-ad-1 merges first).

## Codex-8: SENT 1 Dec (round 19)
1. `features/mutual-funds/overview/SynopsisBand.test.tsx` (and any other new test) imports `MemoryRouter` from "react-router-dom", which is not installed; the app uses "react-router" v7. Change the import only.
2. A copy key for the panel close button's aria-label "Close" in synopsisCopy.ts (AG-2 typed it); then AG-2 swaps it.

## AG-4 (after its WhatWeCheckDialog fix report)
- Pull batch/p1-b-rt into ag/fh-page first (Claude), then swap " old" in LastStatementCell.tsx for FR.daysOld(n).

## AG-2 (after Codex-8's react-router fix and Close key)
- Pull batch/p1-a-rt into ag/ov-band (Claude), then swap the panel close aria-label for the new key.

## Codex-8 (next prompt), lane unifolio-p1-c1-rt
1. `overlap/OverlapPage.test.tsx` and `route.test.tsx` mock `../api` without `getFundXray`, so pages that now load X-Ray data break in the test ("No getFundXray export is defined on the ../api mock"; route test cannot find heading "All Investments"). Add getFundXray to those mocks (resolving a fixture); change no assertion.

## Codex lanes reduced to 5 (owner, 1 Dec): Codex-1 notifications/store, Codex-2 P1-0b, Codex-4 admin core, Codex-6 contacts then P1-a back end, Codex-3 every red-test task (absorbs the old Codex-5, 7, 8 work).
## Codex-3 next: Journal type fix (JournalPage.test.tsx line 22: remove the {exact} option from getByRole), Journal Tasks 14 and 16 red tests, AD2-12 Ops red tests.

## Codex-3 (next prompt) additions
- `frontend/src/admin/guards.test.ts` (colour-token check, ~line 21): it scans every var(--x) as a colour token and rejects real non-colour tokens `--font-display` and `--motion-fast`. Restrict the check to colour tokens (names not starting --font-, --motion-, --radius-, --space-, --z-, --shadow- are colours; the shadow tokens stay allowed) or add those families to the allowed list. Raw hex/rgb/rgba stay banned.

## Codex-6 (next prompt, after its PA-11 fixes report): P1-b back end (owner OK 1 Dec)
Worktree C:\Users\Dell\lanes\unifolio-p1-b-be, branch batch/p1-b-be: mf-candidate + merged P1-0a, P1-0b, P1-a lanes (clean, 89f5ae6d). Plan 2026-12-01-mf-p1-b-freshness-folio-health-plan.md. Batch 1: Tasks 1 (migration and columns, unnumbered p1b_...), 2 (family_freshness, route_offer, GET /freshness, insights field), 3 (parser KYC/PAN-KYC/nominee lines; pin lines from the synthetic PDFs first). Batch 2: Tasks 4, 5, 6. Batch 3: Task 7. Task 8 (reminder job) waits for the notifications outbox (P1-0a Tasks 10-13).

## Codex-3 (next prompt) additions
- `overview/OverviewPage.test.tsx` and `OverviewPage.search.test.tsx`: the synopsis sentence now lives in the Spread band and the band sits between the strip and the graph. (a) mock `getPortfolioSynopsis` in the `../api` mock (resolving a fixture), (b) the old `getByTestId("synopsis")` assertion (line ~73) moves to the band's test id or is removed, (c) the `graphSlot?.previousElementSibling` assertion (line ~484) now expects the band, then the strip before it. Keep every other assertion.
- `lib/journal/noteIntent.ts` is imported by `components/journal/NoteThisButton.test.tsx` but absent: create the helper (openNote, useNoteIntent, NotePrefill, EntrySource per the contracts file) so the button card can build.

## Codex-2 (next prompt, after its S6 fix report): Journal back end (owner OK 1 Dec)
Worktree C:\Users\Dell\lanes\unifolio-p1-c2-be, branch batch/p1-c2-be: mf-candidate + merged P1-0a (notify, settings), P1-0a store, P1-0b (coverage) and P1-c1 (diff_funds, build_fund_xray) lanes, clean (803ca045). Plan 2026-12-01-mf-p1-c2-journal-plan.md. Batch 1: Tasks 1 (models, unnumbered p1c2_journal.py), 2 (editor JSON safety), 3 (notes, versions, trash). Batch 2: 4 (types, templates, search, collections), 5 (events registry; use prior_window, not coverage_for_member, for from_history), 6 stays alone (14 generators). Batch 3: 7, 8 (Opus), 9 (routes). create_note must keep the exact signature P3 calls.

## Codex-3 (next prompt) addition: jsdom polyfills for TipTap
TipTap/ProseMirror need `Range.prototype.getClientRects`, `Range.prototype.getBoundingClientRect`, `Element.prototype.getClientRects` and `document.elementFromPoint` in jsdom (errors seen: "target.getClientRects is not a function"; NoteEditor content renders empty). Find the repo's vitest setup file (setupFiles in the frontend vite/vitest config) and add guarded stand-ins there (only define when missing), in the journal red lane worktree (unifolio-p1-c2-rt); then these must pass: journal/NoteEditor.test.tsx "edits editor JSON..." and journal/editor/extensions.test.ts paste test.

## Codex-4 (next prompt)
- deploy/leapswitch/scripts/deploy.sh (AD1-12's snapshot/registry step) makes deploy/leapswitch/tests/test-deploy.sh fail: first deploy rc=1, 14 of 48 checks fail (was 48/48 before). Find why (a new command the test's fake docker/git does not provide, or a real failure), fix deploy.sh or extend the test's stand-ins for the new step (never weaken an assertion), until test-deploy.sh passes 48/48 and test-run-job.sh still passes.
- Align /admins session fields with admin/lib/adminTypes.ts (started_at/last_seen_at vs started/last_seen, ip_masked nullable vs string): follow the red-lane type (adminTypes.ts).

## Codex limits reached (owner, 1 Dec): all Codex prompts wait for the reset
Interrupted mid-task (resume first): P1-b back end on Codex-6 (Tasks 1-3, lane unifolio-p1-b-be) and P1-ad-2 red tests on Codex-3 (AD2-16/18, then queued items). Reports pending: none else. Everything below is sent together when the reset happens.

## Codex-1 rulings (answers to its Task 11 blockers), lane unifolio-p1-0a-be
1. OTP dedupe key: use a key per code generation, `otp:{request_id}:{last_code_sent_at ISO}` (or the resend counter), never the bare request id, so a legitimate resend after the throttle window is a new notification.
2. Audit transaction boundary: the audit row is written in the caller's transaction (savepoint inside it); if the outer transaction rolls back, the audit row rolls back with it. No independent audit transaction. State this in the code comment and test the rollback case.
3. Contact-change notice: you may edit the caller at backend/app/api/auth.py (~line 910) to pass db and account_id into send_contact_change_notice; add a test.
Then Tasks 11 and 12 as before.

## Codex-2 (after Journal back end Tasks 1-3 batch): S6 fix verified and committed (ba900f59)

## Codex-2: G1 fix batch (FIRST in its next prompt, before the Journal back end), lane unifolio-p1-0b-be; each with a failing test first
1. `import_/matching.py` near_candidates (~L19-20): the running-balance veto applies only when `txn.date == row.date`. Two CAS rows with equal amount and units, 1 to 3 days apart and different running balances, are genuine twins; today the later one can be linked as a near match and dropped (units understated). Apply the balance veto across the whole 3-day window.
2. `import_/differences.py` hold_rows (~L63-66): a held row resolved as "discard" is reopened when the same statement is imported again (same hash). A discard must stay discarded.
3. `import_/facts.py` rollback_import_facts: a newer import with the SAME value updates import_id, source and as_of in place with no history row, so deleting that newer import deletes the fact although the older import still supports it. Write a history row (or keep the older support) so rollback restores it.
4. `import_/facts.py` write_fact (~L72-76): at equal as_of the rank check ignores state, so an unknown value from a richer source blocks a known value from a poorer source. A known value must never lose to an unknown on the same date ("not provided never erases"). Same fix in the backfill dry-run's copy of the rule (scripts/backfill_source_layer.py).
5. `import_/parser.py` (the facts= call) with `cas_facts.py`: the statement's investor email and mobile are written to every folio in the file; a family CAS puts the primary investor's contact onto other people's folios. Check the spec (Docs/orchestration/2026-11-26-mf-new-features-plan.html section 3, "Email: once per statement; every folio in an email-requested CAS is registered to it") and apply the contact facts only to the folios the statement's own investor holds, unless the spec text clearly says every folio in a family CAS; report which you chose and why.
6. Nits: `post_import.py` units_check (~L28-34) compares an OLDER statement's closing units with the full ledger (including later rows): compare as of the statement's own end date; `mfc_quota.py` (~L108) wait_until uses member_hits[0] when hits exceed the cap: use member_hits[len - cap].
7. Confirm with me (no code): `_brings_newer_end` takes the max end date across both sources, so a CAS ending before an MF Central pull whose rows all exist is refused and its CAS-only facts (nominee names) are never written. Say in the report whether you think the CAS facts should still be written in that case.

## Codex-1 nit (with its next prompt)
- `notifications/rules.py` weekly-cap count and insert are not serialised: two concurrent notify calls can both see count 0. Serialise per account (row lock or a unique per-week slot), with a test.

## Codex-6: G1 fix batch (with its next prompt), lanes unifolio-p1-c3-be and unifolio-p1-a-be
- c3 `contacts/service.py` create_contact / update_contact: a user-supplied `escalation_id` that does not exist hits the foreign key and returns 500. Validate it and return 422 (test).
- c3 `contacts/suggestions.py` dismiss_suggestions and `api/contacts.py` DismissSuggestions: the `arns` list has no length limit: cap it (e.g. 500 entries) with a 422 above the cap (test).
- a `api/auth.py` _me_response: `except Exception` around flag_enabled hides database errors (on Postgres it can leave the session aborted): catch only the reader's own failure type, let database errors propagate (test).
- PA-8 depends on owner decision D1 (pending: ask or match silently); do not touch PA-8 until the owner answers.

## Accepted nits (no action): admin sign-in timing difference; startup ENVIRONMENT default (a staging-guide check: confirm ENVIRONMENT is set to staging or production); emit_summary TODO in the contacts jobs is wired at the P1-c3 merge.

## Staging-guide inputs (running list, 1 Dec): admin.unifolio.in DNS and Caddy block; ADMIN_ORIGIN, ADMIN_HASH_PEPPER, ADMIN_WORKER_TOKEN, ADMIN_IP_ALLOWLIST (recommended on for production); VAULT_MASTER_KEY(+VERSION), VAULT_HMAC_PEPPER, UNSUBSCRIBE_SECRET, SES_FEEDBACK_TOPIC_ARN, NSE_FILINGS_BASE_URL, SOURCE_CHECK_ENABLED, OPS_ALERT_EMAIL; confirm ENVIRONMENT is set; Postgres-only tests (admin audit trigger and chain, MF Central quota races); new cron lines and registry rows; stored-results rebuild; migration numbers from the ledger; TipTap packages in the frontend build.

## Codex-6: PA-8 (owner D1 answered 1 Dec: option b), lane unifolio-p1-a-be, in its next prompt
Replace the PA-8 test and add the production change: a later statement that carries a PAN and whose name is an EXACT match (the plan's compare_names rule) to exactly one manually added member (origin manual, no PAN of any kind, not Self, same account) is matched silently: fill the PAN into that member (via the existing store_detected_pan path, encrypted as today) and import under it, with `matched_by_name=True` in the preview (the plan's PA-8 test asserts `existing_member` with that flag; write that test from the plan, replacing test_manual_member_match.py's "still asks" assertion for this case). Every other case keeps today's behaviour and asks: no PAN on the statement, a PAN that conflicts with an existing member, a variant (not exact) name, two or more candidates, a PAN already on another member, or a member of another account. Keep the CAS path now; the MF Central path uses P1-0b's SourceRow when that adapter exists.

## Codex-4: Opus security gate fixes for Admin core (verdict PASS with fixes), FIRST in its next prompt, lane unifolio-p1-ad-1-be; each with a failing test first
1. (medium) sign-in lock-out and enumeration, `services/admin/signin.py` (~L146-149, 155-165, 88-92): a locked admin answers `423 locked` while an unknown email answers 401, so the lock reveals the address is an admin, and a stranger can keep any Owner locked out by repeating 5 wrong codes. Fix: while locked return the same `401 invalid_code` as an unknown email; count failed attempts per source IP as well and lock only the (IP, admin) pair so a stranger cannot lock out the real admin; a new request must not end the admin's own in-flight pending session (~L109-111) unless it is for the same address from the same IP.
2. (medium) audit flooding, `signin.py` (~L138-141, 152-159): after a code expires the attempt is not counted but a `signin.failed` audit line is still written and committed, and /email/verify has no per-IP limit, so one request plus endless verifies floods the audit log and holds advisory locks 7001/7002. Fix: end the pending session when `code_expires_at` passes (or skip the audit write), and apply the per-IP limit to verify too.
3. (medium) audit truncation, `db/admin_audit_trigger_sql.py` (~L15-19), `services/admin/audit.py` (~L94-112), `scripts/jobs/verify_admin_audit.py` (~L24-26): the Postgres trigger is BEFORE UPDATE OR DELETE FOR EACH ROW and does not fire on TRUNCATE; verify_chain on an empty table returns ok=True; deleting the newest rows is never detected. Fix: add a BEFORE TRUNCATE ... FOR EACH STATEMENT trigger (SQLite equivalent where possible), and make the daily verify job fail when the head id or head hash goes backwards from the last recorded run (store the last head in job_executions counts or a small table, additively).
4. (low, my call) `services/admin/admins.py` (~L89-119) and `settings_admin.py` (~L286-295): one Owner can invite or promote another Owner and then approve production flags alone. Fix: when two or more active Owners exist, granting the Owner role needs a second Owner's approval (reuse the approve flow); with only the bootstrap Owner it stays one-step.
5. (low) `settings_admin.py` (~L296-298): production flag proposals never go stale. Fix: reject approval when the proposal's `at` is older than 24 h (a setting, default 24).
6. (low) `signin.py` (~L88) and `admins.py` (~L100): invites never expire. Fix: refuse email-code sign-in for `invited` accounts older than 7 days (a setting).
Staging check noted: the IP allow-list trusts the last X-Forwarded-For entry (services/auth/device_info.py ~L33-55): confirm the backend port is reachable only through Caddy (a staging-guide step).

## Codex-1: Opus security gate fixes for the encrypted store (PASS with fixes) + Task 1b, FIRST in its next prompt, lane unifolio-p1-0a-store (batch/p1-0a-store) then unifolio-p1-0a-be
In unifolio-p1-0a-store, each with a failing test first:
1. (medium) no start-up check for vault keys (`app/main.py` ~L42-58, 115-118): add `_assert_vault_keys_configured()` using `decode_key` for VAULT_MASTER_KEY, VAULT_HMAC_PEPPER, UNSUBSCRIBE_SECRET and VAULT_MASTER_KEY_PREVIOUS (+ its version) when set, outside development; refuse to start if the vault master key equals the PAN key or the pepper, or if the previous key/version pair is inconsistent. (This is plan Task 1b for the main.py lines: do the router include for notifications and the model imports in models/__init__.py (app_settings, notifications, source_checks, stored_objects) in the P1-0a lane at the same time.)
2. (medium) vault files share the CAS bucket whose AWS lifecycle expires everything after 30 days (`store.py:124` uses default_file_storage; infra/modules/storage/main.tf:41-53): give the store its own storage setting (`vault_storage_*`, default a separate local directory or bucket/prefix) so Vault documents are never subject to the CAS expiry; add a test that the store's FileStorage is not the CAS one. (LeapSwitch uses local storage today; the setting is for the later AWS move.)
3. (medium) `envelope.py:64-70` encrypt_small/decrypt_small encrypt directly under the master key with the same nonce||ct format and a caller-chosen AAD: prefix a fixed domain `b"unifolio.secret.v1|"` inside both helpers, and add a rewrap hook for small-secret tokens (`rewrap_small(token, old, new)`) used by rewrap callers, or document it clearly in the Interfaces so P2-b2 rewraps its remembered-password rows; tests for domain separation (a file-key wrap cannot be opened as a small secret and vice versa).
4. (low) `store.py` delete (~L169-172) keeps `content_hmac` and the hash has no owner in its input (`envelope.py:59-61`): include owner_user_id in the HMAC input, clear the hash on the deleted row (make the column nullable in the unmerged migration).
5. (low) `store.py:158` read catches only FileNotFoundError: map storage client errors (botocore ClientError NoSuchKey etc.) to StoreIntegrityError without logging the bucket or key.
Notes for P2-b2 (Vault routes, not this task): enforce vault.upload_max_mb, a mime allow-list, serve with Content-Disposition: attachment and X-Content-Type-Options: nosniff.

## 2 Dec: Codex limits reset; combined prompts sent (round 31)
Rulings: P1-b Task 2 freshness boundary follows the SPEC and P1-a (day 30 = up to date; due soon is days 31 to 35; outdated over 35); the P1-b plan's "day 30 -> due_soon" is a plan error; P1-b's own tests follow the spec; P1-a's tests change only to seed approved settings rows (the readers count approved rows only). Admin red-lane guard: the "any" source guard falsely matches the legal wording "any document": the guard must scan code, not copy strings. ZIP-export reason header `X-Admin-Reason`: backend acceptance reconciled when the Admin privacy back end (AD2-8) is built.
Stale folders to delete by hand when convenient: C:\Users\Dell\ag-ad2-15, ag-ad2-17, ag-ad2-19 (replaced by ag-adm-15, -17, -19).

## 2 Dec round 32: committed (all lane commits verified complete): Codex-2 G1 fixes c53c.. (723/724), Codex-1 store ab51.. (69) and Tasks 1b+11 (653), Codex-4 Opus fixes + deploy 7489.. (299, deploy 48/48), P1-b Task 1, red-lane fixes. Held: P1-b Task 2 (2 failures).
Next: Codex-1: tests/services/import_/test_enrich.py::test_get_json_lazily_creates_and_reuses_shared_client asserts AsyncClient(timeout=30.0) exactly; the redirect hook adds event_hooks: assert both. Then Task 12.
Codex-6: (a) P1-b naive/aware datetime compare in the freshness insights path; regenerate golden insights fixtures (scripts/write_portfolio_insights_fixtures.py) for the additive freshness field; (b) Task 3 with share_pct=None accepted (spec: names plus yes/no; never invent a share format); (c) contacts + /auth/me G1 fixes; (d) PA-8 (owner D1 = b).
Codex-3: guard "any" matches only TypeScript type usage (': any', '<any>', 'as any', 'any[]'), not the string step="any"; jsdom polyfills for TipTap (queued earlier, not yet reported); wiring red tests P1-c1 Task 9, P1-ad-1 AD1-24, P1-c3 Task 14 front end, P1-a PA-15.
Codex-2: Journal back end Tasks 1-3 (facts-only CAS question pending owner).

## 2 Dec owner: yes to facts-only CAS and to the Admin modules back end
Codex-2 (after Journal Tasks 1-3), lane unifolio-p1-0b-be: accept a CAS whose transactions all already exist when it contributes missing or richer folio facts (facts-only import): duplicate detection becomes fact-aware; keep the CAS's own date and provenance; never move coverage backwards or replace newer nominee status; nominee names stay separately attributable to the CAS. Tests first (newer MF Central pull then older CAS with nominee names; a CAS with nothing new at all is still refused).
Codex-4: Admin modules lane unifolio-p1-ad-2-be (batch/p1-ad-2-be from the admin core): merge of batch/p1-0a-be stopped on backend/app/models/__init__.py (resolve), then AD2-1; Claude commits the merge, then merges 0b and c3, then AD2-2/3.

## 2 Dec round 33
Committed: AD2-1 (309), enrich test, Journal back end Tasks 1-3 (37), admin any-guard (217/217 front end), jsdom stand-ins.
Open: Task 12 held (naive/aware datetime in read-all) -> Codex-1. AD2 lane merge of 0b stopped (models/__init__, test_migrations) -> Codex-4; c3 merge follows, then AD2-2/3. Journal: copy key for property label "Tags" -> Codex-3; paste fix -> AG-4; register app.models.journal at wiring. Wiring ruling: mutual-funds guard counts = actual files after merge plus the new wiring files (the plan's 86 is stale).

## 2 Dec round 34
Committed Task 12 (160), P1-b wiring (ag/wire-b), journal paste fix (editor 9/9). AG-1 fix: wiring calls useAuth outside AuthProvider (MutualFundsFrame, AppLayout) + notifications.route section type. Codex-3 (next): profile-v2 guards.test.ts and routes.test.tsx still expect profile-settings-notifications to be Coming soon: update for the live page (13 routes list). Codex-4: ad-2-be merge of batch/p1-c3-be stopped on tests/test_migrations.py.

## 2 Dec round 35
Committed: wiring red tests (c2-rt, fe-c1, fe-ad1, fe-c3, fe-a); Codex-6 P1-b Tasks 2+3, contacts G1, PA-8 + me flags. Released wiring packets (c1 T9, AD1-24, c3 T14 FE, PA-15).
Codex-6 (next): tests/services/dashboard/test_portfolio_insights.py::test_response_contract_and_decimals_serialise_as_strings: add the additive freshness key (P1-b lane). Then P1-b Task 4, 5, 6 (observations, missing folio, health checks).
Back-end wiring still unassigned (queue): P1-c3 Task 14 back end (cron lines sebi-register-weekly and directory-builder-monthly, job_registry rows, setting spec contacts.register_short_pct); journal models import in models/__init__ and routes later.

## 2 Dec round 36 (wiring)
c1 T9 1797/1798 (x-ray tab strip missing -> AG-2); AD1-24 13 fail (duplicate placeholder text -> AG-3); PA-15 2 fail = test mocks lack getPortfolioSynopsis (Codex-3: fe-a sectionGuard.test + mutual-funds route.test overview); AG-1 fix not applied (resent). Codex-3 also: profile-v2 guards.test/routes.test expect notification settings Coming soon: update. At merge: AdminApp's UNBUILT list must be replaced by the AD-2 pages on fe-ad2 (new wiring card).

## 2 Dec round 37
Committed: facts-only CAS (729), P1-b Tasks 4-5 (734 + known enrich). Task 6 rulings: stored nominee shape stays the contract {registered, names}; view maps to {state, names:[{name, share: null}], yes_no_only}; 'present False' means registered False. Contact comparison by stored hash only through an additive non-decrypting read in facts.py (stop if no hash is stored).

## 2 Dec round 38
Wiring: b 1322/1323, ad1 145/145, c3 1265/1265, committed. c1: AG-2 correct, wrappers.test line 194 x-ray tabs must be false (Codex-3). b: paths.test needs a notifications case (Codex-3) and paths.notifications builder (AG-1).

## 2 Dec round 39
Committed P1-b Task 6 (727 + known enrich), test fixes. c1 wiring fully green 1798/1798. Journal Task 4 ruling: only the two specified templates have headings; the other built-in types return an empty document (no invented wording; flag to owner). Open: AG-1 paths.notifications builder; Codex-3 profile-v2 routes.test (14 profile routes incl. folio health) and fe-a route.test Overview heading "All Investments" not found.

## 2 Dec round 40: ag/wire-b a2ce7e96 (1235 pass). paths.test still needs profile-folio-health: Codex-3 adds case [paths.profileFolioHealth(), /profile/folio-health]; AG-1 adds builder. ShellRoot equity is pre-existing.

## 2 Dec round 41 (HELD for Codex reset)
Codex last: fe-b tests done; fe-a Overview 'All Investments' unresolved. Combined front end batch/fe-int: 7921/7934, types/lint/build clean. HELD for Codex-3: features/mutual-funds/guards.test.ts count (combined 94 vs 76); conflicts resolved by AG in test files to be re-checked; fe-a route.test Overview. HELD: all other lanes' next prompts (C1 Task 13 check, C2 Journal 4-6 report, C4 AD2-2/3 report, C6 Tasks 7-8).

## 2 Dec round 42: combined front end 7969 pass / 4 fail, types and build clean, 1 lint error. AG-2: AppLayout hook lint error; New tag back to 9px (test and plan). HELD for Codex-3 (on batch/fe-int): PrintReport.test section count 24 -> 25; mutual-funds guards.test list/count (94 actual vs 80); paths.test case [paths.profileFolioHealth(), "/profile/folio-health", "profile-folio-health"] was never added. Owner/CA items from screen check lanes: none new.

## 2 Dec round 43
Committed: P1-b T7-8 (831; 2 old exact-dict tests), P1-0a T13 (749 non-migration), journal T4-5 (86), ad-2 contacts merge. Held: AD2-2 (3 catalog/@manual failures). Migration test failures in lanes = multiple unnumbered heads, expected. FE: AG-2 hook fix broke 55 shell tests (mocks lack AuthContext export): revert to try/useAuth with lint-disable.
Rulings: AD2-3 near_link 'seen' = additive seen_at/seen_by (audited), original link resolution unchanged, seen rows leave the queue; units_differ label = latest source observation for that folio at or before the row, else no source label. @manual support goes into AD2-2 now. Codex-6: update test_imports_confirm_new_funds exact-dict; Codex-1: seed kind no_statement_member (P1-b contract request). Owner question: sip_changed matching rule (Journal T6).

## 2 Dec wave 3 gate check
Vault (P2-b2) Tasks 1-3 released to Codex-1 in unifolio-p2-b2-be (batch/p2-b2-be = ad-2-be + store; merge stopped on models/__init__ and services/auth/account_deletion). Task 4 waits for content.current (AD2-9); Task 0 captures (Claude) needed before Tasks 5-6.
Tax engine (P2-a) HELD: spec section 7 gates it on debt W9 + Q33 + Q34 (open); plan says Tasks 1-3 start at once. Asked owner. P2-b1 and P3 wait on P2-a.

## 2 Dec round 44
Committed: AD2-2/3 (466 + 688; deploy 48/48, run-job ok), no_statement_member (192/193), P1-b assertion. Vault 1-3 HELD uncommitted (541 pass): StatementInboxItem.pan_masked trips the PAN schema guard (ADR-004); asked owner. pypdf installed in the WSL test venv (already declared in requirements).
Codex-1: update test_preferences_show_required_kinds_locked_and_on 13 -> 14 (P1-0a); duplicate test module names (tests/services/{vault,contacts,import_/source_layer,...}/test_models.py) break combined collection: add __init__.py or rename in the Vault lane and flag others.
Journal T6 rulings: registry accepts sync or async generators (await if awaitable); historical comparisons rebuilt from dated disclosures/holdings with the pure helpers, compute functions' behaviour unchanged; if earlier data is missing emit no event.

## 2 Dec: tax engine released (owner option b)
Codex-1 (after its two test fixes): P2-a Tasks 1-3 in unifolio-p2-a-be (batch/p2-a-be = admin modules lane). When the debt plan merges, its classifier replaces the category rules.

## 2 Dec round 45
Committed: Journal T6 (129), P2-a T1-2 (only expected migration-head failures), notifications count, contacts cron; contacts merged into ad-2-be. Plan fix: CA case L1 second gain 750 -> 500 (arithmetic). AD2-4 HELD: waits for the AMC intake gateway (AMC pipelines plan, not built).
Next: Codex-1 Vault pan_masked removal then P2-a T3; Codex-2 Journal T7-9; Codex-4 AD2-5, contacts registry rows + setting, contacts test_models rename.

## 2 Dec round 46 (filling free lanes)
Codex-3: 3 held test fixes (fe-int) + red tests in unifolio-fe-next: P2-a T9, P1-c2 T16, AD2-20 admin wiring. Codex-6: unifolio-ad2x-be (batch/ad2x-be = ad-2-be + 0a-be; merge stopped on account_deletion): AD2-6, AD2-9. AG: ag-fix-journal, ag-fix-family, ag-fix-admin, ag-fix-fresh (screen check).

## 2 Dec round 48
Committed: notifications review fixes (703), Journal T7-9 (181), tax T3 (54), Vault 1-3 (612), fe-next red tests, ad2x merge (171). Front end 7972 pass / 2. HELD: ad-2-be (Codex-4 review fixes in progress). Owner: quarter cooldown, 20 trading days, index/ETF class to CA. Open owner question: D24 keep-old action (AD2-6).
CA PACK now possible: rule table seed + services/tax/case_suite.py in batch/p2-a-be (add index funds/ETF question).

## 2 Dec round 49
Committed: AD2-5 + admin review fixes (737, deploy 48/48), family screen fixes, Tax Information screen, admin module wiring. fe-next merged into fe-int: 7987 pass / 1 (profile guard regex matches TaxProfileView: Codex-3 word boundaries). Vault refs copied into fe-next. Codex-1 ran in the wrong folder (resent). AG-3: ReferencePage must read :tab. A/06 and AM/07 have no capture or reference (harness), left.

## 2 Dec round 50
Committed: P2-a T4 (57), AD2-9 and merge of ad-2-be into ad2x (595). Ruling: update test_normalize_txn_type_maps_to_monolith_enum for TDS (owner option b). Awaiting: Codex-6 review fixes, Codex-2 review fixes, Codex-3, Codex-4, AG-3.

## 2 Dec round 52
Owner: CA approved (lifts the CA gate on P2-b1/P3); X3 inputs found in the proposal PDF p.10 (LTCG 218400, exemption 125000, STCG 42300 = 20940); AD2-4 deferred, final wiring hides Pipelines nav; AD2 can close without it. Task 5 uncommitted until two old TDS tests updated. test_sip.py: 2 failures also on ad2x (pre-existing). Duplicate test_models.py basename in p2-a (tax vs source_layer).

## 2 Dec round 55
Committed: AD2-8, AD2-6 and merged into batch/p1-ad-2-be (434+101+163, run in groups: duplicate test basenames to rename). Screen check run 109 cases: A/01,02,05,06, AM/02,03,05,07 time out (family cases; AG-2). Comparison files in ag-cases-admin (AD 18) and ag-cases-fresh (04, FR). TP mockups are tab placement, not Tax Information (07/05 unrendered).

## 2 Dec round 58
Committed: tax privacy fix (78), vault card B red tests, freshness screen fixes (fe-int 7986 pass / 2; guard fix cherry-picked). Ruling Task 6: TaxClassAdmin.set_override value={"tax_class": str|null}; effective_from after today rejected 422; no schema change. Open: VX/06 sentence (no PAN digits). Journal front end/back end unwired (lane unifolio-journal-wire). Vault merge conflict left in p2-b2-be for Codex-6.

## 2 Dec round 63
Committed: tax T6-7 (479), journal findings 1-8 + T10 (244), admin checks (479), vault registry+consent (384), freshness finding 1 (1445, 2 known). p1-b: merge of 0b in progress (confirm_people.py conflict) for findings 2-5. Journal job_registry SQL to apply after merge. Open owner: VR/05+VX/11 wording, tutorials, locked forwarded attachment hold time.

## 2 Dec round 66
AG admin, family and Journal wiring committed into fe-int: 16 test failures + 4 type errors (journal key missing in tab maps, guards, IntakePage, XrayView).
P3 rulings (orchestrator): (1) exit load reduces the sale value for the gain (lot 3: 130000-1300-100000=28700 → 5740 tax; LotSale gains exit_load default 0; fixture lot 3 exit_load 1300). (2) grid follows the mockup values: switch columns -3..+1 around the user's switch return, keep rows -2..+2; user's cell [2][3]. (3) real sales: exactly 12 months is short-term; horizon points are valued the day after the anniversary, so chart year 1 is long-term.

## 2 Dec round 68: vault videos drafted (awaiting owner review)
Builder + 3 mp4: Docs/orchestration/video/vault/. Chapter secs cams/kfin 0,13,37,52 (64/62 s), gmail 0,12,28,44 (50 s) = fixtures.
Findings: CAMS SOA page = /Investors/Statements/Single-Folio-Account-Statement (says limited to last five transactions; PAN optional; mutual fund required; password 8-15, upper, digit, @#$*_). KFintech SOA = /investor/General/AccountStatement. Fixtures and vaultCopy.fillForm differ from these (links dead/wrong).
P1-b L1 for P2-b1: 3,500.

## 3 Dec round 81 (handoff cancelled; continuing here)
Committed: P3 T1-3 (p2-a merged into p3-be: 189), Vault T5-7 (86 + 2 expected). Ruling: Codex-6 may edit settings_admin.py and job_catalog.py. fe-int merged into fe-next. New clones ag-vault-b, ag-whatif.

## 3 Dec videos
Realistic versions of the three Vault tutorials built (capture.py then compose.py). Waiting for the owner's review before they go into frontend/public/tutorial.

## 3 Dec round 82
Committed: P2-b1 T1-2 (tax 696 passed; look-gate needs PIL), Vault T18 back end (459), vault copy/links, Vault Card B (53/53). p3-be has fe-next merged (parity). Ruling: P3-T4 may edit whatif_schemas.py. Waiting: owner wording for report failure line (P2-b1 T10). New clone ag-vault-c.

## 3 Dec round 83
CAMS video re-rendered at 53 s. Report failure wording approved: "We could not make this report. Try again." (exact text: We couldn't make this report. Try again.) + Try again button. What-If screen A committed in new lane unifolio-fe-p3 (batch/p3-fe); Task 6 logic/api/hook still missing.

## 3 Dec round 85
Committed: P3 T4 (208 passed), P3 T6 foundation, vault into p2-a-be (1203 passed, 1 journal attachment test to fix), Card C merged, P2-b1 T6/T10 red tests, journal tab tests. fe-next has fe-int merge IN PROGRESS (conflict lib/pageSections.test.ts, Codex-4). New clones ag-vault-d, ag-whatif-b, ag-xr-print. XrayView print: app bug (NoteThis buttons in print).

## 3 Dec videos approved
Owner: CAMS video final. No KFintech video. Gmail video at the same speed-up (41 s). Add to the app with the Vault screens.

## 3 Dec back-end trial merge (nothing changed on any branch)
Order p1-0a-be .. p3-be, fe-next onto mf-candidate. Ten distinct files conflict; 13 new migrations need numbering. Script output:

```
p1-0a-be: 0 conflicts
p1-0a-store: 2 conflicts
    backend/app/models/__init__.py
    backend/app/services/auth/account_deletion.py
p1-0b-be: 1 conflicts
    backend/app/models/__init__.py
p1-ad-1-be: 2 conflicts
    backend/app/models/__init__.py
    backend/tests/test_migrations.py
p1-c1-be: 1 conflicts
    backend/app/main.py
p1-c3-be: 2 conflicts
    backend/app/services/auth/account_deletion.py
    backend/tests/test_migrations.py
p1-a-be: 0 conflicts
p1-b-be: 3 conflicts
    backend/app/api/portfolio_insights.py
    backend/app/services/dashboard/portfolio_insights_schemas.py
    backend/tests/services/dashboard/test_portfolio_insights.py
p1-c2-be: 2 conflicts
    backend/app/main.py
    backend/app/services/auth/account_deletion.py
p1-ad-2-be: 5 conflicts
    backend/app/models/__init__.py
    backend/app/services/auth/account_deletion.py
    backend/tests/api/test_imports_confirm_new_funds.py
    backend/tests/test_migrations.py
    deploy/leapswitch/crontab.leapswitch
ad2x-be: already included
p2-a-be: 5 conflicts
    backend/app/main.py
    backend/app/models/__init__.py
    backend/app/services/auth/account_deletion.py
    backend/tests/scripts/test_background_jobs.py
    deploy/leapswitch/crontab.leapswitch
p2-b2-be: already included
p3-be: 0 conflicts
fe-next: 0 conflicts
FINAL 1217f4ce183b4097125e68426e78c868374c715d
== migrations
p1_0a_notifications.py rev="p1_0a_notifications" | down_revision = "0054"  # NUMBERED AT MERGE
p1_0a_settings_flags.py rev="p1_0a_settings_flags" | down_revision = "0054"  # NUMBERED AT MERGE
p1_0a_source_checks.py rev="p1_0a_source_checks" | down_revision = "0054"  # NUMBERED AT MERGE
p1_0a_stored_objects.py rev="p1_0a_stored_objects" | down_revision = "0054"  # NUMBERED AT MERGE
p1_0b_source_layer.py rev="p1_0b_source_layer" | down_revision = "0054"  # NUMBERED AT MERGE
p1_c3_contacts.py rev="p1_c3_contacts" | down_revision = "0054"  # NUMBERED AT MERGE
p1ad1_admin_core.py rev="p1ad1_admin_core" | down_revision = "0054"  # NUMBERED AT MERGE
p1ad2_admin_modules.py rev="p1ad2_admin_modules" | down_revision = "0054"  # NUMBERED AT MERGE
p1b_folio_health_and_reminder_columns.py rev="p1b_folio_health_and_reminder_columns" | down_revision = "0054"  # NUMBERED AT MERGE
p1c2_journal.py rev="p1c2_journal" | down_revision = "0054"  # CHAINED AT MERGE
p2_b2_vault.py rev="p2_b2_vault" | down_revision = "0054"  # NUMBERED AT MERGE
p2a_tax_rules_seed_2026_27.py rev="p2a_tax_rules_seed_2026_27" | down_revision = "p2a_tax_tables"  # NUMBERED AT MERGE
p2a_tax_tables.py rev="p2a_tax_tables" | down_revision = "p1ad2_admin_modules"  # NUMBERED AT MERGE
== left-over conflict markers
    backend/app/api/portfolio_insights.py
    backend/app/main.py
    backend/app/models/__init__.py
    backend/app/services/auth/account_deletion.py
    backend/app/services/dashboard/portfolio_insights_schemas.py
    backend/tests/api/test_imports_confirm_new_funds.py
    backend/tests/scripts/test_background_jobs.py
    backend/tests/services/dashboard/test_portfolio_insights.py
    backend/tests/test_migrations.py
```
All MF code branches pushed to origin the same day.

## 3 Dec decisions and round 87
A yes: a forwarded statement matching nobody is held 24 h and saved only if the user assigns it. B yes: KFintech shows the approved written steps, no watch-video button.
Vault fixes 1-4, 6 and member removal committed (1641 passed). Videos added to fe-next at frontend/public/vault-tutorial. Chapters (s): CAMS 3.3, 10.8, 30.6, 43.1 of 53; Gmail 2.9, 9.8, 23.0, 36.1 of 41.
Codex-1 ruling: may let report saving skip Vault dedupe (uploads keep it) and wire the reports router.

## 3 Dec
C keep: removing a family member deletes their Vault documents, including shared reports.

## 3 Dec round 89
Committed and pushed: Vault finding 5 (483), reports T3-4 (563), report foundations, What-If screen C, Vault test updates. p3-be merge into p2-a-be started for P2-b1 T5. Fixes out: SensitivityGrid hard colour, save-pdf data-effect, KFintech steps, Gmail 50 s hardcode, VaultPage date label, tax-and-gains tab mappings. Vault tutorial timings have no production source yet.

## 3 Dec round 90
Committed: What-If report (560), print red tests, AG fix-screens, export dialog, report dialogs (integrated on batch/fe-chk: 435 passed, 2 expected until Codex-4). Reviews saved (2026-12-03-tax-admin-journal-reviews.md). fe-chk still to merge into fe-next after Codex-4.

## 3 Dec owner decisions A-E (all approved)
A. Fund with no tax rule: "We can't work out tax for this fund yet."
B. Missing surcharge details: show the estimate with "Surcharge is not included."
C. What-If shows "NAV as on {date}"; no result if the price is more than 7 days old: "We don't have a recent price for this fund."
D. Break-glass approval expires 24 hours after approval if unused.
E. Admin data export for a user needs an Owner's approval first.
Still with the CA: index fund/ETF rules; aggressive hybrid, arbitrage, equity savings classing.

## 3 Dec round 92
Screen-check cases committed in ag-cases-vault and ag-cases-money (merge after the full run). Noted gaps: Journal export drawer lacks the "Narrow it" filters (RX/08); RX/09 uses short fund names; new tabs not mounted yet. Open: wording for D/E admin screens; CA questions (CA answer not obtained).

## 3 Dec owner decisions F-H (approved)
F. Index funds, ETFs, aggressive hybrid and arbitrage show "We can't work out tax for this fund yet." until the CA answers. Equity savings stays equity.
G. Privacy download: button "Approve download"; status "Waiting for an Owner's approval"; self-approval: "You logged this request, so another Owner must approve it."
H. Expired break-glass: "This approval has expired. Ask for access again."

## 3 Dec round 93
Print and report fixes on batch/fe-chk: print+reports 305 passed, 2 stale registry tests (Codex-4). Journal export filters = backend CollectionFilter (services/journal/search.py); AG ag-narrow builds them.

## 3 Dec round 94
Committed and pushed: Admin fixes + D, E (1001 passed) on p1-ad-2-be; tax fixes + A, B, C, F (1102 passed) on p2-a-be; print list tests. fe-next has p2-a-be merge IN PROGRESS (conflict whatif/whatIfCopy.ts). Screens still to show A-H messages. Journal "Narrow it": list items need fund links (Codex-1); hide the note/page count when filtered.

## 3 Dec owner decisions I, J (approved)
I. The Tax & Gains tab sets short-term loss against long-term gain the same way What-If does. CA still to confirm (changes D8's "not covered" for this case).
J. Unmatched merger: "A fund merger on {date} could not be matched, so the tax that depends on it is not worked out." Missing history: "Some purchase history for {fund} is missing, so the gain on those units is not included. Upload a full-history statement."

## 3 Dec: owner approved the suggested Vault consent wording and the Vault ADR (2026-12-03-vault-adr-draft.md). To do: consent text into the app content; ADR into the ADR file at merge. CA items unchanged.

## 3 Dec round 97
Messages, admin privacy, journal filters, print tables on batch/fe-chk (1914/1915; the 1 is LT/ST test data). Admin screens need server names: POST approve-download, download_status/download_approved, error detail on 403 (follow-up sent). fe-b1 merged to fe-chk for Codex-2.

## 3 Dec round 98
Committed: tax report fixes + I, J (568); tab wiring for Tax & Gains and What-If; test updates; admin follow-up. fe-next merge of fe-chk IN PROGRESS (WhatIfPage.tsx). Still to merge after: ag-admin-privacy, p2-b1-fe, p2-a-be. Vault and Journal wiring next. InfoGlyph/infoGlyph casing breaks the build on Windows only.

## 3 Dec round 99
All screen branches merged into fe-next (consent wording included). InfoGlyph casing pair already exists on leapswitch-redesign (since 25 Nov): not from this program. Gap: no user screen to accept vault_forwarding consent.

## 3 Dec owner decision K (approved): forwarding for Outlook and Other
Outlook steps: "In Outlook on the web, open Settings › Mail › Rules › Add new rule. Under Condition choose From and add camsonline.com, kfintech.com, nsdl.co.in and cdslindia.com. Under Action choose Forward to, enter your vault address, then Save."
Outlook step names: "Your address", "Add the rule", "Done"
Work notice: "Work or school accounts may block forwarding. If the rule does not work, forward statements by hand or upload them."
Other: "Forward each statement email to your vault address, or upload the PDF."
Menu names unverified on a live account: check on staging.

## 3 Dec round 100
Committed: tax recheck fixes (347), unavailable lots/warnings, RX dialog look, admin boundary fix, test updates. fe-chk 2500 tests in components/export/mutual-funds/admin pass, types clean. Not yet in fe-next (Codex-4 busy): fe-chk then p2-a-be. Screen check: 8 of 173 compared; Vault differences to send after Codex-4.

## 3 Dec decisions L, M
L: keep the existing Family Members cards (no table). M: profile menu "Documents" entry (New badge) linking to the Vault.

## 3 Dec round 101
RELEASE MERGE DONE on mf-candidate (lane unifolio-release): fe-chk, all back-end branches, AG Vault look. Next: number 15 migrations (Codex-1), full tests, narrowed Opus review (owner: do both), guide on owner say-so.
