# Handoff c2-run4: C2-7 Maharashtra stamp duty, dated rules, sign-off flag (owner approved 16 Dec 2026)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c2b`. **Branch:** `batch/q-c2-stamp-be` (new, from `batch/q-int`, Alembic head is 0098). Rules as in `2026-12-16-qf-common-rules-codex.md`. Read `Docs/orchestration/2026-12-16-maharashtra-stamp-duty-findings.md` first: it says what is verified and what is not. **Never invent or round a rate. Delhi stays unsupported (no rows).**

## Facts you are encoding (already decided)
- Official base duty, Article 25(b): municipal corporation (Pune) **5%**. Women who are the ONLY purchasers of a residential unit pay **1 point less (4%)** from **1 Apr 2021** (order of 31 Mar 2021). Joint with a man = male rate. Commercial and land: no concession.
- Metro cess **1%** applies again from **1 Apr 2022** (in abeyance 1 Apr 2020 to 31 Mar 2022, so cess 0 in that window; before 1 Apr 2020 out of scope).
- A possible **further 1%** in Pune (a "local body tax") is UNCONFIRMED. Pune "urban" rows therefore ship **disabled** (`needs_signoff = true`). The owner approved: supported dates start **1 Apr 2022**; earlier purchase dates return no estimate ("not loaded; enter yours").
- Registration 1%, cap 30,000 rupees: unchanged.

## Today's problem
`backend/data/stamp_duty_rules.json` (18 rows, state MH) has every row `effective_from = 2026-12-10`, so any earlier purchase date finds no rule; `urban` rows carry `cess_pct = 2` (includes the unconfirmed point) and say "third-party guide". `estimate()` in `app/services/real_estate/stamp_duty.py` already picks the newest rule on or before the date.

## Tasks (tests first)
1. **Migration `backend/alembic/versions/0099_stamp_duty_rule_source.py`** (down_revision `0098`): add to `stamp_duty_rules` `needs_signoff boolean not null default false` and `source_kind text not null default 'third_party'` (values `act`, `order`, `notification`, `third_party`). Reversible (drop both). Update the model `StampDutyRule` in `app/models/real_estate_ref.py` and bump the `HEAD_REVISION` pin in `backend/tests/test_migrations.py` from `"0098"` to `"0099"`.
2. **Seed `data/stamp_duty_rules.json`**: add the two fields to every row and `load_seed` (also update existing rows by key, as it does now). Rewrite the Maharashtra rows:
   - `metro_cess` area (Mumbai region), all property and buyer kinds: effective `2022-04-01`, duty 5 (residential female 4), cess 1, `source_kind` `notification`, `needs_signoff false`, note citing the Act and the metro-cess notifications.
   - `urban` area (Pune and other corporations), residential: male and joint duty 5, female 4, cess **1**, effective `2022-04-01`, `needs_signoff true`, note "second 1% local body tax unconfirmed; do not enable until confirmed".
   - `urban`, commercial and land: duty 5, cess 1, effective `2022-04-01`, `needs_signoff true`.
   - `source_notification_url`: the Act PDF `https://cdnbbsr.s3waas.gov.in/s36a4cbdaedcbda0fa8ddc7ea32073c475/uploads/2025/11/20251113533056908.pdf`; for the female rows the women's order `https://cdn.taxguru.in/wp-content/uploads/2021/04/Stamp-Duty-Concession-for-Womens-31-03-2021.pdf` and `source_kind` `order`.
3. **`estimate()`**: skip rules with `needs_signoff` true (they behave as if absent: return `None`). Everything else unchanged; `StampDutyEstimate` gains `source_kind: str = "third_party"`.
4. **Tests** in `backend/tests/core/test_stamp_duty_purchase_date.py` (DB-backed like the existing stamp tests; call `load_seed`): `test_metro_cess_residential_male_80_lakh_on_or_after_apr_2022` (duty 5.00% + cess 1.00% = 4,80,000, registration 30,000 capped, total 5,10,000), `test_metro_cess_female_sole_residential_is_one_point_lower` (4% + 1% = 4,00,000), `test_commercial_female_gets_no_concession`, `test_joint_buyer_uses_male_rate`, `test_purchase_before_2022_04_01_returns_none`, `test_urban_pune_rules_are_disabled_until_signoff` (urban residential male on 2026-06-01 returns `None`), `test_enabling_signoff_row_makes_it_visible` (flip the flag in the test DB and assert 5%+1% = 4,80,000 duty for 80 lakh), `test_delhi_returns_none`, `test_response_has_source_and_kind`. Update any existing stamp-duty test whose expectation changed with a comment saying why; do not weaken others.
5. **Do not** change the HTTP route or response model type (`StampDutyEstimate | None`); the screens treat `null` as "not loaded; enter yours".

## Report
CODEX REPORT block: files, RED then GREEN commands with counts, the final JSON of the 9 seed-row groups (key fields only), and the list of API tests Claude should run (`tests/api/test_real_estate.py`, the real-estate flag tests). No git of any kind. No API TestClient or Postgres tests.
