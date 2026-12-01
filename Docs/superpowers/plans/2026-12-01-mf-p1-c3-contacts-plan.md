# MF New Features: P1-c3 Contact Directory (item C)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first.

**Goal:** A Contacts page (`/contacts`, left panel footer) for the family's advisers, distributors, CAs, agents and bankers, with call, WhatsApp, email, "Draft an email" and a never-typed "If unresolved" line, filled from AMFI, a weekly SEBI register copy and a verified escalation directory. Matches mockup set `C` states 1-6.

**Architecture:** `services/contacts/` (rules, CRUD and privacy, suggestions from `folio_facts`, escalation, register copy, directory builder, queue functions for P1-ad-2) and `api/contacts.py`; `arn_directory` gains the AMFI fields dropped today (one cache with distributor comparison); front end `features/contacts/`; Journal hook: a URL contract plus a backend reader.

**Tech Stack:** as the master plan; HTML read with `html.parser` (no new dependency).

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` v12, item **C**, section 3, decisions Q24/Q32, Q25, Q26, Q59; mockups `C` 1-6.

## Global Constraints

Inherits the master plan's Global Constraints. Specific (spec): `source` `manual | amfi | sebi | irdai`; "For" member optional (Q26); WhatsApp defaults to the phone when it is an Indian mobile (starts 6–9), opens `wa.me`; "If unresolved, write to" is never typed; soft format check, "a warning, never a block"; only verified directory rows shown, with "verified on"; SEBI copy weekly at night, a request every few seconds, alert on an empty or much shorter list; builder monthly; cascade and export; no PAN.

## Review Focus

1. Another user's contact or member. [Task 4 `test_other_users_contact_is_404`]
2. Wrong suggestions across both ways in. [Task 5 `test_suggestions_cas_only_mfc_only_mixed_and_legacy`]
3. Unverified directory value shown. [Task 5 `test_escalation_uses_verified_values_only`]
4. Short SEBI list overwrites last week. [Task 6 `test_short_list_alerts_and_writes_nothing`]
5. AMFI down blocks saving, or `resolve_arn` drifts. [Task 3 `test_resolve_arn_unchanged_for_cached_rows`]

**Waits for:** P1-0b (`read_facts`) before Task 5; P1-0a (`REGISTRY`, `client_hooks`, `get_setting`) before 6-7; P1-ad-1 (`emit_summary`, job registry, setting specs) before 14; Task 13 on Conflict 1.

**Branches and folders:** `batch/p1-c3[-be|-rt]` from `mf-candidate`; clone `ag/contacts` (`C:\Users\Dell\ag-p1-c3`); worktrees `C:\Users\Dell\lanes\unifolio-p1-c3[-be|-rt]`; fe lanes `c3`, `ag-contacts`; Codex-6, Codex-RT, AG-1.

## File Structure

Under `backend/app/` or `frontend/src/` unless full.

| File | Action | Responsibility |
|---|---|---|
| `models/contacts.py`, `alembic/versions/p1_c3_contacts.py`; `models/{reference,user,__init__}.py` | Create; Modify | Task 1 |
| `services/contacts/{rules,service,schemas,privacy,suggestions,escalation,lookup,register_copy,directory_builder,directory_queue}.py` | Create | Tasks 2-7 |
| `services/dashboard/arn_lookup.py` (l. 72), `services/source_watch/registry.py`, `services/auth/account_deletion.py` (l. 81), `services/dashboard/member_merge.py` (l. 59) | Modify | details, entries, cascade, merge |
| `api/contacts.py`, `backend/scripts/jobs/{sebi_register_weekly,directory_builder_monthly}.py`, `backend/tests/...` (listed per task) | Create | routes, jobs, tests |
| `features/contacts/*` (Tasks 9-13), `lib/contactLinks.ts` | Create | page, drawer, hook |
| `shell/routes/contacts.route.tsx`, `shell/nav/paths.ts`, `features/individual-fund/FundPageFrame.tsx` (l. 216), `deploy/leapswitch/crontab.leapswitch`, `Docs/orchestration/2026-12-xx-contacts-directory-by-hand-guide.md` | Claude | Task 14 |

## Task list

| ID | What | Builder | Days | Gate |
|---|---|---|---|---|
| 0 | Lanes, live capture | Claude | 0.25 | `types` clean |
| 1 | Models, migration | Codex-BE | 0.5 | G1; Claude runs tests |
| 2 | Pure rules | Codex-BE | 0.5 | G1 |
| 3 | `arn_directory` details | Codex-BE | 0.5 | G1 |
| 4 | Service, privacy, Journal reader | Codex-BE | 1.0 | G1; Claude runs DB tests |
| 5 | Suggestions, escalation, email draft, fund houses | Codex-BE | 1.0 | G1; Claude runs DB tests |
| 6 | SEBI register copy, lookup | Codex-BE | 1.5 | G1 |
| 7 | Directory builder, re-check, queue | Codex-BE | 2.0 | G1 |
| 8 | Routes | Codex-BE | 0.5 | Claude runs API tests |
| 9 | Page foundation, red tests (1-2) | Codex-RT | 0.75 | red committed |
| 10 | Page UI (1-2) | Antigravity | 1.0 | G2 + M3 |
| 11 | Drawer foundation, red tests (3-6) | Codex-RT | 0.75 | red committed |
| 12 | Drawer UI (3-6) | Antigravity | 1.0 | G2 + M3 |
| 13 | Fund houses view | Codex-RT, Antigravity | 0.75 | Conflict 1 |
| 14 | Shell, link, cron, guide, merge | Claude | 0.5 | M2 step 3 |
| 15 | Fidelity gate, review | Claude | 0.5 | M3, M4 |

Spec size 8-10 d. Backend steps: 1 tests named; 2 run, expect the FAIL shown; 3 implement; 4 same command, PASS; 5 `git add` the task's files by explicit path, commit.

---

## Task 0: Lane setup (Claude)

- [ ] Branches, worktrees, fe cases; `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh c3 types` clean.
- [ ] From the VM, record (names only): the AMFI distributor record's keys; URLs, form fields and paging of SEBI's lists (RTA `intmId=10`; IA, broker, PMS, AIF), `portal.amfiindia.com/amfiMembers.aspx`, IRDAI's list-of-GROs.

## Task 1: Models and migration (Codex-BE)

**Files:** Create `models/contacts.py`, `alembic/versions/p1_c3_contacts.py`, `tests/services/contacts/test_models.py`; Modify `models/{reference,user,__init__}.py`, `tests/test_migrations.py`.

**Produces** (ids `Uuid`, optional columns nullable): `Contact` (the spec's columns, `source` default "manual", index `(user_id, deleted_at)`); `IntermediaryRegister` (spec columns, PK `reg_no`); `EscalationEntry` (`escalation_directory`, spec columns plus `ref_key`, `fetched_at`; status default `draft`; unique `(kind, ref_key)`, Conflict 4); `ArnDirectory` + `address, city, pin, phone, email, valid_till, euin, details_checked_at`; `User.contact_suggestions_dismissed` JSON (Conflict 3).

- [ ] **Step 1:** `test_contact_defaults_and_nullable_member`; `test_escalation_ref_key_unique_per_kind` (two `("amc", "Alpha Mutual Fund")` → IntegrityError); `test_old_arn_rows_read_with_null_details`; `test_p1_c3_migration_is_additive_on_sqlite` (P1-0b BASE_REVISION pattern: old columns unchanged, new nullable, downgrade clean).
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/contacts/test_models.py tests/test_migrations.py -q` → `ModuleNotFoundError: app.models.contacts`. Steps 3-5.

## Task 2: Pure rules (Codex-BE)

**Files:** `services/contacts/rules.py`, `tests/services/contacts/test_rules.py`.

**Produces:** `Role = Literal["mf_distributor","ria","ca","insurance_agent","bank_rm","stockbroker","pms_aif"]`; `RegKind = Literal["arn","euin","ria","broker","pms","aif","rta"]`; `FormatCheck(kind: RegKind | None, ok: bool, normalised: str)`; `normalise_arn(raw: str) -> str`; `check_registration_id(role: Role, raw: str) -> FormatCheck` (never raises); `whatsapp_default(phone: str | None) -> str | None`. Patterns after trim and upper-case: ARN `^ARN-\d{1,6}$`, EUIN `^E\d{6}$`, RIA `^INA\d{9}$`, broker `^INZ\d{9}$`, PMS `^INP\d{9}$`, AIF `^IN/AIF\d/\d{2}-\d{2}/\d{4,}$`, RTA `^INR\d{9}$`.

- [ ] **Step 1:** `test_normalise_arn_forms` (`"arn 112233"`, `"112233"`, `" ARN112233 "` → `"ARN-112233"`); `test_ria_ok_and_bad` (`"ina000012345"` → `FormatCheck("ria", True, "INA000012345")`; `"INA12"` not ok); `test_ca_has_no_kind` (`FormatCheck(None, True, "123456")`); `test_whatsapp_default` (`"+91 98765 43210"` and `"09876543210"` → `"919876543210"`; `"5876543210"`, `"020 2567 1234"`, `None` → `None`).
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/contacts/test_rules.py -q` → `ModuleNotFoundError`. Steps 3-5.

## Task 3: `arn_directory` details (Codex-BE)

**Files:** Modify `services/dashboard/arn_lookup.py`, `tests/services/dashboard/test_arn_lookup.py`.

**Produces:** `async resolve_arn_details(db, arn_code) -> tuple[ArnDirectory | None, Literal["found","not_found","unavailable"]]`: a row with `details_checked_at` returns with no call; else one `_fetch_arn_record` call writes name, status, details, `details_checked_at`; no record → `INVALID`; `httpx.HTTPError, KeyError, ValueError, TypeError` → nothing written, `"unavailable"`. `resolve_arn` unchanged.

- [ ] **Step 1:** `test_details_fill_old_cached_row_once` (`pin == "411045"`, one fetch); `test_details_failure_caches_nothing` (no row for "ARN-445566"); `test_details_not_found_caches_invalid`; `test_resolve_arn_unchanged_for_cached_rows`.
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/dashboard/test_arn_lookup.py -q` → `ImportError: resolve_arn_details`. Steps 3-5.

## Task 4: Service, privacy, Journal reader (Codex-BE)

**Files:** Create `services/contacts/{service,privacy,schemas}.py`, `tests/services/contacts/{test_service,test_privacy}.py`; Modify `account_deletion.py` (calls `delete_for_user`), `member_merge.py` (moves contacts).

**Produces:** `ContactIn` (the `Contact` user fields plus `whatsapp_same_as_phone=True`); `FieldSource = Literal["amfi","sebi","irdai","directory","auto","you"]`; `ContactOut(ContactIn)` + `id, member_name, from_statement, format_warning, field_sources, escalation: list[EscalationStep], created_at, updated_at`; `list_contacts(db, *, user_id, member_id: uuid.UUID | None) -> list[ContactOut]` (member: its rows plus whole family); `create_contact`, `update_contact(db, *, user_id, [contact_id,] data, now) -> ContactOut`; `delete_contact(db, *, user_id, contact_id, now) -> None` (soft); `ContactNotFound`, `MemberNotYours`. `privacy.py`: `delete_for_user(db, user_id) -> None`; `export_for_user(db, user_id) -> list[dict[str, Any]]` (the `ContactIn` fields, "for" as a name, `created_at`; no deleted rows); `ContactLinkTarget(id, name, role, firm, removed: bool)`; `link_target(db, *, user_id, contact_id) -> ContactLinkTarget | None`; `link_targets(db, *, user_id, q, limit=10)`. `format_warning`: bad format and in neither register. `field_sources` computed on read (register or directory value → its source; WhatsApp from phone → `auto`; else `you`).

- [ ] **Step 1:** `test_create_and_list_family_and_member_scope` (Vikram Rao For Priya, Anita Kulkarni family, Sunita Joshi For Asha: family 3, Priya `["Anita Kulkarni", "Vikram Rao"]`); `test_for_member_of_another_user_is_422`; `test_other_users_contact_is_404`; `test_soft_delete_hides_and_link_target_says_removed`; `test_format_warning_never_blocks`; `test_whatsapp_same_as_phone`; `test_delete_for_user_removes_only_that_account`; `test_export_rows_have_fixed_keys`; `test_hard_delete_removes_contacts`; `test_merge_moves_contacts`.
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/contacts/test_service.py tests/services/contacts/test_privacy.py tests/services/auth/test_account_deletion.py -q` → `ModuleNotFoundError`. Steps 3-5.

## Task 5: Suggestions, escalation, email draft, fund houses (Codex-BE)

**Files:** `services/contacts/{suggestions,escalation}.py`, `tests/services/contacts/{test_suggestions,test_escalation}.py`.

**Consumes:** `read_facts(db, folio_ids) -> dict[uuid.UUID, dict[str, FolioFactView]]` (P1-0b), `resolve_arn_details`. **Produces:** `family_arns(db, *, user_id, member_ids=None) -> dict[str, list[Folio]]` (seam: known `arn` fact per folio; `folios.arn_code` only when none); `ArnSuggestion(arn, name, fund_count, member_names, amfi: Literal["found","not_found","unavailable"])`; `async suggestions(db, *, user_id, member_id) -> list[ArnSuggestion]` (minus saved and dismissed; fund_count desc, arn); `dismiss_suggestions(db, *, user_id, arns)`; `async draft_from_arn(db, *, user_id, arn) -> ContactDraft` (saves no contact); `EscalationStep(kind: amc|compliance|bank|insurer|regulator|override, name, email, phone, url, entry_id, verified_on)`; `escalation_route(db, contact) -> list[EscalationStep]`; `EmailDraft(to, contact_name, folios: list[tuple[str, str]])`; `email_draft(db, *, user_id, contact_id)`; `fund_houses(db, *, user_id, member_id) -> list[EscalationStep]` (verified amc rows of held `amc_name`, then rta rows of held registrars). Route: `grievance_email` → `override` first; distributor → `amc` per verified AMC held through the ARN, then `amfi`; ria, stockbroker, pms_aif → `compliance`, then `sebi_scores`; bank_rm → bank, then `rbi_cms`; insurance_agent → insurer, then `irdai_bima_bharosa`; ca → `icai`. Regulator names come from verified rows; drafts are left out; `changed` rows show their last verified columns.

- [ ] **Step 1** (P1-0b builders `make_member`, `cas_statement`, `upload`): `test_suggestions_cas_only_mfc_only_mixed_and_legacy`: Rahul CAS-only "ARN-112233" on 2 Alpha folios (`cas_cams`); Priya MF Central-only, same ARN on 2 Beacon folios (`mfcentral_detailed`); Asha mixed, CAS "ARN-990011" then newer MF Central "ARN-445566"; a legacy folio without facts, `arn_code` "ARN-778899" → `["ARN-112233", "ARN-445566", "ARN-778899"]`, ARN-112233 `fund_count == 4`, `member_names == ["Rahul", "Priya"]`. Also `test_saved_and_dismissed_arns_are_not_suggested`, `test_member_scope_suggests_only_that_members_arns`, `test_amfi_unavailable_keeps_the_arn`, `test_escalation_distributor_two_amcs_then_amfi` (`["Alpha MF", "Beacon MF", "AMFI"]`), `test_escalation_uses_verified_values_only`, `test_escalation_ria_bank_ca_and_override` (`["Rao Advisory LLP", "SEBI SCORES"]`, `["Example Bank", "RBI CMS"]`, `["ICAI"]`), `test_email_draft_lists_folios_of_that_arn_only`, `test_fund_houses_for_cas_only_and_mfc_only_members`.
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/contacts/test_suggestions.py tests/services/contacts/test_escalation.py -q` → `ModuleNotFoundError`. Steps 3-5.

## Task 6: SEBI register copy and lookup (Codex-BE)

**Files:** `services/contacts/{register_copy,lookup}.py`, `scripts/jobs/sebi_register_weekly.py`, `tests/services/contacts/{test_register_copy,test_lookup}.py`, `tests/fixtures/contacts/sebi_{ria,rta}_page{1,2}.html` (invented); Modify `registry.py`.

**Consumes:** `client_hooks`, `get_setting`, `emit_summary`. **Produces:** `REGISTER_KINDS: dict[str, int]` (kind → intmId); `REQUEST_GAP_SECONDS = 3`; `parse_register_page(html) -> tuple[list[RegisterRow], bool]`; `async fetch_kind(kind, client, sleep=asyncio.sleep)`; `apply_kind(db, kind, rows, *, now) -> ApplyOutcome(written, skipped_short, count, last_count)`; `LookupResult(status, check, fields, field_sources, register_as_of, valid)`; `async lookup_reg(db, reg)` (ARN via `resolve_arn_details`, others via the register); `lookup_name(db, q, limit=10)`. 0 rows or under `contacts.register_short_pct` (80) percent of the stored count writes nothing and prints `SEBI_REGISTER_SHORT_ALERT kind=<k> count=<n> last=<m>`. Registry `sebi_intermediary_register` (`www.sebi.gov.in`, weekly).

- [ ] **Step 1:** `test_parse_page_reads_rows_and_next` (25 rows); `test_fetch_waits_between_requests` (sleeps `[3, 3]`); `test_short_list_alerts_and_writes_nothing` (100 stored, 10 fetched → "SEBI_REGISTER_SHORT_ALERT kind=ria count=10 last=100"); `test_empty_list_alerts`; `test_full_list_keeps_missing_rows`; `test_lookup_ria_found_valid_with_as_of`; `test_lookup_unknown_number_soft_warning`; `test_registry_lists_the_sebi_host`.
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/contacts/test_register_copy.py tests/services/contacts/test_lookup.py tests/services/source_watch/test_registry.py -q` → `ModuleNotFoundError`. Steps 3-5.

## Task 7: Directory builder, re-check, queue (Codex-BE)

**Files:** `services/contacts/{directory_builder,directory_queue}.py`, `scripts/jobs/directory_builder_monthly.py`, `tests/services/contacts/test_directory.py`, `tests/fixtures/contacts/{amfi_member_alpha,irdai_gros}.html`; Modify `registry.py`.

**Produces:** `async build_drafts(db, *, now, client=None, sleep=asyncio.sleep) -> BuildOutcome(new_drafts, changed, unchanged, failed_sources)`; for P1-ad-2: `list_queue(db, *, status=None)`, `verify_entry(db, entry_id, *, actor, now)`, `fix_entry(db, entry_id, *, values, actor, now)`, `add_manual_entry(db, *, kind, name, ref_key, source_url, values, actor, now)` (https source required). Sources: AMFI member pages (`amc`), register `rta` rows, IRDAI (`insurer`). New → draft; a changed verified row keeps its columns, stores `fetched_value`, becomes `changed`. Prints `DIRECTORY_CHANGED_ALERT count=<n>`, `SOURCE_EMPTY_ALERT source=<name>`. Registry `amfi_members_pages`, `irdai_gro_list` (weekly; no monthly value).

- [ ] **Step 1:** `test_first_fetch_writes_drafts_with_source_and_date`; `test_changed_value_keeps_old_verified_value_visible` (email unchanged, "DIRECTORY_CHANGED_ALERT count=1"); `test_verify_copies_fetched_value`; `test_add_manual_entry_requires_https_source`; `test_failed_source_changes_nothing`.
- [ ] **Step 2:** `cd backend && python -m pytest tests/services/contacts/test_directory.py -q` → `ModuleNotFoundError`. Steps 3-5.

## Task 8: Routes (Codex-BE; Claude runs)

**Files:** `api/contacts.py`, `tests/api/test_contacts_routes.py`; Claude adds the router to `main.py`.

**Produces** (`get_data_user`): `GET/POST /contacts` (`?member_id=`; 201), `PATCH/DELETE /contacts/{id}` (204 soft), `GET /contacts/suggestions`, `POST /contacts/suggestions/dismiss {arns}`, `POST /contacts/from-arn/{arn}` → `ContactDraft` (no contact saved), `GET /contacts/lookup?reg=|?q=` (422 neither), `GET /contacts/{id}/email-draft`, `GET /contacts/fund-houses`, `GET /contacts/link-targets[?q=|/{id}]`, `GET /escalation-directory?kind=` (verified). 404 / 422 from the two errors.

- [ ] **Step 1:** `test_crud_round_trip`, `test_other_users_contact_is_404`, `test_unauthenticated_is_401`, `test_lookup_needs_reg_or_q_422`, `test_from_arn_saves_no_contact`, `test_escalation_directory_lists_verified_only`.
- [ ] **Step 2:** `cd backend && python -m pytest tests/api/test_contacts_routes.py -q` → 404. Steps 3-5.

## Task 9: Page foundation and red tests, states 1-2 (Codex-RT)

**Files:** `features/contacts/{contactsTypes,contactsCopy,contactsApi,contactsLogic}.ts`, `fixtures/contactsFixtures.ts`, `contactsLogic.test.ts`, `{ContactsPage,ContactCard,SuggestionStrip,ContactsEmpty}.test.tsx`; `lib/contactLinks.ts` + test.

**Produces:** TS mirrors of Tasks 4-6; one API function per Task 8 route (pattern of `features/home/api.ts`): `listContacts`, `createContact`, `updateContact`, `deleteContact`, `getSuggestions`, `dismissSuggestions`, `draftFromArn`, `lookupReg`, `lookupName`, `getEmailDraft`, `getFundHouses`; logic `escalationLine(steps, mode: "card" | "drawer"): string`, `telHref`, `waHref`, `mailtoHref(draft, copy)`, `roleCounts`; `lib/contactLinks.ts`: `noteMeetingHref(contactId: string): string`, `CONTACT_LINK_PARAMS = { compose: "compose", contact: "contact" } as const`.

**Copy:** every visible string of `C/01` and `C/02` (outside the shell) verbatim, one key each. Templated ones: "{n} distributors from your folios aren't in your contacts yet. We fill in their details from AMFI's public register." (n = 1: "1 distributor from your folios isn't in your contacts yet. ..."); "{arn} · {n} funds · {members}" ("1 fund"); filters "All · {n}", "{role} · {n}" (count only when n > 0); "For {name}"; steps "{name} investor service", "{firm} compliance officer" (card) / "Compliance officer" (drawer), "{bank} principal nodal officer", "Insurer's grievance officer"; joins ", then " (card), " → " (drawer), " & " (AMCs, drawer); "Name not found at AMFI" when `name` is null. **New (flag):** stockbroker and PMS card roles; menu "Edit", "Draft an email", "Note a meeting", "Delete"; delete confirm; `aria-label` "Call {name}", "WhatsApp {name}", "Email {name}"; subject "Folio {folio}: request for help"; loading, error.

**Fixtures:** `fxContacts` (state 1: the six mockup cards, one suggestion ARN-112233); `fxEmpty` (state 2: no contacts; ARN-112233 and ARN-445566 with name null).

- [ ] **Step 1: Red tests.** Ids `mf-c-page`, `mf-c-search`, `mf-c-add`, `mf-c-suggestions`, `mf-c-suggestions-dismiss`, `mf-c-suggestion`, `mf-c-suggestion-add`, `mf-c-filter` (`data-role`, `aria-pressed`), `mf-c-grid`, `mf-c-card`, `mf-c-card-role`, `mf-c-card-from-statement`, `mf-c-card-menu`, `mf-c-card-name`, `mf-c-card-firm`, `mf-c-card-reg`, `mf-c-card-for`, `mf-c-call`, `mf-c-whatsapp`, `mf-c-email`, `mf-c-card-unresolved`, `mf-c-empty`, `mf-c-empty-role`.
```ts
it("escalationLine card 'Alpha MF investor service, then AMFI'; drawer 'Alpha MF & Beacon MF investor service → AMFI'")
it("waHref('919876543210') === 'https://wa.me/919876543210'; noteMeetingHref('c1') === '/portfolio/mutual-funds/journal?compose=meeting&contact=c1'")
it("state 1: six cards in order; chips 'All · 6', 'MF distributor · 2', 'Advisor / RIA · 1', 'CA / tax · 1', 'Insurance · 1', 'Bank RM · 1', 'Stockbroker', 'PMS / AIF'")
it("state 1: Rakesh Mehta: 'From statement', 'ARN-778899', 'Whole family', three actions, no menu; Sunita Joshi: call and chat only")
it("state 1: Vikram Rao: 'For Priya', 'Rao Advisory compliance officer, then SEBI SCORES'")
it("state 2: '2 distributors ...', second suggestion 'Name not found at AMFI', six empty-state buttons; Dismiss calls dismissSuggestions with both ARNs")
it("buttons carry data-clickable and data-effect")
```
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh c3 test src/features/contacts src/lib/contactLinks.test.ts` → logic tests PASS, component tests FAIL (modules missing).
- [ ] **Step 3:** commit the listed files on `batch/p1-c3-rt` by explicit path.

## Task 10: Page UI, states 1-2 (Antigravity)

- **Reference:** `C/01-contacts`, `C/02-empty-suggestions` (`.html`, `.dark.html`, `.png`, `.tree.json`); route `/contacts`.
- **Tree:** `ContactsPage` → `SuggestionStrip`, `RoleFilter`, `ContactCard` grid or `ContactsEmpty`; `ContactMenu` (`MoreHorizontal`); `AddContactDrawer`.
- **Regions:** `ph`: `h1`, `sub` 14px, 8px top. Toolbar `fb` 16px bottom: `inp ph` 340x38 + `Search` 16; `btn` 40px radius 10 accent + `Plus` 16. Strip `cd dash` (1.5px dashed, accent 45% mix border, 4% mix fill) `padding:16px 18px`: `tile-ic` 36 radius 10 `--pos-bg`/`--pos`; `h3` 15/600; `sm bd`; "Dismiss" `sm lnk`; items `1fr 1fr` gap 10, 14px top, each 1px divider border, radius 12, `padding:10px 12px`, elevated, name `sm b6`, meta `xs mu` with `mono` 12px, `btn o s` 32px + `Plus` 14. Filters gap 6, wrap, `padding:5px 12px; font-size:12.5px`, `k-pos` selected, `k-m` others. Grid 3 columns gap 16; card `cd` `padding:18px` radius 14: `k-i` role chip and `k-pos` "From statement" (`FileText` 12) or muted `MoreHorizontal` 16; name `h3` 16px 12px top; firm `sm bd`; id `mono mu` 6px top; "For" `xs mu` 4px top; actions gap 8, `ic` 34 radius 9 outline, `Phone`, `MessageCircle`, `Mail` 16 (titles "phone", "chat", "mail"); line `xs`, divider top border, 10px padding-top, "If unresolved:" muted. Empty `cd` centred `padding:56px 24px`: tile 56 radius 16 `--pos-bg`, 26px icon; `h2` 18px 16px top; body max-width 460 `margin:8px auto 20px`; six `btn o s` + `Plus` 14, gap 8.
- **States:** 1 `fxContacts`, 2 `fxEmpty`, loading, error. **Actions:** `tel:`, `waHref`, `mailto:`; "Draft an email" → `getEmailDraft` + `mailtoHref`; "Note a meeting" → `AppLink` to `noteMeetingHref(id)`; "Delete" confirms then `deleteContact`.
- **Allowed:** `ContactsPage`, `ContactCard`, `SuggestionStrip`, `RoleFilter`, `ContactsEmpty`, `ContactMenu` `.tsx`. **Forbidden:** tests, copy, fixtures, logic, shell, `backend/**`, other features. **Gate:** M3 (1440x810, 1280x600, 1536x730; light, dark).

## Task 11: Drawer foundation and red tests, states 3-6 (Codex-RT)

**Files:** Create `AddContactDrawer.test.tsx`, `FieldSourceTag.test.tsx`; Modify `contactsCopy.ts`, `contactsLogic.ts` (+ `maskPhone`, `drawerTitle`), `fixtures/contactsFixtures.ts`.

**Copy:** every visible string of `C/03` to `C/06` verbatim (titles, subtitles, both banners with their bold words, labels, role values, source tags, placeholders, buttons). Templated: "From your folios: {n} funds held through this ARN." ("1 fund"); "From SEBI's register as on {d MMM yyyy}.". **New:** tag "IRDAI"; format warning; "Not found in SEBI's register"; the "different number" switch.

**Fixtures** (each state's mockup values, invented): `fxDrawerDistributor` (3: Sharma Wealth Services, ARN-112233), `fxDrawerRia` (4: INA000012345, register as of 2026-11-20), `fxDrawerBank` (5: Example Bank, Karan Malhotra), `fxDrawerAmfiDown` (6: ARN-445566, 1 fund).

- [ ] **Step 1: Red tests.** Ids `mf-c-drawer` (`role="dialog"`, `aria-modal="true"`), `mf-c-drawer-close`, `mf-c-drawer-banner` (`data-tone`), `mf-c-field-<role|for|name|reg|bank|phone|whatsapp|email|firm|address|unresolved|grievance>`, `mf-c-field-tag` (`data-source`), `mf-c-reg-found`, `mf-c-reg-hint`, `mf-c-reg-warning`, `mf-c-drawer-retry`, `mf-c-drawer-cancel`, `mf-c-drawer-save`.
```ts
it("state 3: 'Add distributor', 4 funds, info banner; AMFI tags on name/reg/phone/email/firm/address, Auto on WhatsApp, Directory on 'Alpha MF & Beacon MF investor service → AMFI'")
it("state 4: INA000012345 calls lookupReg; 'Found · valid'; 'From SEBI's register as on 20 Nov 2026.'")
it("state 5: picking Example Bank fills 'Example Bank principal nodal officer → RBI CMS'; Name, Phone, Email tagged You")
it("state 6: warn banner, placeholders, ARN-445566 kept, grievance field; 'try again' calls draftFromArn again")
it("a bad id shows the warning and Save stays enabled; Save posts household_member_id null for 'Whole family'; Esc closes")
```
- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash Docs/orchestration/wave-fe-check.sh c3 test src/features/contacts/AddContactDrawer.test.tsx src/features/contacts/FieldSourceTag.test.tsx` → FAIL (modules missing).
- [ ] **Step 3:** commit on `-rt` by explicit path.

## Task 12: Drawer UI, states 3-6 (Antigravity)

- **Reference:** `C/03-distributor-from-statement`, `04-ria-from-sebi-register`, `05-bank-rm-pick-the-bank`, `06-amfi-unavailable` (all four files).
- **Regions:** `ov` inset 0 `rgba(17,17,17,.45)` z 5; `drw` right, full height, 480 wide, elevated, `box-shadow:-16px 0 48px rgba(0,0,0,.2)`, `padding:24px`, gap 16; head: `h2` 18/600, `sm mu` 4px top, `x` 32 radius 8 + `X` 18; `ban` radius 12 `padding:12px 14px` 13px/1.45, `b-i` + `Info` 16 or `b-w` + `TriangleAlert` 16; pairs `1fr 1fr` gap 12; `lbl` 13/600, 6px bottom, tag `font-size:10.5px; padding:1px 7px` (`k-pos` AMFI/SEBI/Directory/Auto, `k-m` You); `inp` 40px radius 10; selects `ChevronDown` 16; `inp fo` accent border + 3px `--pos-bg` ring; found chip `k-pos` + `CircleCheck`; hint 12px muted; footer `margin-top:auto`: `btn q` "Cancel", `btn` "Save contact".
- **Allowed:** `AddContactDrawer.tsx`, `FieldSourceTag.tsx`; forbidden and gate as Task 10.

## Task 13: Fund houses view (waits for Conflict 1)

Red tests (`mf-c-view-switch`, `mf-c-fund-houses`, `mf-c-fund-house`, "verified on {date}"), then an Antigravity card in Task 10's format.

## Task 14: Shell, link, cron, guide, merge (Claude)

- [ ] `contacts.route.tsx`: id `contacts`, path `/contacts`, label "Contacts", section `footer`, `order: 1.5` (Profile 1, Help 2), scope `family-or-member`, live, the lucide icon of the reference sidebar; `paths.contacts(view?, amc?)`.
- [ ] Fund page link "Contact {amc}" (new) to `/contacts?view=fund-houses&amc=<name>`; router line; cron `0 2 * * 0 $RUN sebi-register-weekly ...` and `30 2 1 * * $RUN directory-builder-monthly ...` plus `job_registry` rows; setting spec `contacts.register_short_pct` (80).
- [ ] By-hand guide (one page): top 30 banks' "Grievance redressal" pages, the 8 regulators and bodies, source link first.
- [ ] Guards, affected tests, `tsc -b`, `oxlint`, `build`; merge per M2.

## Task 15: Fidelity gate and review (Claude)

- [ ] M3 for states 1-6 and 13; branch review.

## QA rows

1. Rahul (CAS), Priya (MF Central), Asha (mixed): each ARN once. 2. Add from a suggestion; it leaves. 3. AMFI down: state 6, save works. 4. "INA12" warns, saves. 5. Bank RM line fills. 6. Priya: hers plus family. 7. Call, WhatsApp, email, Draft an email, Note a meeting, Delete. 8. Builder drafts reach the AD queue; a verified one shows. 9. Account deletion removes only its contacts.

## Conflicts to resolve with the owner

1. No mockup for "Fund houses & registrars", the card menu, "Draft an email", "Note a meeting".
2. ARN: spec `folio_facts`, live `folios.arn_code`; P1-0b leaves the `arn` value shape open. Plan: fact first, fallback.
3. Dismissed suggestions: no table in the spec; plan a JSON column on `users`.
4. `escalation_directory.ref_key`, `fetched_at` beyond the spec list.
5. Contact phone and email plain (spec table) or encrypted (global rule)?
6. "Draft an email" to the first escalation step, or to the contact?
7. Standard line and "Data as on" omitted (mockup has neither).
8. Mockup sidebar "New" pills and top-level Journal (Q6: MF tab): neither built.
9. Drawer masks phones; links use the full number.
10. Statement cards have no menu; plan: card click opens the edit drawer.
11. No data-export aggregator exists for `export_for_user`.
12. SEBI intmIds, page shapes, AMFI keys unverified until Task 0.

## Interfaces: Produces (cross-plan)

`delete_for_user`, `export_for_user`, `ContactLinkTarget`, `link_target`, `link_targets`, `/contacts/link-targets`; `noteMeetingHref`, `CONTACT_LINK_PARAMS` (P1-c2); `list_queue`, `verify_entry`, `fix_entry`, `add_manual_entry` (P1-ad-2); `resolve_arn_details`; `contacts.register_short_pct`; the three alert lines and registry names of Tasks 6-7.

## Self-review

Item C maps to Tasks 1-14; queue screens are AD's (no debt link).
