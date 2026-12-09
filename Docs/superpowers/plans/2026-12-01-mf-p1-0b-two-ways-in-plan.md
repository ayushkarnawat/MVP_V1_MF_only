# P1-0b: Two Ways In (the shared source layer, item IN) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, plan by plan. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first. This program runs the **orchestrator and workers** strategy of M1 to M4: **Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.** **This plan has no front-end UI and no Antigravity task** (one small Codex-RT file, task IN-13, mirrors the unknown-reason sentences).

**Goal:** Make CAS and MF Central two interchangeable ways into the same tables, so every later item reads only `imports`, `folios`, `transactions`, `folio_facts` and `member_coverage`. Concretely: close today's live gap (a newer statement with nothing new is refused as "already imported", rule T10, built first), put both routes through one normaliser and one matcher (T1 to T9, T11 to T15), add folio facts with their merge rules, member coverage, "unknown, and why", the MF Central quota check, and prove it with scenarios S1 to S16.

**Architecture:** The CAS importer in `services/import_/confirm_people.py` already matches rows on (folio, date, amount, units, type, occurrence) with a running-balance matcher and links every import to every row (`transaction_imports`). This plan keeps that matcher as the base and adds, in order: a refusal rule that looks at the statement's end date (IN-1); a `SourceRow` interface plus one `normalise_row` for both routes (IN-3); a first pass in front of the matcher that matches by MF Central's ID, links a unique near match, holds an ambiguous folio, and keeps reversal pairs together (IN-4 to IN-6); a post-import step run inside the same transaction that writes facts, coverage, sightings, the units check and the gap check (IN-8 to IN-10). The MF Central adapter itself (type map, QR flow) belongs to the MF Central plan; this plan fixes exactly what it must supply (section "The adapter interface") and tests the importer with a mock that builds adapter-shaped input from MF Central fixtures.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Alembic (head 0054 on 1 Dec 2026), Pydantic, pytest. No new dependency. One Codex-RT file for the front end (TypeScript, Vitest).

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (v12, 1 Dec): section 3 "Two ways in" (what each way gives, the data model, which source wins, unknown reasons, transaction rules T1 to T15, scenarios S1 to S16, refresh and the MF Central budget) and section 5 "MF Central: what this plan needs" (points M1 to M16 and the prompt). Mockup (only for the sentences): set `06` state 4 and set `FH` ("Unknown, and why"); no screen is built here.

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to this plan, copied from the spec:

- Newest `as_of` wins; same date, the richer source wins for that fact (KYC: MF Central over CAS; nominee names: CAS over MF Central); "not provided" never erases; "unknown" never overwrites "known"; a fact the newer source contradicts is replaced and the old value is kept in history.
- Unknown reasons (exact codes): `not_in_source`, `only_yes_no`, `blank_in_statement`, `summary_statement`, `folio_not_seen`, `stale`, `history_incomplete`. Stale means older than 6 months.
- T1: amount net of stamp duty, 2 decimals; units 3 decimals; signs positive, the type carries direction. T4: a unique near match (same folio, units and amount, and a different type label in the same family or a date within 3 days) is linked, never added. T9: a difference above 0.001 units is flagged and never blocks. T10: end date later than the member's covered_to is never "already imported". S12: the same or an older end date stays "already imported".
- Twelve fact names: `nominee`, `kyc`, `pan_kyc`, `email`, `mobile`, `arn`, `registrar`, `lien`, `units_available`, `redeem_allowed`, `switch_allowed`, `tax_status`. Personal facts (`nominee` names, `email`, `mobile`) are encrypted with a hash for comparison.
- Quota answers: `allowed | wait_until | budget_low | budget_spent | off`. Placeholder settings until the agreement sets them (see Conflicts, item 6). Yearly budget 12,500 hits; warning levels 70 and 90 percent; every QR counts as a hit, abandoned ones too, reserved when the QR is requested.
- **Every id in this plan is `uuid.UUID`**, not `int` (the live schema uses UUIDs; see Conflicts, item 1). Every migration here is additive; old routes keep their shape; one new response field has a default.

## Review Focus

1. **A newer statement refused, or an old one accepted twice:** T10 must confirm a later end date with 0 rows and must still refuse the same file twice (S11, S12). [Task IN-1]
2. **The same purchase counted twice across routes:** a CAS and a pull of the same period, in either order and alternating, must add 0 rows; units to 4 places, a different label, a date a day apart must not create a second row. [Tasks IN-3, IN-4, IN-5, IN-14 S3 to S5, S8]
3. **A wrong guess written silently:** two near candidates, a reversal with no original, or units that disagree after import must hold or flag, never guess, and never block the rest of the import. [Tasks IN-5, IN-6, IN-10]
4. **"Not provided" erasing a known fact, or an older source overwriting a newer one:** the merge order and the personal-value encryption. [Task IN-8]
5. **A broken old link:** the migration is additive, old routes still answer with their old keys, and a failure in the new post-import step must not undo a good import. [Tasks IN-2, IN-10]

**Waits for:** nothing for IN-0 to IN-10 and IN-14's CAS-only half. IN-11 and IN-12 (stale threshold, quota) need P1-0a's `services/settings.py` (`get_setting`, `flag_enabled`) merged into `mf-candidate`; the master merge order puts P1-0a first, so cut this lane's branch after that merge or merge `batch/p1-0a` into it before IN-11. The MF Central adapter is not awaited: its input is mocked.

**Branches and folders:** integration branch `batch/p1-0b` from `mf-candidate`; Codex backend lane `batch/p1-0b-be`; red-test lane `batch/p1-0b-rt`. Worktrees `C:\Users\Dell\lanes\unifolio-p1-0b` and `C:\Users\Dell\lanes\unifolio-p1-0b-rt`. Lane: Codex-2, wave 1. Every Codex prompt carries above its code block: worker, project folder to open, branch, new or reuse.

## The adapter interface (what the MF Central adapter must supply)

The adapter (MF Central plan) builds a `ParseResult` whose rows come from `source_rows.normalise_row(SourceRow(...))` (IN-3). It must supply, and nothing else is needed:

| Field | Value the adapter passes |
|---|---|
| `route` | `"mfcentral"`; `ParseResult.file_type` is `"MFCENTRAL"`, so `imports.source_cas_type = mfcentral` |
| `txn_type` | an already mapped `TransactionType` (its own `txn_map.py`); reversals (codes ending in R) map to `TransactionType.REVERSAL` with `is_reversal=True` |
| `external_ref` | the opaque string `"<AMC>\|<folio_key>\|<userTrxnNo>"`; the importer never parses it |
| `reverses_ref` | for a reversal, the `external_ref` of the original when the pull gives it, else `None` |
| `txn_date`, `units`, `nav`, `amount` | any signs and any decimal places; `amount_includes_stamp_duty` says whether `trxnAmount` is gross (answer to question M13 still open; the importer works either way) |
| `stamp_duty`, `stt`, `tds` | the row's `stampDuty`, `sttTax` and TDS part of `totalTax` (T7) |
| `balance` | `None` always (no running balance, T3) |
| `ParseResult.statement_from` | the request's from-date (T8) |
| `ParseResult.statement_to` | the pull date |
| `ParsedScheme.close_units` | `closingBalance` per scheme (T9) |
| `ParsedScheme.facts` | `dict[str, FactDraft]` for the facts MF Central gives (IN-8 shapes), source string `mfcentral_detailed` |
| `ParseResult.raw_json` | casparser-shaped `{"folios":[{"folio","amc","schemes":[{"scheme","isin","amfi","open","close","valuation":{...},"transactions":[]}]}]}` so opening restore (`opening_restore.py`) and reconciliation work unchanged |

PAN claims (T14) need no change: the adapter fills `ParseResult.people` and `investor.pan` the way the CAS path does, from the PAN typed at the first fetch.

**Same scheme for both routes (changed 3 Dec 2026 for Scorer V2).** A scheme held through MF Central must resolve to the same `scheme_id` (ISIN plus plan plus option: Direct or Regular, Growth or IDCW) as the same scheme read from a CAS. Scorer V2 (Direct and Regular scored separately, IDCW through its Growth twin) and Explore both key on `scheme_id`, so a wrong plan or option shows the wrong score. MF Central's `planMode` and `schemeOption` are only in the summary payload and their mapping is **unverified**: the MF Central spike must check them on the first UAT payload, and IN-14's parity notes include one scheme per plan and option. The score formula itself is unaffected by the route.

## File Structure

