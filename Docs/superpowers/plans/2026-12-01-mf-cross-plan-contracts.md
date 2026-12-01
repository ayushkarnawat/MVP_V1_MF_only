# MF New Features: Cross-Plan Contracts

> **Read by every batch plan author and every worker.** The fourteen batch plans are written and built in parallel lanes. These are the names and signatures one plan produces and another consumes. A plan may not rename or reshape anything here; if it needs a new cross-plan interface it adds it to its own **Interfaces: Produces** block and tells Claude, who updates this file. Paths are under `backend/app/` or `frontend/src/` unless written in full. Types are Python 3.14 / TypeScript. **Every id is a `uuid.UUID`** (`users.id`, `household_members.id`, `folios.id`, `imports.id`, `schemes.id` and the tables the plans add), never an `int`; a few signatures below were first drafted with `int` and were corrected on 1 Dec.

## Owners and consumers

| Contract | Produced by | Consumed by |
|---|---|---|
| Settings and flags (`app_settings`, `feature_flags`, readers) | P1-0a (tables, readers); P1-ad-1 (writers with audit and approval) | 01, 04, 06, 08, NT, IN, 05, 07, 03, AD |
| `notify()` and the outbox | P1-0a | P1-b, P1-c2, P2-a, P2-b2, P2-b1 (X), IN |
| Encrypted object store | P1-0a | P1-c2 (attachments), P2-b2 (Vault), P2-b1 (X) (reports) |
| Source layer: facts, coverage, quota, unknown reasons | P1-0b | A, 01, 04, 06, 02, 07, 03, 05 |
| Freshness | P1-a creates `freshness.py`; P1-b extends | 01, NT, 04 |
| Events registry | P1-c2 | 06, 07 (their own generators register) |
| Job recording | P1-ad-1 | every cron line through `run-job.sh` |
| Admin auth, permission check and audit | P1-ad-1 | P1-ad-2, P2-b2, P2-b1 (X) |
| Tax lots, classes, rules | P2-a | P2-b1, P3, P2-b1 (X), events (07) |
| Documents and reports in the Vault | P2-b2 | P2-b1 (X), P2-b1, P3, P1-c2 |

## Settings and flags (P1-0a)

- Tables `app_settings` (`key`, `value` JSON, `effective_from` date, `set_by`, `approved_by`, `reason`, `created_at`; many rows per key, the newest with `effective_from <= on` wins) and `feature_flags` (`key`, `environment`, `on`, `allow_list` JSON of account ids (UUID strings), `set_by`, `approved_by`, `at`).
- `services/settings.py`: `get_setting(db: Session, key: str, default: T, *, on: date | None = None) -> T` and `flag_enabled(db: Session, key: str, *, account_id: uuid.UUID | None = None) -> bool`. A missing key returns `default`; a missing flag returns `False`. Never cached across requests longer than 60 s.
- Keys fixed by the spec (value, unit): `freshness.amber_days` 30, `freshness.red_days` 35, `reminders.day_of_month` 10, `reminders.weekly_cap` 1, `overview.small_holding_pct` 2, `xray.change_pct` 0.25, `xray.highlight_pct` 1, `xray.highlight_sector_pct` 2, `vault.storage_mb` 500, `vault.upload_max_mb` 10, `mfc.quota.*` (plan IN), `notify.quiet_from` "21:00", `notify.quiet_until` "08:00". Flags: `mfcentral`, `vault_forwarding`, `scenario_hypotheticals`.

## Notifications (P1-0a)

- `services/notifications/service.py`: `notify(db: Session, *, account_id: uuid.UUID, kind: str, facts: Mapping[str, Any], dedupe_key: str, now: datetime | None = None) -> Notification | None` (returns `None` when deduplicated, snoozed or switched off; never sends anything itself).
- Kind keys (rows of `notification_kinds`): `monthly_reminder`, `statement_imported`, `import_needs_you`, `cas_forwarded`, `registrar_request_update`, `report_ready`, `journal_review_due`, `folio_health_change`, `tax_lot_turning_long_term`, `xray_changes`, `vault_storage_full`, `product_notice`, `security_account` (required, never off).
- Routes (`api/notifications.py`): `GET /notifications?unread=&kind=&limit=`, `GET /notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all`, `GET /notifications/preferences`, `PUT /notifications/preferences`, `GET /notifications/unsubscribe/{token}`, `POST /notifications/ses-feedback`. Response item: `{id, kind, title, body, link, read_at, created_at}`.

