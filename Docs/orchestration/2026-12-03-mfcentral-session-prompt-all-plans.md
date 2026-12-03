# Prompt for the MF Central session: align with every plan (3 Dec 2026)

Copy everything below the line into the MF Central Claude session. It replaces the shorter
prompt in section 5 of the MF new features plan (that one still holds; this one adds the debt,
Explore, Scorer V2, Admin and staging parts, and what is already built).

---

You are the MF Central integration session. Since your plan
(`Docs/orchestration/2026-11-23-mfcentral-integration-plan.updated.html`) was last updated on
26 Nov, five other plans were written or changed, and part of what MF Central needs is
already built on other branches. Your job in this turn is to bring your plan in line with all
of them. **Don't change any other plan, and don't write code in this turn.** Tell me what
should change elsewhere and I'll decide.

## 1. Read first, in this order

1. `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (v12, 1 Dec). Read section 3
   "Two ways in: CAS and MF Central" in full (what each route gives, the data model, which
   source wins, unknown reasons, rules T1 to T15, scenarios S1 to S16, refresh and the MF
   Central budget), then section 5 "MF Central: what this plan needs" (M1 to M16 and its
   prompt), then sections 6 and 7.
2. `Docs/superpowers/plans/2026-12-01-mf-p1-0b-two-ways-in-plan.md`: the shared code for both
   routes. Its "Same scheme for both routes" paragraph was added 3 Dec.
3. `Docs/superpowers/plans/2026-12-01-mf-owner-decisions.md`, latest on
   `origin/leapswitch-redesign`. Rows A7 (quota placeholders), D25 (no MF Central wording when
   the flag is off) and D26 (folio check digit), and the 2 Dec rule that a CAS arriving after a
   newer MF Central pull is accepted as a facts-only import.
4. `Docs/superpowers/plans/2026-12-01-mf-p1-ad-2-admin-modules-plan.md`: the Admin panel. It is
   built, and nothing is added to it by editing its code.
5. `Docs/orchestration/2026-11-28-debt-funds-plan.html` (v3 of 2 Dec, changed 3 Dec). Read W8
   (side pockets, matured FMPs, wound-up funds, TDS) and "Both ways in" in each W section.
6. `Docs/orchestration/2026-12-01-explore-feature-decisions-v3.html`. Read section 13 ("Built
   in Explore for Scorer V2") and the `option_kind` normaliser.
7. `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md`: sections 5, 10, 11 and
   13. Short version: `Docs/Scorer-V2/2026-12-03-scorer-v2-change-note-for-intern.md`,
   section 7.
8. `Docs/orchestration/mf-migration-ledger.md`: one ledger for every program's migration
   numbers.

## 2. Order of work and where MF Central fits

- **Now:** the MF new features program (including the Admin panel) is finishing its last Opus
  review, then goes to staging as one release. After that: the debt funds plan, then Explore,
  then Scorer V2, each staging-first.
- **MF Central is its own track.** It goes UAT, then pilot, then production, on your plan's
  P0 to P8. None of the other releases waits for MF Central to be live. Its flag (`mfcentral`,
  per account, in Admin) stays off until your P8.
- **Your code builds on the new features release** (branch `mf-candidate` and the
  `batch/p1-0b-*` and `batch/p1-ad-2-*` lanes), not on today's `leapswitch-redesign`. Put this
  dependency in your phases.
- **Migration numbers:** your plan says 0055 for `mfc_requests`. That number is taken. Lanes
  write migrations unnumbered and Claude numbers them at merge from the ledger (debt plan
  Q41). Change your plan to say so.

## 3. Already built for you (check each against your plan)

These exist on the lanes. Your adapter and routes must use them, not build their own:

- **`backend/app/services/import_/source_rows.py`:** `SourceRow` (fields folio, amc,
  scheme_name, isin, amfi, scheme_type, txn_date, txn_type, description, amount, units, nav,
  person_key, balance, stamp_duty, amount_includes_stamp_duty, external_ref,
  route = "mfcentral", stt, tds, is_reversal, reverses_ref) and one `normalise_row` for both
  routes. Your adapter produces `SourceRow`s.
- **`backend/app/services/mfc_quota.py` and the `mfc_hits` table** (`backend/app/models/mfc_hit.py`):
  - `check(db, member_id)` returns the quota answer;
  - `reserve_hit(db, member_id, request_ref)` is called when a QR is requested;
  - `usage(db)` and `available_routes(db, member_id)`.
  - Settings, all through `get_setting`: `mfc.quota.yearly_budget` (12500), `mfc.quota.reserve`
    (500), `mfc.quota.year_start` (01-01), `mfc.quota.member_pulls` (2),
    `mfc.quota.member_period_days` (30), `mfc.quota.family_pulls_per_month` (6),
    `mfc.quota.warn_levels_pct` ([70, 90]).
  - The feature flag is `mfcentral`. Your plan's `MFC_ENABLED` must become this flag. Say
    whether any of your settings duplicate these.
- **Test fixtures:** `backend/tests/fixtures/mfcentral/detailed_alpha_oct.json` and
  `detailed_alpha_nov.json`, and the mock builder `mfc_mock.mfc_result(payload)`
  (P1-0b plan). Your adapter tests should use the same fixtures and add real UAT shapes later.
- **Admin's MF Central page** (`backend/app/services/admin/mfc_admin.py`,
  `frontend/src/admin/features/mf-central/`): quota, usage and the counter. Admin also labels
  routes ("CAS", "MF Central", "CAS and MF Central") and the data-quality queue ("MF Central
  says").
- **Admin hooks for anything new you need:**
  - `register_setting_spec` for a setting;
  - a `JobSpec` in `services/admin/job_catalog.py` for a job (for example your QR-expiry job);
  - `register_today_provider` for a line on the Admin home;
  - `get_setting(db, key, default, on=)` to read a setting.

  Nobody edits the Admin code to add one.
- **Folio facts and coverage** (P1-0b): `folio_facts` with sources `mfcentral_detailed` and
  `mfcentral_summary`, the richness table (MF Central ranks above CAS for KYC, PAN-KYC, tax
  status, lien, units available, redeem and switch allowed), `member_coverage`, `last_route`,
  `missing_folios(..., source="mfcentral")`, the unknown-reason sentences.

## 4. What each plan needs from MF Central

**A. MF new features** (section 5 of its plan, M1 to M16). Still valid. In short:
- `imports.source_cas_type = 'mfcentral'`.
- Folio facts go through the shared merge: the newest value wins; "not provided" never erases.
- Detailed pulls only feed lots.
- `userTrxnNo` becomes `external_ref`.
- Reversal pairs are kept together.
- The from-date is passed as the statement start.
- A pull with nothing new still confirms and moves the covered-to date.
- PAN plus the linked mobile or email is asked at a manual member's first pull.
- Contact data is encrypted with a hash for comparison.
- Every button asks `mfc_quota.check`; Upload CAS is always offered.
- A since-inception pull is used where possible.
- The tax fields: type codes, IDCW payout vs reinvest, merger and switch links, segregated
  units, TDS, tax status.

The MFC questions in its section 5 prompt (trxnDate meaning, amount net or gross of stamp duty,
folio format and check digit, `userTrxnNo` stability) are still open unless your 26 Nov answers
settled them; say which.

**B. Debt funds plan.**
- Classification never depends on the route: both routes end in the same scheme-master
  lookup.
- For the same event both routes must produce the same rows: a TDS row (new `tds` type), a
  side pocket (segregated units; cost split by NAV ratio on the segregation date), IDCW payout
  versus reinvest, a matured FMP (moves to Closed holdings), a wound-up fund.
- Debt scenarios D3 to D5 need MF Central fixtures beside the CAS ones.
- Ask MF Central whether Detailed flags segregated units and separates IDCW payout from
  reinvest (this is M16).

**C. Explore.**
- Explore keys on `scheme_id`.
- It owns one `option_kind` normaliser (`growth`, `idcw_payout`, `idcw_reinvest`, `bonus`,
  `other`). Your option mapping must produce the same values; don't build a second list.
- Nothing else in Explore depends on the route.

**D. Scorer V2.**
- The score is per `scheme_id`: Direct and Regular are scored separately, Growth only, and an
  IDCW holding shows its Growth twin's score. A wrong plan or option on a holding shows the
  wrong score.
- So:
  1. Resolve each scheme by ISIN (then AMFI code) to the same `scheme_id` a CAS gives. ISIN
     already identifies plan and option.
  2. Use `planMode` and `schemeOption` only as a cross-check. Their mapping is unverified: the
     first UAT payload must confirm it. Add this to your P4 tasks.
  3. If plan type can't be resolved, the holding shows "Not scored: plan type unknown". Never
     guess.
  4. Add a parity test: the same folio by CAS and by MF Central resolves to the same
     `scheme_id`s (in IN-14's parity notes).
- The score itself doesn't care which route brought the fund.

**E. CAS importer (shared).**
- Rule T10 changes today's CAS importer in the shared code: a statement with nothing new
  confirms and moves the covered-to date.
- 2 Dec rule: a CAS arriving after a newer MF Central pull, with no new transactions, is
  accepted as a facts-only import when it adds missing or richer folio facts. It keeps its own
  date and never overrides newer status.

**F. Admin.**
- Add nothing by editing Admin.
- Your new settings, jobs and alert lines are registered through the hooks in section 3.
- Your plan's MFC alert emails should follow the pattern the other jobs already use (a
  `PREFIX key=value` log line that the ops email picks up, as with `NAV_PROBLEM` and
  `TBILL_SERIES_STALE`). Check the built Admin and N2 code for the exact mechanism before you
  plan it.

## 5. Known conflicts to resolve in your plan

Recommend a resolution for each; I'll confirm:

1. **Dedup.** Your plan says matching falls back to count matching (`_match_rows`) because
   Detailed rows carry no balance. P1-0b adds a first pass that matches by MF Central's ID,
   links a unique near match and holds an ambiguous folio. Your plan should describe P1-0b's
   pass, not the fallback.
2. **Summary pulls.** Your Q2 says detailed only, and a summary shows "start again". New
   features M8 asks whether a facts-only Summary pull is allowed for the flags only Summary
   carries (mobile, lien, units available, redeem or switch allowed). Keep Q2 unless MFC
   confirms Detailed can't carry them; say which.
3. **The flag.** `MFC_ENABLED` versus the Admin flag `mfcentral` (per account). Use the Admin
   flag; with it off, no MF Central wording appears anywhere (D25).
4. **The hit counter.** Your plan's counter versus `mfc_hits` and `mfc_quota`. Use the built
   ones.
5. **Migration 0055:** numbered at merge from the ledger.
6. **Anything else** you find when you read the built code against your plan.

## 6. What to send back

1. What changed in your plan, section by section.
2. The conflicts above, each with your recommended resolution.
3. New questions for MF Central, numbered and ready to email. Leave out anything already
   answered on 26 Nov; say which earlier answers cover which points.
4. Your phases P0 to P8 re-ordered against the order in section 2, marking which tasks need
   the new features release merged first.
5. Anything another plan should change. Don't edit it; list it for me.