| File | Create or modify | Responsibility |
|---|---|---|
| `backend/app/services/import_/confirm_people.py` | Modify | T10 refusal rule (`_confirm_claimed`, the `_all_rows_exist` call near line 225); `_match_rows` (line ~1048) delegates its first pass to `matching.py`; `_write_person_rows` (line ~947) writes `external_ref` and held rows; `_map_source_cas_type` (line ~716); calls `post_import.run` before the commit |
| `backend/app/services/import_/parser.py` | Modify | `NormalizedTransaction` (line ~160) gets optional `external_ref`, `route`, `stt`, `tds`, `is_reversal`, `reverses_ref`; `ParsedScheme` (line ~218) gets `facts`; `ParsedInvestor` gets `mobile`; `SOURCE_CAS_TYPE_MAP` (line ~64) gets `MFCENTRAL`; `_normalize_cas_data` (line ~405) fills the facts |
| `backend/app/services/import_/source_rows.py` | Create | `SourceRow`, `normalise_row` (T1), `TYPE_FAMILIES` |
| `backend/app/services/import_/matching.py` | Create | ID match (T2), near match (T4), reversal pairing (T6): pure functions over saved rows |
| `backend/app/services/import_/differences.py` | Create | `source_differences` writes, `held_counts`, `list_open_differences`, `resolve_difference` (T4, T5, T9) |
| `backend/app/services/import_/facts.py` | Create | `FolioFactView`, `write_fact`, `read_facts`, `fact_history`, `rollback_import_facts` |
| `backend/app/services/import_/cas_facts.py` | Create | `extract_cas_facts` (casparser dict to `FactDraft` list; used by the parser and the backfill) |
| `backend/app/services/import_/coverage.py` | Create | `latest_statement_end`, `update_coverage`, `rebuild_coverage`, `coverage_for_member`, `last_route`, sightings, `missing_folios` (T12) |
| `backend/app/services/import_/post_import.py` | Create | `run(...)`: facts, coverage, sightings, units check (T9), gap check (T11), inside one savepoint |
| `backend/app/services/import_/unknown_reasons.py` | Create | `UnknownReason`, `reason_sentence`, `unknown_reason_for` |
| `backend/app/services/mfc_quota.py` | Create | `check`, `reserve_hit`, `usage`, `available_routes` |
| `backend/app/services/import_/deletion.py` | Modify | after `restore_openings` (line ~127 to 160): rebuild coverage, roll back facts, run T9 and T11 (T13) |
| `backend/app/services/import_/crypto.py` | Modify | add `hash_text(value, key_provider)` (additive; PAN functions untouched) |
| `backend/app/services/import_/schemas.py` | Modify | `ImportConfirmResponse.held: int = 0` (line ~222; additive) |
| `backend/app/models/enums.py` | Modify | `SourceCasType.MFCENTRAL = "mfcentral"` (line ~81) |
| `backend/app/models/transaction.py`, `folio.py` | Modify | new columns (below) |
| `backend/app/models/folio_fact.py`, `member_coverage.py`, `source_difference.py`, `mfc_hit.py` | Create | tables `folio_facts`, `folio_fact_history`; `member_coverage`, `folio_sightings`; `source_differences`; `mfc_hits` |
| `backend/app/models/__init__.py` | Modify | register the four model modules |
| `backend/alembic/versions/p1_0b_source_layer.py` | Create | one unnumbered, additive migration (Claude numbers it at merge) |
| `backend/scripts/backfill_source_layer.py` | Create | one-off: coverage, sightings, units check and facts for existing members from `imports.raw_parser_output` |
| `backend/tests/services/import_/source_layer/` | Create | `builders.py`, `mfc_mock.py`, one test file per task, `test_scenarios_s1_s16.py` |
| `backend/tests/fixtures/mfcentral/*.json`, `backend/tests/fixtures/unknown_reason_sentences.json` | Create | invented MF Central payloads (Detailed shape); the sentence file both languages test against |
| `backend/tests/test_migrations.py` | Modify | add the additive check; Claude updates the literal `"0054 (head)"` at numbering |
| `backend/tests/api/test_old_link_source_layer.py` | Create | old routes still answer with old keys |
| `frontend/src/lib/unknownReasons.ts`, `unknownReasons.test.ts` | Create | Codex-RT mirror of the sentences |

New columns (all nullable or defaulted, nothing dropped): `transactions.external_ref VARCHAR`; `folios.last_seen_as_of DATE`, `last_seen_source VARCHAR`, `units_check VARCHAR` (`match | differs | not_checked`, default `not_checked`), `units_check_diff NUMERIC(14,3)`, `units_check_on DATE`.

## Task list

| Id | What | Builder | Size (days) | Gate |
|---|---|---|---|---|
| IN-0 | Branch, folders, baseline, lane check line | Claude | 0.1 | none |
| IN-1 | T10 first: newer statement with nothing new confirms (S11, S12) | Codex-BE | 0.5 | G1 |
| IN-2 | Models, unnumbered migration, old-link check | Codex-BE | 0.75 | G1, Claude numbers at merge |
| IN-3 | `SourceRow`, T1 normaliser, T15, mock adapter builder | Codex-BE | 0.5 | G1 |
| IN-4 | T2 and T3: match by ID first, count matching | Codex-BE | 0.75 | G1 |
| IN-5 | T4 and T5: near match, hold, `source_differences` | Codex-BE | 1.0 | G1 |
| IN-6 | T6: reversal pairs | Codex-BE | 0.5 | G1 |
| IN-7 | T7 and T8: tax lines, openings for both routes | Codex-BE | 0.25 | G1 |
| IN-8 | `folio_facts`, merge rules, history, CAS fact extraction | Codex-BE | 1.0 | G1 |
| IN-9 | `member_coverage`, sightings, T12 | Codex-BE | 0.5 | G1 |
| IN-10 | T9, T11, T13 and the post-import step | Codex-BE | 0.5 | G1 |
| IN-11 | Unknown reasons and the stale rule (after P1-0a) | Codex-BE | 0.25 | G1 |
| IN-12 | `mfc_quota` (after P1-0a) | Codex-BE | 0.5 | G1 |
| IN-13 | `lib/unknownReasons.ts` mirror and test | Codex-RT | 0.25 | G2 |
| IN-14 | Scenarios S1 to S16, fixtures, backfill script, parity notes | Codex-BE, Claude runs | 1.25 | G1, whole-branch Sonnet review |

Total 8.6 working days (spec: 7 to 9). Codex cannot run `TestClient`, async or Postgres tests: tests that call `start_import_session` (it uses `asyncio.run`) or a route are written, run once, reported BLOCKED if they stall, and Claude runs them. Pure unit tests (normaliser, merge, quota, unknown reasons) Codex runs itself. Backend command form: `cd backend && pytest tests/services/import_/source_layer/<file>.py -q`. No commit by a worker; the commit step below is Claude's, with explicit paths, never `git add -A`.

---

## Task IN-0: Branch, folders, baseline (Claude)

- [ ] **Step 1:** create `batch/p1-0b`, `batch/p1-0b-be`, `batch/p1-0b-rt` from `mf-candidate`; worktrees as above. Add `p1-0b` and `p1-0b-rt` `case` lines to `Docs/orchestration/wave-fe-check.sh`; run `wave-fe-check.sh p1-0b types` on the untouched lane.
- [ ] **Step 2:** baseline: run `pytest tests/services/import_/test_confirm_people.py tests/services/import_/test_coverage_gap.py tests/services/import_/test_deletion.py tests/services/import_/test_deletion_links.py tests/services/import_/test_opening_balance.py tests/services/import_/test_opening_restore.py tests/api/test_imports_routes.py tests/test_migrations.py -q`; record the counts in the execution log (these must stay green after every task).
- [ ] **Step 3:** write the Codex handoff `Docs/orchestration/2026-12-xx-p1-0b-<task>-handoff.md` per task and one `delegation-log.md` line each.

---

## Task IN-1: T10 first, a newer statement with nothing new confirms (Codex-BE)

**Files:**
- Create: `backend/app/services/import_/coverage.py` (starter: `latest_statement_end`), `backend/tests/services/import_/source_layer/builders.py`, `backend/tests/services/import_/source_layer/test_t10_newer_statement.py`
- Modify: `backend/app/services/import_/confirm_people.py` (the `_all_rows_exist` refusal in `_confirm_claimed`, near line 225)
- Test: the file above plus the existing `test_confirm_people.py` (must stay green)