## Encrypted object store (P1-0a)

- `services/stored_objects/store.py`: `put(db, *, owner_user_id: uuid.UUID, data: bytes, name: str, mime: str, kind: Literal["vault_document","journal_attachment","report"], member_id: uuid.UUID | None = None) -> StoredObject`; `read(db, object_id: uuid.UUID, *, user_id: uuid.UUID) -> bytes`; `delete(db, object_id: uuid.UUID, *, user_id: uuid.UUID) -> None` (crypto-shredding: the file's own key is destroyed, so the bytes are unreadable afterwards); `usage_bytes(db, user_id: uuid.UUID) -> int`. Table `stored_objects`. The key model is the spec's "Encryption model" (item 05); a master key comes from a new required setting named in the plan.

## Source layer (P1-0b)

- `services/import_/facts.py`: `write_fact(db, *, folio_id: uuid.UUID, fact: str, value: Any | None, state: Literal["known","unknown"], reason: str | None, source: str, as_of: date, import_id: uuid.UUID | None) -> FolioFact` (applies the merge rules of spec section 3: newest wins, same date richer source wins, "not provided" never erases); `read_facts(db, folio_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, dict[str, FolioFactView]]`.
- `services/import_/coverage.py`: `coverage_for_member(db, member_id: uuid.UUID) -> list[MemberCoverageView]` with `source`, `first_date`, `covered_to`, `last_import_id`, `folios_seen`.
- `services/import_/unknown_reasons.py`: `UnknownReason` (`not_in_source`, `only_yes_no`, `blank_in_statement`, `summary_statement`, `folio_not_seen`, `stale`, `history_incomplete`) and `reason_sentence(reason: UnknownReason, **ctx: str) -> str`; the front-end mirror `lib/unknownReasons.ts` holds the same sentences; one copy file each, tests import them.
- `services/mfc_quota.py`: `check(db: Session, member_id: uuid.UUID, now: datetime | None = None) -> QuotaAnswer`, with `QuotaAnswer.kind` in `allowed | wait_until | budget_low | budget_spent | off` and `wait_until: date | None`. Settings under `mfc.quota.*`; the flag `mfcentral` makes it return `off`.

## Freshness (P1-a creates, P1-b extends)

- `services/freshness.py`: `member_freshness(db: Session, member_id: uuid.UUID, now: datetime) -> MemberFreshness` with `status` in `up_to_date | due_soon | outdated | no_statements`, `days: int | None`, `last_date: date | None`, `source: str | None`, `next_due: date | None`. Reads `coverage_for_member` and the two `freshness.*` settings only.

## Events (P1-c2)

- `services/events/registry.py`: `Generator = Callable[[Session, EventContext], list[EventDraft]]`; `register_generator(kind: str, fn: Generator) -> None`; `run_after_import(db, import_id: uuid.UUID) -> int`; `run_nightly(db, now: datetime) -> int` (return the number of events written). `EventDraft(member_id, kind, subject, occurred_on, facts, dedupe_key)`; the flag `from_history` is set by the registry from `coverage_for_member`, never by a generator. Other plans register their own generators (06 folio health, 07 tax lots); events are pulled from tables, never pushed by other code.

## Job recording (P1-ad-1)

- `deploy/leapswitch/scripts/run-job.sh` writes a `job_executions` row at start and end through `scripts/record_job.py start|end` (job name, status, duration, counts, warnings, log excerpt). `job_registry` rows hold `name`, `schedule`, `owner`, `expected_minutes`, `late_after`. Every new cron line added by any plan also adds its registry row.

## Admin (P1-ad-1)

- `api/admin/deps.py`: `require_admin(permission: str) -> Callable[..., AdminUser]` (a FastAPI dependency; permissions are the roles table of the spec); `services/admin/audit.py`: `audit(db, actor: AdminUser, action: str, target: str, *, before: Any = None, after: Any = None, reason: str) -> None` (append-only, hash-chained). Admin routes live under `/admin/api/` and the admin shell under `frontend/src/admin/`. No customer account can authenticate as an admin.

## Tax (P2-a)

- `services/tax/classes.py`: `TaxClass` (`equity_oriented`, `specified`, `other_debt`, `hybrid`, `fof`, `gold`, `international`, `other`) and `tax_class_for(scheme: Scheme, on: date) -> TaxClass` (reads `schemes.tax_class_override` first; today derives from the SEBI category; the body is the seam the debt plan's classifier replaces, so the signature never changes).
- `services/tax/rules.py`: `rule_for(db: Session, tax_class: TaxClass, on: date) -> TaxRule`.
- `services/tax/lots.py`: `build_lots(db: Session, *, member_id: uuid.UUID, scheme_id: uuid.UUID | None = None, as_of: date | None = None) -> list[TaxLot]`; `TaxLot` carries `folio_id`, `scheme_id`, `purchase_date: date | None` (`None` for opening-balance lots), `units`, `cost`, `term`, `grandfathered_cost`, `source_import_ids`.
- `services/tax/report.py`: `tax_report(db, *, member_ids: Sequence[uuid.UUID], tax_year: str) -> TaxReport`; `services/tax/whatif.py`: `run_whatif(db, request: WhatIfRequest) -> WhatIfResult`.

## Vault and reports (P2-b2)

- `services/vault/documents.py`: `save_report(db, *, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID], kind: Literal["tax","journal","what_if"], params: dict[str, Any], pdf: bytes, title: str) -> VaultDocument` (kind `report`, stored through the encrypted store); `list_documents(db, *, user_id: uuid.UUID, member_id: uuid.UUID | None, kind: str | None) -> list[VaultDocument]`.

## Front-end shared names

- `lib/unknownReasons.ts` (above); `features/notifications/` (P1-b) exports `useNotifications()` and `BellButton`; `features/mutual-funds/frame/tabs.ts` lists the tab ids `overview, performance, allocation, holdings, transactions, overlap, tax-and-gains, what-if, journal, vault, other-analytics` (Claude edits this file at each tab task); `lib/pageSections.ts` section ids are owned by P2-b1 (X); every new screen reads `useScope()` for member or family and shows the "Data as on" strip through the existing component.

## Names added by the batch plans (reconciled 1 Dec)

Each name below is defined in the plan named; that plan's task is the source of truth for the full signature. Consumers use these names unchanged.

**P1-0a (settings, notify, store, sources)**
- `services/settings.py`: `KNOWN_SETTING_KEYS: dict[str, tuple[Any, str]]` (key to default and unit); `clear_settings_cache() -> None`.
- `services/notifications/`: `send_required_now(...)` (sign-in codes and head-change notices go out at once, outside the outbox); `register_relevance_check(kind: str, fn: Callable[[Session, Notification], bool]) -> None` and `relevance_ok` (P1-b registers `still_due` for `monthly_reminder` through it); `template_source`, `apply_feedback`, `purge_old`; `delete_for_user(db, user_id: uuid.UUID) -> None` and `export_for_user(db, user_id: uuid.UUID) -> list[dict[str, Any]]` (the pattern every plan with user data follows for the deletion cascade and the data export).
- `services/stored_objects/`: `delete_all_for_user`, `find_duplicate`, `rewrap_all`, `encrypt_small` / `decrypt_small` (small personal values, e.g. a remembered PDF password), `ObjectNotFound`.
- `services/source_watch/registry.py`: `SourceEntry(name, url, expected_host, kind, used_by, users_sent_here=False, cadence="daily", expected_status=200, json_keys=(), url_setting=None)` and `REGISTRY: tuple[SourceEntry, ...]`. Every plan that adds an outside address adds an entry (a test enforces it).

**P1-0b (two ways in)**
- `services/import_/source_rows.py`: `SourceRow` (frozen) and `normalise_row(row: SourceRow) -> NormalizedTransaction`.
- `services/import_/facts.py`: `FACTS`, `PERSONAL_FACTS`, `SOURCES = ("cas_cams", "cas_kfintech", "mfcentral_detailed", "mfcentral_summary")`, `RICHNESS`, `FactDraft`, `fact_history(db, folio_id: uuid.UUID, fact: str) -> list[FolioFactView]`, `rollback_import_facts(db, import_ids) -> int`; nominee shape `{"registered": bool, "names": list[str] | None}`.
- `services/import_/coverage.py`: `source_of(import_rec) -> Literal["cas","mfcentral"] | None`, `update_coverage(db, member_id, import_rec) -> None`, `latest_statement_end(db, member_id) -> date | None`.
- `services/import_/differences.py` (table `source_differences`): `held_counts`, `list_open_differences`, `resolve_difference`.
- `services/mfc_quota.py`: `QuotaAnswer` gains `used: int`, `limit: int`, `can_pull: bool`; `reserve_hit(db, member_id, request_ref: str, now=None) -> MfcHit` (raises `QuotaRefused`); `usage(db, now=None) -> QuotaUsage` (table `mfc_hits`).
- `lib/unknownReasons.ts`: `unknownReasonSentence(reason, ctx?)`, `UNKNOWN_REASON_ACTIONS`.
- Extra tables beyond the ledger's first draft: `folio_fact_history`, `folio_sightings`, `source_differences`, `mfc_hits`.

**P1-ad-1 (admin core)**
- `services/admin/audit.py`: `audit_system(db, action: str, target: str, *, after: Any = None, reason: str) -> None` (lines with no human actor).
- `api/admin/deps.py`: `ANY_ADMIN = "any"`; `require_admin(permission: str, *, touch: bool = True)`.
- `services/admin/today.py`: `register_today_provider(...)` with `TodayContribution(tile, lines, bars)`, `TodayTile`, `NeedLine`, `DataBar` (plans that own a "Today" tile or line register a provider).
- `services/admin/settings_specs.py`: `SETTING_SPECS: dict[str, SettingSpec]`, `register_setting_spec(...)` (every plan that adds a settings key registers its spec so module Rules & settings can edit it).
- `services/admin/job_recording.py`: `start_execution`, `end_execution`, `last_success_at(db, job_name) -> datetime | None` (readers of the old `job_runs` table call this).
- `backend/scripts/job_summary.py`: `emit_summary(**counts)` prints one `JOB_SUMMARY {json}` line.

**P1-a (family, overview)**
- `services/freshness.py`: `NoStatementMember`, `members_added_without_statements(db, *, user_id, older_than_days: int, now) -> list[NoStatementMember]`.
- `mix_for_band(summary: AssetAllocationSummary) -> AssetMixOut` (debt seam).
- `MeResponse.flags: dict[str, bool]` (key `mfcentral` only) and `lib/featureFlags.ts`: `flagEnabled(me, key)`.
- `GET .../portfolio-insights?include=synopsis`; folder `components/members/`.

**P1-b (freshness, folio health, NT screens)**
- `services/freshness.py`: `route_offer(answer: QuotaAnswer, *, last_source, flag_on: bool, responding: bool) -> RouteOffer`, `family_freshness(db, user_id, now) -> list[FamilyFreshnessRow]`, `mfc_is_responding(db, now) -> bool` (seam).
- `services/import_/folio_observations.py`: `FolioObservation`, `record_observations(db, *, import_id, observations) -> None`.
- `services/freshness_reminders.py`: `still_due(db, notification) -> bool`, `notify_no_statement(db, user_id, member_id, now) -> Notification | None`; `worth_noting_facts(db, user_id, now) -> list[str]` (seam; P1-c2 fills it).
- Routes `GET /freshness`, `GET /folio-health`, `POST /folio-health/{folio_id}/{check}/submitted`, `POST /folio-health/{folio_id}/missing/dismiss`, `GET /reminders/settings`, `PUT /reminders/members/{member_id}`.
- Kind `no_statement_member` (request to P1-0a). Columns beyond the ledger: `folios.missing_dismissed_at`, `household_members.reminders_off_at`.
- Front end: `lib/freshness/useFreshness()`, `NotificationsSettingsPanel`.

**P1-c1 (X-Ray)**
- `services/analytics/fund_xray.py`: `is_equity_oriented(scheme) -> bool` (debt seam), `build_fund_xray(...)`; `services/analytics/disclosure_diff.py`: `diff_funds(previous, current, thresholds, actions=()) -> FundDiff`.
- Routes `GET /household/aggregate/fund-xray`, `GET /household-members/{member_id}/fund-xray`; settings `xray.exposure_pct` (0.1), `xray.corporate_actions` (`[]`); print block ids `mf-xr-print-fund-1` to `-3`.

**P3 (What-If)**
- Routes `POST /what-if`, `GET /what-if/funds?q=&limit=20` (ordered by name only), `POST /what-if/save` (makes a Journal note through P1-c2's `create_note`), `POST /what-if/report` (P2-b1 produces; front end `createWhatIfReport`); `paths.mutualFunds.whatIf`; settings key pattern `exit_load.<scheme_id>`.

**P1-c2 (Journal)**
- `services/journal/notes.py`: `create_note(db, *, user_id: uuid.UUID, member_id: uuid.UUID, type_key: str, title: str, body_doc: dict, links: Sequence[NoteLinkIn], snapshot: dict | None = None, **optional) -> JournalNote` (P3's `POST /what-if/save` calls it; type key `fund_note`); `NoteLinkIn`; `doc.ALLOWED_NODES` (editor JSON schema; never HTML).
- `worth_noting_facts(db, user_id: uuid.UUID, now: datetime) -> list[str]` (fills P1-b's seam).
- Events registry additions: `EventContext`, `PriorWindow`, `prior_window` (replaces the contract's "from_history from `coverage_for_member`", which already includes the new import), `RunResult`, `run_after_import_detail`.
- `delete_journal_for_user`, `export_journal_for_user`; additive `ImportConfirmResponse.journal`.
- Front end: `lib/journal/noteIntent.ts` (`openNote`, `useNoteIntent`, `NotePrefill`, `EntrySource`), `components/journal/NoteThisButton.tsx` (other plans' entry points use these, never Journal internals).
- Settings `journal.overlap_rise_pct`, `journal.stock_line_pct`, `journal.silence_months`; job `journal_nightly`.

**P1-c3 (Contacts)**
- `services/contacts/privacy.py`: `delete_for_user`, `export_for_user`; `ContactLinkTarget`, `link_target`, `link_targets`; routes `/contacts/link-targets[?q=|/{id}]`.
- Directory verify queue for P1-ad-2: `list_queue(db, *, status=None)`, `verify_entry(db, entry_id, *, actor, now)`, `fix_entry`, `add_manual_entry`; `build_drafts`, `resolve_arn_details`.
- `lib/contactLinks.ts`: `noteMeetingHref`, `CONTACT_LINK_PARAMS` (the Journal reads `?compose=meeting&contact=<id>`).
- Setting `contacts.register_short_pct`; alert lines `SEBI_REGISTER_SHORT_ALERT`, `DIRECTORY_CHANGED_ALERT`, `SOURCE_EMPTY_ALERT`; REGISTRY entries `sebi_intermediary_register`, `amfi_members_pages`, `irdai_gro_list`.

**P1-ad-2 (Admin modules)**
- `register_setting_family(prefix: str, spec: SettingSpec) -> None` (family `exit_load.`: `{"pct": "0".."5", "days": 1..1095}` or `{"none": true}`); `job_recording.set_progress`.
- Adapters other plans implement: `IntakeGateway` / `register_intake_gateway(impl)` (AMC intake); `TaxRulesAdmin` / `register_tax_rules_admin(impl)` and `register_tax_class_admin(impl)` (P2-a implements both; routes answer 404 until registered).
- `content.current` (consent and content versions; P2-b2 reads it), `email_admin.record_events`, `banners.active`, `GET /site-banner`, `request_guard.unlock_identifier`, `head_change.reissue_undo_link`, `consent_trail`, `mfc_admin.page`.
- `user_data.USER_DATA: tuple[UserTable(model, owner_column, export: bool), ...]`, `EXCLUDED`, `export_bytes(db, account_id) -> bytes`: **the one data-export and deletion registry**; every plan's `delete_*_for_user` / `export_*_for_user` is reached through it, and a test fails if a user table is in neither list.

**P2-a (tax lot engine)**
- `services/tax/rules.py`: `TaxRule` (with the fields P3 reads), `NoTaxRule`, `rule_for(db, tax_class, on, *, bought_on=None)`, `ProfileChoices`, `profile_choices`.
- Profiles: `TaxProfileView`, `member_tax_profile`, `list_profiles`, `save_profile`; routes `GET /tax-profiles`, `PUT /household-members/{member_id}/tax-profile`.
- `services/tax/lots.py` additions: `RealisedSale`, `RealisedPart`, `realised_sales`, `IncomeLine`, `income_lines`, `exemption_used_this_year`, `lots_turning_long_term`; `grandfather_nav`, `missing_grandfather_navs`.
- Case suite `CASES`, `run_case_suite`; `TaxRulesAdminImpl`, `TaxClassAdminImpl` (registered with P1-ad-2).
- `TransactionType.TDS`; setting `tax.turning_long_term_days`; job `tax-lot-reminders`.

**P2-b2 (Vault)**
- `services/vault/`: `VaultFull`, `DuplicateDocument`, `file_document`, `delete_documents`, `stream_document`, `check_room`, `storage_summary`, `close_on_match`, vault `delete_for_user` / `export_for_user` / `on_member_merged`; `lib/pendingImportFile.ts`; `ConsentDocumentType.VAULT_STORING`, `VAULT_FORWARDING`.
- Settings `vault.request_overdue_hours`, `vault.request_expire_hours`, `vault.held_cas_hours`, `vault.sender_allow_list`, `vault.inbox_per_hour`, `vault.registrar_by_amc`; config `vault_inbox_domain`, `vault_inbound_bucket`, `vault_inbound_queue_url`; REGISTRY `cams_soa_request_page`, `kfintech_soa_request_page`.

**P2-b1 (Tax & Gains, Tax Report, Export and Reports; absorbed P3-x)**
- `services/tax/`: `estimate_member`, `MemberEstimate`, `EstimateLine`; `TaxReport`, `MemberTaxPart`, `LotLine`, `AmcGain`; `tax_year_bounds`, `available_tax_years`; routes `GET /household/aggregate/tax-gains`, `GET /household-members/{member_id}/tax-gains`, `GET /tax-gains/years`.
- Reports: `PrintDocument`, `ReportBuilder`, `register_report_kind` (Journal and What-If register their kinds), `run_document`, `rename_report`, `again_params`; routes `POST /reports`, `GET|DELETE /reports/jobs/{id}`, `/reports/jobs/{id}/file`, `/reports/jobs/{id}/document`, `PATCH /reports/{document_id}`, `POST /reports/{document_id}/again`, `POST /what-if/report {request, title}` (503 until P3 merges); print page `/print/document`.
- Front end: `lib/reports/*` (`createReport`, `createWhatIfReport`, `useReportJob`), `components/reports/*`, `GROUP_BADGES`, `paths.mutualFunds.taxAndGains`, `MfTabId "tax-and-gains"`; section ids `tax-and-gains-summary`, `holdings-xray`.

**Additions during wave 1 (owner-approved answers to worker questions, 1 Dec)**
- P1-a: `FundWeightOut.member_names: list[str]` (members holding the fund in the scope, household order; PA-10). `SynopsisOut` gains `plan_split` and `sips`, reusing the existing insights shapes (PA-11), so `SynopsisBand` takes one payload.
- P1-c1: `FundXrayResponse.thresholds: {change_pct, highlight_pct, highlight_sector_pct, exposure_pct}` (Decimal strings from settings).
- P1-0b: the normaliser module is `services/import_/source_rows.py`; `PersonConfirmResult.held: int = 0` (IN-5).