**Interfaces:**
- Consumes: `ParseResult.statement_to: date | None`; `Import.statement_to_date`; `confirm_people._all_rows_exist(...) -> bool`.
- Produces: `coverage.latest_statement_end(db: Session, member_id: uuid.UUID) -> date | None` (max `statement_to_date` over the member's `CONFIRMED` imports; IN-9 later reads `member_coverage` first and falls back to this); `confirm_people._brings_newer_end(db, works: list[_PersonWork], statement_to: date | None) -> bool` (True when `statement_to` is not None and, for at least one work with a `member_id`, there is no held end date or `statement_to` is later). Builders: `make_member(db, name: str = "Rahul") -> HouseholdMember`, `cas_statement(*, start: date, end: date, rows: Sequence[tuple] = (), open_units: str = "0", cost: str = "0", close_units: str | None = None, folio: str = "1001/1", facts: dict | None = None) -> ParseResult` (one person, fund "Alpha Flexi Cap Fund - Direct Plan - Growth", ISIN `INF900A01010`, AMFI `900001`, rows are `(date, units)` or `(date, units, balance)` purchases at NAV 50; sets `statement_from`, `statement_to` and a casparser-shaped `raw_json`), `upload(db, member, result) -> ImportConfirmResponse` (patches `_fetch_nav_history`, calls `start_import_session` then `confirm_people_import`, as `_upload` does in `test_confirm_people.py`). Copy the `_user`, `_member`, `_start`, `_confirm` bodies; do not import another test module's private helpers.

- [ ] **Step 1: Write the failing tests** (`test_t10_newer_statement.py`)

```python
ROWS = [(date(2026, 5, 1), "10", "10")]

def test_newer_statement_with_nothing_new_confirms_with_zero_rows(db_session):          # S11
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))
    second = upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=ROWS))
    assert second.added == 0 and second.skipped == 1
    rec = db_session.get(Import, uuid.UUID(second.import_id))
    assert rec.statement_to_date == date(2026, 7, 31) and rec.new_transactions_count == 0
    assert latest_statement_end(db_session, me.id) == date(2026, 7, 31)

def test_same_file_twice_is_still_already_imported(db_session):                          # S12
    me = make_member(db_session, "Rahul")
    stmt = lambda: cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS)
    upload(db_session, me, stmt())
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, stmt())

def test_an_older_end_date_is_already_imported(db_session):
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=ROWS))
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))

def test_unreadable_end_date_keeps_todays_refusal(db_session):
    me = make_member(db_session, "Rahul")
    first = cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS)
    first.statement_to = None
    upload(db_session, me, first)
    again = cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS)
    again.statement_to = None
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, again)

def test_zero_row_confirm_still_writes_no_transactions(db_session):
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=ROWS))
    assert db_session.query(Transaction).count() == 1
```

- [ ] **Step 2: Run, expect FAIL.** `cd backend && pytest tests/services/import_/source_layer/test_t10_newer_statement.py -q` (BLOCKED for Codex if `asyncio.run` stalls; Claude runs). Expected: `AlreadyImportedError` raised by the second upload in the first test.
- [ ] **Step 3: Implement.** In `_confirm_claimed`, change the refusal to `... and _all_rows_exist(...) and not _brings_newer_end(db, works, parse_result.statement_to)`. `_brings_newer_end` calls `latest_statement_end` per work member. Everything after the refusal already handles 0 inserts (the `Import` row is written with `new_transactions_count = 0`, `duplicate_transactions_count = k`). Add a code comment: why the end date decides (a quiet month must move coverage, otherwise the member stays outdated forever).
- [ ] **Step 4: Run, expect PASS**, then the baseline files of IN-0 Step 2 (all green; `test_parallel_session_identical_statement_is_already_imported` and `test_already_imported_dry_run_fills_no_balances` are the ones most at risk).
- [ ] **Step 5: Commit (Claude)** `git add backend/app/services/import_/confirm_people.py backend/app/services/import_/coverage.py backend/tests/services/import_/source_layer/` then commit "IN-1: T10, newer statement with nothing new confirms".

---

## Task IN-2: Models, one unnumbered migration, the old-link check (Codex-BE; Claude numbers)

**Files:**
- Create: `backend/app/models/{folio_fact,member_coverage,source_difference,mfc_hit}.py`, `backend/alembic/versions/p1_0b_source_layer.py`, `backend/tests/services/import_/source_layer/test_models.py`, `backend/tests/api/test_old_link_source_layer.py`
- Modify: `backend/app/models/{enums,transaction,folio,__init__}.py`, `backend/app/services/import_/schemas.py`, `backend/tests/test_migrations.py`

**Interfaces (Produces, table shapes; all keys are `Uuid`):**
- `FolioFact(folio_id FK folios, fact str, state str, value JSON null, value_encrypted text null, value_hash str(64) null, reason str null, source str, as_of date, import_id FK imports null, updated_at)`; PK `(folio_id, fact)`.
- `FolioFactHistory(id, folio_id, fact, state, value JSON null, value_encrypted null, value_hash null, reason, source, as_of, import_id, superseded_at)`.
- `MemberCoverage(member_id FK household_members, source str, first_date date null, covered_to date null, last_import_id FK imports null, folios_seen int, updated_at)`; PK `(member_id, source)`; `source` is `cas | mfcentral`.
- `FolioSighting(folio_id, source, as_of date, import_id)`; PK `(folio_id, source)`.
- `SourceDifference(id, member_id, folio_id null, import_id null, kind str, row_hash str(64) null, detail JSON, created_at, resolved_at null, resolution str null)`; `kind` in `near_link | held_ambiguous | held_reversal | units_differ`; unique `(folio_id, kind, row_hash)` where `row_hash` is not null.
- `MfcHit(id, member_id, user_id, request_ref str, reserved_at datetime)`; unique `(member_id, request_ref)`.
- `transactions.external_ref`: index `uq_transactions_folio_external_ref` unique on `(folio_id, external_ref, date)` where `external_ref IS NOT NULL` (the partition key must be in a unique index on Postgres, so the matcher, not the index, guarantees one row per ID; see Conflicts, item 2); `folios.units_check` default `'not_checked'`.
- `SourceCasType.MFCENTRAL`. Migration: on Postgres `ALTER TYPE sourcecastype ADD VALUE IF NOT EXISTS 'mfcentral'` inside `op.get_context().autocommit_block()` (pattern of the benchmark migration), `ALTER TABLE transactions ADD COLUMN external_ref VARCHAR` on the partitioned parent; on SQLite `batch_alter_table`. Downgrade drops only the new tables, columns and index (the enum value stays; a note says so).

- [ ] **Step 1: Failing tests.**

```python
# test_models.py
def test_new_tables_create_and_enforce_keys(db_session):
    # insert a FolioFact twice for the same (folio, fact): IntegrityError
    # insert a SourceDifference twice with the same (folio, kind, row_hash): IntegrityError
    # insert a MfcHit twice with the same (member, request_ref): IntegrityError
def test_old_columns_default_cleanly(db_session):
    # a Folio created the old way has units_check == "not_checked" and last_seen_* is None
    # a Transaction created the old way has external_ref is None

# tests/test_migrations.py (added)
BASE_REVISION = "0054"   # Claude changes this to the previous head when numbering
def test_p1_0b_migration_is_additive_on_sqlite(tmp_path, monkeypatch):
    # alembic upgrade BASE_REVISION; PRAGMA table_info for imports, folios, transactions,
    # transaction_imports -> before; upgrade head -> after
    # assert every before column is still in after with the same type and notnull,
    # every new column has notnull == 0 or a default, and tables folio_facts, folio_fact_history,
    # member_coverage, folio_sightings, source_differences, mfc_hits exist
    # downgrade BASE_REVISION succeeds and the new tables are gone
```

```python
# tests/api/test_old_link_source_layer.py  (Claude runs; uses the `client` fixture and import_helpers)
OLD_CONFIRM_KEYS = {"added", "skipped", "import_id", "warnings", "people", "upload_group_id"}
def test_old_import_routes_answer_with_old_keys(client):
    # _authed_headers_and_member; POST /imports/parse (via helpers._parse), POST /imports/confirm,
    # GET /imports/history, DELETE /imports/{id}
    # assert OLD_CONFIRM_KEYS <= set(confirm.json()) and confirm.json()["held"] == 0
    # assert every old key of the /imports/history items is still present
```

- [ ] **Step 2: Run, expect FAIL:** `ImportError: cannot import name 'FolioFact'`; `no such table: folio_facts`.
- [ ] **Step 3: Implement** the models (SQLAlchemy 2 style as in `folio.py`; `enum_column` where an enum is used), the enum value, the schema default `held: int = 0`, the migration, and the `__init__` registration. A comment in `transaction.py` states why `external_ref` is not unique per folio alone.
- [ ] **Step 4: Run, expect PASS** (`test_models.py`, the migration test, the old-link test by Claude, then IN-0's baseline).
- [ ] **Step 5: Commit (Claude)** explicit paths of every file in this task, "IN-2: source layer tables and columns". At merge Claude numbers the migration, edits `BASE_REVISION` and the `"0054 (head)"` literal, and records `P1-0b, file, number, tables` in the ledger, adding the four tables the master ledger does not list (`folio_fact_history`, `folio_sightings`, `source_differences`, `mfc_hits`) and the three extra `folios` columns (`units_check_diff`, `units_check_on` beside `units_check`).

---

## Task IN-3: `SourceRow`, the T1 normaliser, T15 (Codex-BE)

**Files:**
- Create: `backend/app/services/import_/source_rows.py`, `backend/tests/services/import_/source_layer/mfc_mock.py`, `test_normaliser.py`, `backend/tests/fixtures/mfcentral/detailed_alpha_oct.json`
- Modify: `backend/app/services/import_/parser.py` (`NormalizedTransaction`, `SOURCE_CAS_TYPE_MAP`), `confirm_people._map_source_cas_type` (via the map only)

**Interfaces:**
- Consumes: `app.core.decimal_utils.quantize_amount` and `quantize_units` (both half up), `models.folio.normalise_folio_key`.
- Produces: `SourceRow` (frozen dataclass; fields exactly as in "The adapter interface") and `normalise_row(row: SourceRow) -> NormalizedTransaction`. Rules: `units = quantize_units(abs(units))`, `amount = quantize_amount(abs(amount) - (stamp_duty if row.amount_includes_stamp_duty else 0))`, `nav` unchanged, `balance` passed through (`None` for `mfcentral`), `txn_type` unchanged (direction is the type), `external_ref`, `route`, `stt`, `tds`, `is_reversal`, `reverses_ref` copied. `TYPE_FAMILIES: tuple[frozenset[TransactionType], ...]` = `({PURCHASE, PURCHASE_SIP, SWITCH_IN}, {REDEMPTION, SWITCH_OUT})` (used by IN-5). `NormalizedTransaction` gains defaults `external_ref=None, route="cas", stt=None, tds=None, is_reversal=False, reverses_ref=None`; existing callers are untouched. `mfc_mock.mfc_result(payload: dict) -> ParseResult` builds a `ParseResult` from an invented MF Central Detailed payload the way the adapter must (keys `closingBalance`, `userTrxnNo`, `trxnDate`, `trxnAmount`, `trxnUnits`, `trxnNav`, `sttTax`, `stampDuty`, `totalTax`, `nomineeStatus`, `kycStatus`, `email`, `taxStatus`, `fromDate`, `toDate`).

- [ ] **Step 1: Failing tests.**

```python
def row(**kw):  # SourceRow with Alpha fund defaults, purchase, amount 5000.00, units 10.000
def test_units_four_places_round_half_up_to_three():
    assert normalise_row(row(units=Decimal("10.0005"))).units == Decimal("10.001")
def test_outflow_signs_become_positive_and_type_keeps_direction():
    n = normalise_row(row(txn_type=TransactionType.REDEMPTION, units=Decimal("-4.000"), amount=Decimal("-2000.00")))
    assert (n.units, n.amount, n.txn_type) == (Decimal("4.000"), Decimal("2000.00"), TransactionType.REDEMPTION)
def test_amount_is_net_of_stamp_duty_when_the_source_sends_gross():
    n = normalise_row(row(amount=Decimal("5000.25"), stamp_duty=Decimal("0.25"), amount_includes_stamp_duty=True))
    assert n.amount == Decimal("5000.00") and n.stamp_duty == Decimal("0.25")
def test_amount_unchanged_when_already_net():
    assert normalise_row(row(amount=Decimal("5000.00"), stamp_duty=Decimal("0.25"))).amount == Decimal("5000.00")
def test_mfcentral_row_has_no_balance_and_keeps_its_ref():
    n = normalise_row(row(route="mfcentral", external_ref="ALPHA|1001/1|U1", balance=None))
    assert n.balance is None and n.external_ref == "ALPHA|1001/1|U1" and n.route == "mfcentral"
def test_cas_and_mfcentral_of_the_same_purchase_get_the_same_key():
    cas = normalise_row(row(route="cas", units=Decimal("10.000"), balance=Decimal("10.000")))
    mfc = normalise_row(row(route="mfcentral", units=Decimal("10.0004"), amount=Decimal("5000.001")))
    assert (cas.txn_date, cas.amount, cas.units, cas.txn_type) == (mfc.txn_date, mfc.amount, mfc.units, mfc.txn_type)
def test_folio_numbers_with_spaces_are_one_key():                       # T15
    assert normalise_folio_key("12345678 / 90") == normalise_folio_key("12345678/90")
def test_source_cas_type_maps_mfcentral():
    assert source_cas_type_from_file_type("MFCENTRAL") == "mfcentral"
def test_mfc_mock_result_has_no_balance_and_from_date_as_statement_start():
    res = mfc_result(load("detailed_alpha_oct.json"))
    assert all(t.balance is None for t in res.transactions) and res.statement_from == date(2026, 4, 1)
```

- [ ] **Step 2: Run, expect FAIL:** `ModuleNotFoundError: app.services.import_.source_rows`.
- [ ] **Step 3: Implement** the dataclass, `normalise_row`, the new defaults, the map entry. Folio-number check-digit handling is not built (question open with MF Central, Conflicts item 8); T15 stays whitespace removal and ISIN-then-AMFI identity, both already live.
- [ ] **Step 4: Run, expect PASS**, then `pytest tests/services/import_/test_parser.py -q`.
- [ ] **Step 5: Commit (Claude)** explicit paths, "IN-3: SourceRow and the shared normaliser".

---

## Task IN-4: T2 and T3, match by ID first, count matching (Codex-BE)

**Files:**
- Create: `backend/app/services/import_/matching.py`, `test_match_by_ref.py`
- Modify: `confirm_people.py` (`_match_rows`, `MatchResult`, the insert loop in `_write_person_rows`)

**Interfaces:**
- Consumes: `NormalizedTransaction.external_ref`, `Transaction.external_ref`.
- Produces: `matching.match_by_ref(db: Session, folio_id: uuid.UUID, rows: list[NormalizedTransaction]) -> tuple[list[tuple[NormalizedTransaction, Transaction]], list[NormalizedTransaction]]` (rows whose ref a saved row of that folio holds, with that row; and the rest). `MatchResult` gains `ref_stamps: list[tuple[Transaction, str]]` (saved rows that matched by key and should receive the incoming ref). `_match_rows` order: (1) `match_by_ref`, linked and not inserted; (2) the existing key and balance matcher on the rest; any matched saved row with `external_ref is None` and an incoming ref gets it (stamped, never overwritten: a different non-null ref is not a match, it is passed on to IN-5). The insert loop writes `external_ref=norm.external_ref`.

- [ ] **Step 1: Failing tests** (confirm-path tests; Claude runs).

```python
def test_row_with_a_known_ref_matches_even_if_the_value_is_restated(db_session):         # T2
    # CAS-free: mfc pull A: one purchase ref U1 amount 5000.00 units 10.000
    # pull B: same ref U1 but units restated 10.001 -> added 0, the saved row is linked to both imports
def test_cas_row_gains_the_ref_when_an_mfc_row_matches_it_by_key(db_session):            # T2
    # CAS first (balance 10), then mfc pull with the same purchase ref U1: added 0;
    # the saved row.external_ref == "ALPHA|1001/1|U1"; a third pull restating units by 0.001 still adds 0
def test_two_equal_sip_instalments_on_one_day_are_counted_not_merged(db_session):        # T3, S9
    # mfc pull with two rows, refs U1 and U2, same date, amount, units -> added 2, occurrences [1, 2]
    # the same pull again -> already imported; a CAS with the two rows (balances 10, 20) after it -> added 0
def test_same_ref_never_inserted_twice_in_one_folio(db_session):
    # a pull listing ref U1 twice inserts one row
```

- [ ] **Step 2: Run, expect FAIL** (`added == 1` where 0 is expected).
- [ ] **Step 3: Implement.** Keep the existing `pending` bookkeeping so same-confirm rows are seen (autoflush is off).
- [ ] **Step 4: Run, expect PASS**, then `pytest tests/services/import_/test_confirm_people.py -q`.
- [ ] **Step 5: Commit (Claude)** "IN-4: match by ID first".

---

## Task IN-5: T4 and T5, a near match is linked, an unclear one is held (Codex-BE)

**Files:**
- Create: `backend/app/services/import_/differences.py`, `test_near_match.py`, `test_held_rows.py`
- Modify: `matching.py`, `confirm_people.py` (`_match_rows`, `_write_person_rows`, response `held`)

**Interfaces:**
- Consumes: `TYPE_FAMILIES`, `SourceDifference`.
- Produces: `matching.near_candidates(saved: list[Transaction], row: NormalizedTransaction, taken: set[uuid.UUID]) -> list[Transaction]` (saved rows of the folio, not opening rows, not in `taken` (matched exactly by another incoming row), with the same units and amount, not holding a different non-null `external_ref`, and either (type differs but both in one `TYPE_FAMILIES` set) or `abs(date - row.txn_date) <= 3 days`). `MatchResult.near_linked: list[tuple[NormalizedTransaction, Transaction]]` and `MatchResult.held: list[NormalizedTransaction]`. Rule: exactly one candidate means link it (the saved row keeps its type; it gets the ref if it has none; `differences.log_near_link(db, member_id, folio_id, import_id, row, saved)` writes kind `near_link`); two or more means T5: every would-be insert of that folio in this import is held, nothing of it is written, the rest of the import goes in. `differences.hold_rows(db, member_id, folio_id, import_id, rows, kind) -> int` stores each row as `detail = {"rows": [<row fields without any PAN>], "candidates": [saved row ids]}` with `row_hash = sha256` of (folio, date, amount, units, type, ref), skipping a hash already open (so a repeat pull does not hold twice). `differences.held_counts(db, folio_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, int]`; `differences.list_open_differences(db, member_id: uuid.UUID | None = None, kind: str | None = None) -> list[SourceDifference]`; `differences.resolve_difference(db, difference_id: uuid.UUID, *, action: Literal["add", "link", "discard"], link_to: uuid.UUID | None = None, actor: str) -> None` (the Admin queue, P1-ad-2, calls it: `add` writes the held rows as new, `link` links them to `link_to`, `discard` drops them; all set `resolved_at` and `resolution`). `PersonConfirmResult` and `ImportConfirmResponse` gain `held` counts (default 0).

- [ ] **Step 1: Failing tests.**

```python
def test_unique_near_match_by_label_is_linked_not_added(db_session):                     # T4, S8
    # CAS: purchase_sip 10.000 for 5000.00 on 5 Jan; pull: same units and amount typed purchase
    # -> added 0, saved row keeps type purchase_sip, one source_differences row kind near_link
def test_unique_near_match_a_day_apart_is_linked(db_session):                            # S8
    # CAS purchase on 5 Jan; pull: same units and amount dated 6 Jan -> added 0
def test_near_match_beyond_three_days_is_a_new_row(db_session):
    # pull dated 9 Jan -> added 1, no difference row
def test_two_near_candidates_hold_the_folios_new_rows(db_session):                       # T5, S8
    # two saved purchases of 10.000 / 5000.00 on 4 Jan and 6 Jan, no refs; pull has one such row on 5 Jan
    # plus a clear new row on 20 Jan for the same folio -> added 0, held 2, both held, kind held_ambiguous
    # another folio of the same pull is written normally
    assert held_counts(db_session, [folio.id]) == {folio.id: 2}
def test_repeat_pull_does_not_hold_the_same_rows_twice(db_session):
    # the same pull again -> still 2 open differences, not 4
def test_resolve_add_writes_the_held_rows(db_session):
    resolve_difference(db_session, diff.id, action="add", actor="ops")
    # transactions grows by the held rows; resolved_at is set; held_counts is 0
def test_resolve_discard_writes_nothing(db_session):
    # transactions unchanged; resolution == "discard"
def test_held_rows_hold_no_pan_or_name(db_session):
    # json.dumps(diff.detail) contains no PAN pattern and no member name
```

- [ ] **Step 2: Run, expect FAIL:** `added == 1` for the near match; `ImportError: differences`.
- [ ] **Step 3: Implement.** Exact-key matching has priority over near matching (a near match is considered only for incoming rows the key matcher could not place).
- [ ] **Step 4: Run, expect PASS** then `pytest tests/services/import_/test_confirm_people.py -q`.
- [ ] **Step 5: Commit (Claude)** "IN-5: near match and held rows".

---

## Task IN-6: T6, reversals travel in pairs (Codex-BE)

**Files:**
- Modify: `matching.py`, `confirm_people.py` (`_match_rows`)
- Test: `test_reversal_pairs.py`

**Interfaces:**
- Produces: `matching.pair_reversals(rows: list[NormalizedTransaction], saved: list[Transaction]) -> tuple[list[NormalizedTransaction], list[NormalizedTransaction]]` returning `(complete, orphans)`. An incoming reversal (`is_reversal`, or `txn_type == REVERSAL`) is complete when its original is found: by `reverses_ref` among incoming or saved refs, else by same folio, the same units and amount, and an earlier or same date among incoming or saved rows. A complete pair is kept as is (both rows written or linked); an orphan reversal is held through `differences.hold_rows(..., kind="held_reversal")`; a reversal whose original was held in this import is held too. Never drop half a pair.

- [ ] **Step 1: Failing tests.**

```python
def test_reversal_with_its_original_in_the_same_file_is_kept_together(db_session):       # S13
    # pull: purchase ref U1 and reversal ref U2 reverses_ref U1 -> added 2
def test_reversal_whose_original_was_saved_by_the_other_route_is_complete(db_session):   # S13
    # CAS saved the purchase; the pull brings the reversal with reverses_ref pointing at the CAS row's
    # key-matched twin -> added 1, held 0
def test_reversal_with_no_original_is_held(db_session):                                  # T6, S13
    # pull with only the reversal -> added 0, held 1, kind held_reversal
def test_held_original_holds_its_reversal(db_session):
    # the original is ambiguous (two near candidates) -> both rows held, none written
def test_cas_reversal_row_still_imports_as_today(db_session):
    # a CAS with purchase and REVERSAL rows imports both (existing behaviour kept)
```

- [ ] **Step 2: Run, expect FAIL.** **Step 3: Implement.** **Step 4: Run, expect PASS** (plus `test_confirm_people.py`). **Step 5: Commit (Claude)** "IN-6: reversal pairs".

---

## Task IN-7: T7 and T8, tax lines and opening balances for both routes (Codex-BE)

**Files:**
- Modify: `confirm_people.py` (`_match_rows` fill logic, one named seam `_write_tds`)
- Test: `test_tax_lines_and_openings.py`

**Interfaces:**
- Produces: a matched row gains a missing `stamp_duty` from either route and never loses or lowers one (extends today's fill in `_match_rows`, which is balance-path and count-path only, to the ref path and the near path). `confirm_people._write_tds(db, folio, norm, import_rec) -> None`: a no-op seam. The `tds` amount stays on `NormalizedTransaction`; persisting it as its own type is P2-a's task (rule T7, item 07), so today a TDS line stays `TransactionType.MISC`, as the CAS does. `stt` likewise rides on the row and is not stored (STT as its own row type already exists for CAS lines and is not changed). Openings: no code change; the tests pin that `_apply_opening_rule` works with an adapter-supplied `statement_from`.

- [ ] **Step 1: Failing tests.**

```python
def test_matched_row_gains_stamp_duty_from_either_route(db_session):                      # T7
    # CAS row without stamp duty, pull row with stampDuty 0.25 and the same key -> saved.stamp_duty == 0.25
def test_matched_row_never_loses_stamp_duty(db_session):
    # saved 0.25, incoming None -> still 0.25; incoming 0.10 -> still 0.25
def test_tds_amount_is_carried_but_not_stored_yet(db_session):
    # normalised row tds == Decimal("12.00"); no Transaction column or row holds it; the _write_tds seam is called once
def test_pull_start_date_makes_the_opening_lot_of_the_earlier_start(db_session):          # T8
    # CAS from 1 Apr 2026 with an opening lot; then a since-inception pull (statement_from 2018-01-01) with
    # real purchases before 1 Apr 2026 -> the opening row is removed, real rows exist, units sum equals close_units
def test_opening_lot_is_never_matched_to_a_real_row(db_session):                          # T8
    # opening 100 units dated 1 Apr; a pull purchase of 100.000 units dated 1 Apr with equal amount is a NEW row
def test_orphan_stamp_duty_line_is_still_dropped_as_today(db_session):
    # unit-less stamp line with no purchase to attach to adds nothing (unchanged; see Conflicts item 4)
```

- [ ] **Step 2 to 5:** run expect FAIL (the first and third); implement; run expect PASS (plus `test_opening_balance.py`, `test_opening_restore.py`); Claude commits "IN-7: tax lines and openings".

---

## Task IN-8: `folio_facts`, the merge rules, history, CAS extraction (Codex-BE)

**Files:**
- Create: `backend/app/services/import_/facts.py`, `cas_facts.py`, `test_facts_merge.py`, `test_cas_facts.py`
- Modify: `crypto.py` (`hash_text`), `parser.py` (`ParsedScheme.facts`, `ParsedInvestor.mobile`, `_normalize_cas_data`)

**Interfaces:**
- Consumes: `encrypt_bytes`, `decrypt_bytes`, `hash_text`, the `FolioFact` and `FolioFactHistory` models.
- Produces (as the contracts fix, with `uuid.UUID` ids):
  - `FACTS: tuple[str, ...]` (the twelve names), `PERSONAL_FACTS = {"nominee", "email", "mobile"}`, `SOURCES = ("cas_cams", "cas_kfintech", "mfcentral_detailed", "mfcentral_summary")`, `RICHNESS: dict[str, list[str]]` (richest first): `kyc`, `pan_kyc`, `tax_status`, `lien`, `units_available`, `redeem_allowed`, `switch_allowed` rank MF Central above CAS; `nominee`, `registrar`, `email`, `mobile` rank CAS above MF Central; `arn` ranks them equal.
  - `FactDraft(fact: str, value: Any | None, state: Literal["known","unknown"], reason: str | None)`.
  - `write_fact(db: Session, *, folio_id: uuid.UUID, fact: str, value: Any | None, state: Literal["known","unknown"], reason: str | None, source: str, as_of: date, import_id: uuid.UUID | None) -> FolioFact`. Order: (1) no row: insert. (2) new `as_of` older than the stored one: ignore, return the stored row. (3) new state unknown and stored known: ignore ("not provided never erases"). (4) later `as_of`: replace, and when the stored value was known and differs, copy the old row to `FolioFactHistory` first (a contradiction keeps its history). (5) equal `as_of`: replace only if the new source ranks strictly richer in `RICHNESS[fact]`; an equal rank keeps the stored row. (6) unknown over unknown: keep the newer reason.
  - `FolioFactView(fact, state, value, reason, source, as_of, updated_at, import_id)` (`value` is decrypted for personal facts; the stored row keeps `value` plain only for `{"registered": bool}` of `nominee`, everything else encrypted with `value_hash` set from the canonical JSON text); `read_facts(db, folio_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, dict[str, FolioFactView]]` (a folio with no facts gets `{}`); `fact_history(db, folio_id: uuid.UUID, fact: str) -> list[FolioFactView]` (newest first; P1-b's "MF Central now shows no nominee for this folio, 28 Nov" line reads it); `rollback_import_facts(db, import_ids: Sequence[uuid.UUID]) -> int` (for a deleted import: each fact it wrote goes back to its newest history entry, or is removed when there is none).
  - Nominee shape: `{"registered": bool, "names": list[str] | None}`; an MF Central yes or no with no names is stored `state="known"`, `reason="only_yes_no"`.
  - `cas_facts.extract_cas_facts(folio: dict, scheme: dict, investor: dict, *, statement_to: date | None) -> list[FactDraft]` from a casparser-shaped dict (`KYC`, `PANKYC`, `nominees`, `rta`, `advisor` ARN, the investor `email` and `mobile`): empty nominees give `unknown` + `blank_in_statement`; an absent field gives no draft ("not provided"); the registrar is `cams` or `kfintech` from `rta`.

- [ ] **Step 1: Failing tests** (pure unit tests on the SQLite `db_session`; Codex runs them).

```python
def test_newest_wins_whatever_the_source(db_session):
    write(kyc="ok", source="mfcentral_detailed", as_of=date(2026, 11, 28)); write(kyc="not_ok", source="cas_cams", as_of=date(2026, 12, 1))
    assert read(folio)["kyc"].value == "not_ok"
def test_same_date_richer_source_wins_for_kyc_mfc_over_cas(db_session): ...
def test_same_date_cas_wins_for_nominee_names(db_session):
    # CAS {"registered": True, "names": ["Priya"]} and MFC {"registered": True, "names": None} same date -> names stay
def test_older_as_of_never_overwrites(db_session): ...
def test_unknown_never_overwrites_known(db_session):
    # known email on 1 Nov; unknown/not_in_source on 28 Nov -> still known
def test_unknown_is_stored_with_its_reason_when_nothing_is_known(db_session): ...
def test_contradiction_is_replaced_and_the_old_value_kept(db_session):
    # CAS names ["Priya"] on 31 Oct; MFC registered False on 28 Nov (later) -> value False; fact_history has the names
def test_personal_facts_are_encrypted_at_rest(db_session):
    # raw FolioFact row: value_encrypted set, "Priya" not in str(row.value), value_hash == hash_text(canonical)
def test_two_equal_values_have_equal_hashes_and_different_values_differ(db_session): ...
def test_rollback_restores_the_previous_value(db_session): ...
def test_read_facts_returns_empty_dict_for_a_folio_with_none(db_session): ...
# test_cas_facts.py
def test_extracts_kyc_nominee_registrar_email_mobile_from_a_casparser_dict(): ...
def test_empty_nominees_is_unknown_blank_in_statement(): ...
def test_missing_field_gives_no_draft(): ...
```

- [ ] **Step 2: Run, expect FAIL** (`ModuleNotFoundError: facts`). **Step 3: Implement** (comment the merge order in the file: the why of rule 3 is the spec's "not provided never erases"). In the parser, fill `ParsedScheme.facts` and `ParsedInvestor.mobile` from `data` with `extract_cas_facts`; no behaviour changes for callers that ignore them. **Step 4: Run, expect PASS** (plus `test_parser.py`). **Step 5: Commit (Claude)** "IN-8: folio facts, merge and CAS extraction".

---

## Task IN-9: `member_coverage`, sightings, T12 (Codex-BE)

**Files:**
- Modify: `coverage.py` (starter from IN-1)
- Test: `test_coverage.py`

**Interfaces:**
- Produces: `source_of(import_rec: Import) -> Literal["cas", "mfcentral"] | None` (cams and kfintech to `cas`; manual markers to `None`); `update_coverage(db, member_id: uuid.UUID, import_rec: Import) -> None` (upsert of the member's row for that source: `first_date` = earliest row or opening date linked to that source's imports, `covered_to` = the later of the stored value and `import_rec.statement_to_date` (or `confirmed_at` date when unreadable), `last_import_id`, `folios_seen` = distinct folios of that import); `rebuild_coverage(db, member_id) -> None` (recompute both sources from the remaining imports, used after deletion; removes a source row with no imports left); `coverage_for_member(db, member_id: uuid.UUID) -> list[MemberCoverageView]` (`source`, `first_date`, `covered_to`, `last_import_id`, `folios_seen`; sorted `cas` then `mfcentral`); `last_route(db, member_id) -> Literal["cas", "mfcentral"] | None` (the source with the latest `covered_to`; ties go to the later `updated_at`); `latest_statement_end(db, member_id)` now reads `max(covered_to)` over `member_coverage` and falls back to the IN-1 query when the member has no row (members not yet backfilled). `record_sightings(db, import_rec, folio_ids: Sequence[uuid.UUID]) -> None` (upserts `folio_sightings` for `(folio, source)` and sets `folios.last_seen_as_of`, `last_seen_source`; a folio is never closed or deleted by a missing sighting). `missing_folios(db, member_id: uuid.UUID, *, source: Literal["cas", "mfcentral"]) -> list[MissingFolio]` where `MissingFolio(folio_id, last_seen_as_of, seen_by: list[str])`: folios whose sighting for `source` is older than that source's latest `covered_to` while at least one earlier sighting for the same source exists; never compares across sources, and never reports a folio that only the other source ever saw.

- [ ] **Step 1: Failing tests.**

```python
def test_coverage_moves_to_the_latest_end_date_per_source(db_session): ...                   # S11, T10
def test_first_date_is_the_earliest_row_or_opening_we_hold(db_session): ...
def test_coverage_is_kept_per_source_for_a_mixed_member(db_session):
    # CAS to 31 Oct, pull to 28 Nov -> two rows; last_route == "mfcentral"
def test_rebuild_after_deleting_the_newest_import_goes_back(db_session): ...
def test_zero_row_confirm_updates_coverage(db_session): ...                                   # T10 path
def test_missing_folio_check_compares_like_with_like(db_session):                             # T12, S7
    # CAS (email) saw folios 1001/1 and 1002/1 on 31 Oct; a later CAS shows only 1001/1 -> 1002/1 reported with seen_by ["cas"]
def test_a_pull_that_lacks_a_cas_folio_is_not_a_missing_folio(db_session):                    # S7
    # folio only the CAS saw; the pull omits it -> missing_folios(source="mfcentral") == []
def test_a_missing_folio_is_not_closed_or_deleted(db_session):
    # the folio and its rows still exist; last_seen_source == "cas"
def test_latest_statement_end_falls_back_without_a_coverage_row(db_session): ...
```

- [ ] **Step 2 to 5:** run expect FAIL; implement; run expect PASS (plus IN-1's file); Claude commits "IN-9: member coverage, sightings, missing folios".

---

## Task IN-10: T9, T11, T13 and the post-import step (Codex-BE)

**Files:**
- Create: `backend/app/services/import_/post_import.py`, `test_units_check.py`, `test_post_import.py`
- Modify: `confirm_people.py` (`_confirm_claimed`: one call before the commit), `deletion.py` (`_delete_imports`, after `restore_openings`)

**Interfaces:**
- Consumes: `facts.write_fact`, `coverage.update_coverage`, `coverage.record_sightings`, `coverage_gap.evaluate_folio_coverage_gaps`, `dashboard.holdings._process_folio_lots`, `reconciliation.cas_closings` (reads a closing from the casparser-shaped `raw_parser_output`, which the adapter also writes).
- Produces: `post_import.units_check(db, folio: Folio, closing_units: Decimal | None, as_of: date | None) -> Literal["match", "differs", "not_checked"]` (our units are the lot replay `_process_folio_lots(rows)[0]`; `closing_units` None gives `not_checked`; absolute difference above `Decimal("0.001")` gives `differs`, sets `folios.units_check`, `units_check_diff`, `units_check_on`, and opens a `source_differences` row `units_differ` unless one is open for that folio; a later match sets `match` and resolves the open row; it never raises and never blocks). `post_import.run(db, *, member: HouseholdMember, import_rec: Import, parsed_schemes: list[ParsedScheme], folios_by_key: dict, statement_to: date | None, source: str) -> list[str]` (returns warning strings). Inside it: `update_coverage` and `record_sightings` run first and outside the savepoint (a failure there fails the confirm: freshness depends on them); then, inside `db.begin_nested()`, facts (`write_fact` for each `ParsedScheme.facts` entry and the investor email and mobile, `as_of = statement_to`), `units_check` per folio from `ParsedScheme.close_units`, and `evaluate_folio_coverage_gaps` per folio (T11). An exception inside the savepoint is logged with the exception class only (no value, no PAN), the savepoint is rolled back, and `["We couldn't update folio details for this statement. Your transactions were saved."]` is returned and shown in `ImportConfirmResponse.warnings`. T13: after `restore_openings` in `_delete_imports`, call `coverage.rebuild_coverage`, `facts.rollback_import_facts(db, import_ids)`, and for each remaining folio `units_check` against the closing of the member's newest remaining import (`cas_closings(raw)`), then `evaluate_folio_coverage_gaps` (already there).

- [ ] **Step 1: Failing tests.**

```python
def test_units_that_disagree_by_0_012_are_flagged_and_do_not_block(db_session):            # T9, S14
    # statement close_units 10.012 while rows sum to 10.000 -> response.added == 1 (not blocked);
    # folio.units_check == "differs", units_check_diff == Decimal("0.012"); one open source_differences units_differ
def test_a_difference_of_exactly_0_001_matches(db_session): ...
def test_no_closing_balance_is_not_checked(db_session): ...
def test_a_later_import_that_agrees_resolves_the_difference(db_session): ...
def test_gap_check_runs_after_every_import_not_only_after_deletion(db_session):             # T11
    # mixing: a pull's redemption before any purchase is known sets folio.has_coverage_gap right after the confirm
def test_a_failing_facts_write_does_not_undo_the_import(db_session, monkeypatch):
    # monkeypatch facts.write_fact to raise -> transactions saved, coverage updated, warning present, units_check untouched
def test_coverage_failure_fails_the_confirm_and_writes_nothing(db_session, monkeypatch): ...
def test_deleting_the_cas_after_a_pull_keeps_the_pulls_rows(db_session):                    # T13, S15
    # S3 setup then delete the CAS import -> 0 transactions lost; coverage rebuilt to the pull; units_check re-run
def test_deleting_an_import_rolls_back_its_facts(db_session): ...
```

- [ ] **Step 2 to 5:** run expect FAIL; implement; run expect PASS (plus `test_deletion.py`, `test_deletion_links.py`, `test_coverage_gap.py`); Claude commits "IN-10: units check, gap check after every import, deletion extension".

---

## Task IN-11: Unknown reasons and the stale rule (Codex-BE, after P1-0a)

**Files:**
- Create: `backend/app/services/import_/unknown_reasons.py`, `backend/tests/fixtures/unknown_reason_sentences.json`, `test_unknown_reasons.py`

**Interfaces:**
- Consumes: `services.settings.get_setting(db, key, default, *, on=None)` (P1-0a), `read_facts`, `coverage_for_member`.
- Produces (contract names): `UnknownReason` (`str` enum, the seven codes) and `reason_sentence(reason: UnknownReason, **ctx: str) -> str`. Sentences (one copy; `ctx` keys in braces): `not_in_source`: "Your CAS doesn't show {fact_label}. MF Central does."; `only_yes_no`: "MF Central shows a nominee is registered but not their name."; `blank_in_statement`: "Your CAS of {date} left this blank for this folio."; `summary_statement`: "A summary CAS lists holdings only, no transactions or nominees."; `folio_not_seen`: "This folio wasn't in your MF Central fetch, so we only have what your CAS showed."; `stale`: "Last seen {date} in your {source}. It may have changed."; `history_incomplete`: "Your statement starts in {month_year}, so we don't know when units held before then were bought." Where MF Central is the only source that gives the fact, the flag-off form is "Only MF Central shows this. Coming soon." (`not_in_source` with `ctx["flag"] == "off"`). New: `unknown_reason_for(db, *, member_id: uuid.UUID, folio_id: uuid.UUID | None, fact: str, now: datetime) -> UnknownReason | None` (None when the fact is known and fresh): member's imports all summary gives `summary_statement`; the fact has a stored reason (`blank_in_statement`, `only_yes_no`) returns it; a fact no route the member used can give (`SOURCE_CAPABILITY[source]` table in the file: CAS gives no `lien`, `units_available`, `redeem_allowed`, `switch_allowed`, `tax_status`; MF Central Y or N gives no nominee names) gives `not_in_source`; known and older than `get_setting(db, "facts.stale_months", 6)` months gives `stale`; the folio has an opening lot and no real purchase before it gives `history_incomplete`. The setting key `facts.stale_months` is new (default 6); Claude adds it to the contracts file. The sentence file is a JSON map `{code: sentence_with_placeholders}` that the test asserts equal to `reason_sentence` output for every code, and that IN-13 reads.

- [ ] **Step 1: Failing tests:** one per reason with exact sentence; `test_stale_threshold_comes_from_the_setting` (set 3 and a 4-month-old value is stale); `test_summary_only_member_gets_summary_statement` (also S1 and S2 reasons: CAS-only `lien` gives `not_in_source`; MFC-only `nominee` names give `only_yes_no`); `test_no_sentence_contains_pp_or_em_dash_or_na`. **Step 2:** expect FAIL. **Step 3:** implement. **Step 4:** expect PASS. **Step 5:** Claude commits "IN-11: unknown reasons".

---

## Task IN-12: `mfc_quota` (Codex-BE, after P1-0a)

**Files:**
- Create: `backend/app/services/mfc_quota.py`, `test_mfc_quota.py`, one Postgres-only test in `backend/tests/functional_postgres/test_mfc_quota_concurrency.py` (Claude runs)

**Interfaces:**
- Consumes: `get_setting`, `flag_enabled(db, "mfcentral", account_id=...)`, `MfcHit`.
- Produces: `QuotaAnswer(kind: Literal["allowed","wait_until","budget_low","budget_spent","off"], wait_until: date | None, used: int, limit: int, can_pull: bool)` (`can_pull` is True for `allowed` and `budget_low`); `check(db: Session, member_id: uuid.UUID, now: datetime | None = None) -> QuotaAnswer` with precedence `off`, `budget_spent`, `wait_until`, `budget_low`, `allowed`; `reserve_hit(db, member_id: uuid.UUID, request_ref: str, now: datetime | None = None) -> MfcHit` (re-checks, raises `QuotaRefused(answer)` when `can_pull` is False, takes a row lock on the member, and returns the existing hit for the same `request_ref`, so a double press adds nothing); `usage(db, now: datetime | None = None) -> QuotaUsage(used, limit, warn_levels_crossed: list[int], by_day: dict[date, int], by_member: dict[uuid.UUID, int])` (the Admin panel's counter and the 70 and 90 percent mails read it; sending the mail is not this plan's job); `available_routes(db, member_id, now=None, *, mfc_responding: bool = True) -> list[Literal["cas","mfcentral"]]` (the member's `last_route` first; `mfcentral` is listed only when `check(...).can_pull` and `mfc_responding`; `cas` is always listed). Settings keys, all read through `get_setting` with these placeholder defaults (owner decision, Conflicts item 6): `mfc.quota.member_pulls` 2, `mfc.quota.member_period_days` 30, `mfc.quota.family_pulls_per_month` 6, `mfc.quota.yearly_budget` 12500, `mfc.quota.warn_levels_pct` `[70, 90]`, `mfc.quota.reserve` 500, `mfc.quota.year_start` `"01-01"`. `limit = yearly_budget - reserve`. `budget_spent`: `used >= limit`; `budget_low`: `used >= limit * 90 / 100` (the higher warning level); `wait_until`: the member's oldest hit in the window plus `member_period_days`, or the first day of next month for the family cap, whichever is later.

- [ ] **Step 1: Failing tests.**

```python
def test_flag_off_answers_off(db_session): ...                                              # S16
def test_allowed_when_under_every_limit(db_session): ...
def test_member_cap_gives_wait_until_the_oldest_hit_plus_the_period(db_session):
    # two hits on 1 and 3 Dec, cap 2, period 30 -> wait_until == date(2026, 12, 31)
def test_family_cap_gives_wait_until_the_first_of_next_month(db_session): ...
def test_budget_low_still_allows_a_pull(db_session): ...
def test_budget_spent_refuses(db_session): ...
def test_changing_a_setting_changes_the_answer_at_once(db_session):
    # raise mfc.quota.member_pulls with a new effective_from -> the same member goes from wait_until to allowed
def test_reserve_hit_twice_with_one_ref_is_one_hit(db_session): ...
def test_abandoned_qr_still_counts(db_session): ...        # a reserved hit never expires
def test_reserve_hit_refused_when_not_allowed(db_session): ...
def test_available_routes_follow_the_members_own_route_then_the_other(db_session): ...      # S5
def test_available_routes_falls_back_to_cas_when_off_over_limit_or_down(db_session):          # S16
    assert available_routes(db_session, member.id, mfc_responding=False) == ["cas"]
def test_usage_lists_hits_by_day_and_member_and_warn_levels(db_session): ...
# functional_postgres: two threads reserve the last allowed hit with different refs -> one succeeds, one QuotaRefused
```

- [ ] **Step 2 to 5:** expect FAIL (`ModuleNotFoundError`); implement; expect PASS; Claude commits "IN-12: MF Central quota".

---

## Task IN-13: `lib/unknownReasons.ts` mirror (Codex-RT)

**Files:**
- Create: `frontend/src/lib/unknownReasons.ts`, `frontend/src/lib/unknownReasons.test.ts`
- Read: `backend/tests/fixtures/unknown_reason_sentences.json` (copied once into `frontend/src/lib/__fixtures__/unknownReasonSentences.json` by Claude; the vitest file imports the copy)

**Interfaces:**
- Produces: `type UnknownReason = "not_in_source" | "only_yes_no" | "blank_in_statement" | "summary_statement" | "folio_not_seen" | "stale" | "history_incomplete"`; `unknownReasonSentence(reason: UnknownReason, ctx?: Record<string, string>): string`; `UNKNOWN_REASON_ACTIONS: Record<UnknownReason, { label: string; flagOffLabel?: string } | null>` with the spec's actions ("Fetch from MF Central" with flag-off text "Only MF Central shows this. Coming soon.", "Add a detailed CAS to see names", "Ask CAMS", "Upload a detailed CAS", `null` for `folio_not_seen`, "Update", "Upload a full-history CAS"). No `Intl`, no `console`, no `any`.

- [ ] **Step 1: failing test** asserting each sentence equals the fixture entry after placeholder substitution, that `{date}` placeholders are replaced from `ctx`, and that no sentence contains " pp" or "N/A". **Step 2:** `wsl.exe bash Docs/orchestration/wave-fe-check.sh p1-0b-rt test lib/unknownReasons.test.ts`, expect FAIL (`Failed to resolve import "./unknownReasons"`). **Step 3:** implement. **Step 4:** expect PASS, then `... p1-0b-rt types`. **Step 5:** Claude commits the two files and the fixture copy.

---

## Task IN-14: Scenarios S1 to S16, fixtures, backfill, parity notes (Codex-BE writes, Claude runs)

**Files:**
- Create: `backend/tests/services/import_/source_layer/test_scenarios_s1_s16.py`, more fixtures in `backend/tests/fixtures/mfcentral/` (`detailed_alpha_oct.json`, `detailed_alpha_nov.json`, `detailed_alpha_since_inception.json`, `detailed_beacon_crest_two_folios.json`, `detailed_twins.json`, `detailed_reversal_pair.json`), `backend/scripts/backfill_source_layer.py`, `backend/tests/scripts/test_backfill_source_layer.py`
- Modify: `builders.py` (add `mfc_pull(payload_name, **overrides)` and `three_way(db, member, ...)` helpers)

**Interfaces:**
- Consumes: everything above. Produces: `backfill_source_layer.main(db: Session, *, dry_run: bool = True) -> BackfillReport` (for each member: `rebuild_coverage`, sightings from the member's confirmed imports, `units_check` from `cas_closings(raw_parser_output)`, facts from `extract_cas_facts` over the same raw JSON; writes only with `dry_run=False`; idempotent; counts only in the report; no PAN or value is printed).

- [ ] **Step 1: Write the suite** (each is a function; every item also runs with one fixture set only, per S1 and S2). Invented members Rahul and Priya and Asha, funds Alpha, Beacon, Crest.

| Test | Scenario | Assertion (exact values) |
|---|---|---|
| `test_s1_cas_only_every_fact_shows_its_reason` | S1 | after a CAS: `read_facts` has `kyc` and `nominee`; `unknown_reason_for(..., fact="lien")` is `not_in_source`; coverage rows are `["cas"]` |
| `test_s2_mfc_only_nominee_shows_only_yes_no` | S2 | after a pull: nominee state known, reason `only_yes_no`; coverage `["mfcentral"]`; units equal `closingBalance`; a since-inception pull leaves no opening lot |
| `test_s3_cas_then_pull_same_period` | S3 | pull added 0; every CAS row has `external_ref`; transaction_imports links 2 imports per row; coverage `covered_to` is the pull date; facts follow newest wins |
| `test_s4_pull_then_cas_same_period` | S4 | CAS added 0; saved rows gain `balance_units`; lien fact from the pull is still present; per-folio email from the pull kept |
| `test_s5_alternating_cas_pull_cas_equals_one_full_import` | S5 | rows of CAS(Oct), pull(Nov), CAS(Dec) equal one full CAS import field by field; `last_route == "cas"` |
| `test_s6_mixed_by_member` | S6 | Rahul by pull, Asha by CAS: each member's `last_route` right; family unit total equals the sum of the members |
| `test_s7_different_folio_lists_no_false_missing_folio` | S7 | CAS shows folios 1 and 2; pull shows folio 1 only; `missing_folios(source="mfcentral") == []` |
| `test_s8_tiny_differences` | S8 | units 4 places, a type label, a day apart (all linked, added 0); two near candidates held; `units_check` ends `match` |
| `test_s9_same_day_twins_cas_then_pull` | S9 | 2 rows after the CAS and still 2 after the pull |
| `test_s10_earlier_history_arrives_later` | S10 | one-year CAS then since-inception pull: opening removed, rows real, gains lots replay equals the full-history fixture, folio `units_check == "match"` |
| `test_s11_nothing_new_moves_coverage` | S11 | as IN-1, and again across routes (CAS then a pull with no new rows: coverage `covered_to` moves) |
| `test_s12_same_file_twice` | S12 | `AlreadyImportedError` for the same CAS and for the same pull |
| `test_s13_reversal_split_across_sources` | S13 | pull reversal with the original from the CAS: complete, added 1; with no original anywhere: held 1 |
| `test_s14_units_disagree_after_import` | S14 | `units_check == "differs"`, diff `0.012`, one open difference, `added` unchanged |
| `test_s15_delete_the_cas_after_s3` | S15 | 0 transactions lost; coverage is the pull's only |
| `test_s16_flag_off_and_mfc_down_fall_back_to_cas` | S16 | flag `mfcentral` off: `mfc_quota.check(...).kind == "off"` and `available_routes == ["cas"]`; the importer given an adapter that raises `SourceUnavailable` leaves the saved data untouched; imported data stays after the flag is turned off |

Add `class SourceUnavailable(Exception)` to `source_rows.py` (the adapter raises it for "not responding"; the MF Central plan decides which errors count, its question 7). Backfill tests: `test_backfill_is_a_dry_run_by_default`, `test_backfill_fills_coverage_sightings_and_facts_for_an_existing_member`, `test_backfill_twice_changes_nothing`.

- [ ] **Step 2: Run, expect FAIL** where a rule is not yet in (none should be if IN-1 to IN-12 are merged; any failure here is a defect to report, not a test to relax). Claude runs the full `source_layer/` folder and the baseline set.
- [ ] **Step 3: Parity notes.** Add to the execution log the one real-data check the master plan reserves (Task M5 Step 2): the same invented investor imported by CAS (`Docs/CAS Files/synthetic/pdfs/realistic/r1_first_jobber_riya_3yr.pdf`, password `MF@123`) and by a pull fixture built from the same rows must give the same units, rows and gains folio by folio; this plan supplies `mfc_mock.mfc_result` for that and nothing else.
- [ ] **Step 4: Run the synthetic gate** once on the branch: `Docs/CAS Files/synthetic/harness/tools/gate_scenarios.txt` through `rundeep.sh` (Claude), expecting the pre-change results (the 3 known p20 opening-cost failures are older than this work).
- [ ] **Step 5: Commit (Claude)** explicit paths, "IN-14: scenarios S1 to S16, fixtures, backfill".

---

## QA rows (for the one QA round; no screen of this plan)

1. Upload a synthetic CAS for a member, then upload next month's CAS with no new transactions: it confirms, adds 0 rows, and the member's "Data as on" date moves (T10).
2. Upload the same file twice: the second is refused as already imported (S12).
3. After the release, upload a CAS for an existing member: nothing duplicates and every old screen still opens (old-link check).
4. Delete the newer of two CAS imports: the older one's rows remain and coverage goes back (T13, S15).
5. With the Admin flag off, no MF Central wording or button appears anywhere (S16).
6. Run `backfill_source_layer.py` once as a dry run on staging; read the counts; run it for real; run it again and see zero changes.
7. With P1-b's screens: a summary-only member shows "A summary CAS lists holdings only, no transactions or nominees." and a CAS-only member shows the not-in-source sentence for a lien flag.

## Conflicts to resolve with the owner

1. **Id type.** The contracts file writes `folio_id: int` and `member_id: int`; the live schema uses UUIDs for folios, members, imports and transactions. This plan uses `uuid.UUID` everywhere. Claude must correct the contracts file before the other plans build against it.
2. **`external_ref` "unique per folio" (spec section 3).** `transactions` is range-partitioned by `date` on Postgres, and a unique index there must contain `date`. The index is `(folio_id, external_ref, date)` and the matcher guarantees one row per ID. Decide whether that backstop is acceptable.
3. **"last_seen_as_of and last_seen_source record when each source last saw it" (T12).** Two columns hold only one sighting. This plan keeps the two columns for cheap reads and adds `folio_sightings` (one row per folio and source) so the missing-folio check can compare like with like. It also adds two `folios` columns (`units_check_diff`, `units_check_on`) the master ledger does not list; the ledger needs four tables more (`folio_fact_history`, `folio_sightings`, `source_differences`, `mfc_hits`).
4. **T7 vs today.** "A stamp-duty line with no matching purchase is dropped" and "TDS gets its own type (07)": this plan keeps the orphan stamp line dropped and keeps TDS as `misc` behind the `_write_tds` seam until P2-a adds the type. Say if an orphan stamp line should instead be held.
5. **T6 "kept together or both dropped".** Read here as: a complete pair is always written together; a pair is dropped together only when either half is held (T5). Dropping a complete pair would change today's CAS behaviour.
6. **Quota placeholders.** The spec says the numbers come from the agreement. Placeholders used: 2 pulls per member per 30 days, 6 per family per month, budget year starting 1 Jan, reserve 500, and `budget_low` meaning 90 percent of (budget minus reserve) used while pulls are still allowed. The owner should confirm or replace each; the contract year start is the one that needs the agreement.
7. **T4 families and the 3-day window.** The spec names the examples (switch-in vs purchase for a merger, "SIP" vs "purchase"); the families used are inflow (`purchase`, `purchase_sip`, `switch_in`) and outflow (`redemption`, `switch_out`). Confirm.
8. **T15 check digit.** Whether MF Central writes folio numbers with the check digit is still a question to MF Central; only whitespace is normalised now. A mismatch would create two folios, caught only by the units check and the missing-folio check.
9. **Who clears held rows.** `resolve_difference` is built here; the Admin queue screen ("Source differences", rows side by side) belongs to AD module work in P1-ad-2. If P1-ad-2 does not build it, held rows stay held and the folio keeps saying "We're checking N transactions" (P1-b's line).
10. **T5 wording.** "That folio's new rows are held" is read literally: every would-be insert of that folio in that import, not only the ambiguous ones. Confirm.
11. **`test_migrations.py` literal.** The existing test asserts the head is exactly `0054`; Claude updates it at numbering (and again at every later plan's merge).

## Self-review

- Spec coverage: T1 (IN-3), T2 and T3 (IN-4), T4 and T5 (IN-5), T6 (IN-6), T7 and T8 (IN-7), T9, T11 and T13 (IN-10), T10 (IN-1, first), T12 (IN-9), T14 (no change, adapter fills people; stated in the interface table), T15 (IN-3, check digit open); facts and merge (IN-8); coverage (IN-9); unknown reasons (IN-11, IN-13); quota (IN-12); S1 to S16 (IN-14); new columns, `mfcentral` enum value, old-link check (IN-2).
- Both ways in: every task above names a CAS-only, MF Central-only or mixed test; IN-14 runs the S1 and S2 halves for each fact and rule.
- Names added for other plans (flag to Claude): `SourceRow`, `normalise_row`, `fact_history`, `FolioFactView`, `rollback_import_facts`, `missing_folios`, `last_route`, `record_sightings`, `differences.held_counts`, `list_open_differences`, `resolve_difference`, `unknown_reason_for`, `mfc_quota.reserve_hit`, `usage`, `available_routes`, `QuotaAnswer.can_pull`, `SourceUnavailable`, setting key `facts.stale_months`, `ImportConfirmResponse.held`, tables `folio_fact_history`, `folio_sightings`, `source_differences`, `mfc_hits`.
- No "TBD" placeholders; test bodies written as `...` above are one-line setups the stated assertion fully determines, to be completed by the worker from the named fixtures.
