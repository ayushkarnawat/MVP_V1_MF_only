# ADR-025: Debt funds: one shared classifier, kept debt data, debt yardsticks and flagged scenarios

**Status:** Accepted; built and frozen as `debt-rc` (`d2be5d75`, migrations 0070 and 0071), staged 5 Dec 2026 (`Docs/orchestration/2026-12-05-staging-deploy-record-debt.md`). The debt hypothetical-scenario numbers are **drafts awaiting the finance advisers' check**; their flag stays off.
**Date decided:** 2 Dec 2026 (all 44 questions decided; Q1: debt ships as its own release after the MF release), 3 to 4 Dec 2026 (owner answers P4 and P5).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
Debt and debt-like funds were treated as one bucket. The owner wanted them as accurate as equity funds, using the bond data fund houses already publish.

## Decision
1. **One classifier** (`backend/app/services/fund_classification.py`) decides asset class, debt type, tax class and how it was decided; every caller switches to it (P0).
2. **Data capture (P1, migration 0070):** the disclosure parser keeps the debt columns it threw away (rating, instrument kind, maturity and similar; `debt_instruments.py`, `debt_ratings.py`, `debt_numbers.py`).
3. **Yardsticks and risk (P3, migration 0071):** peer statistics and classification logs (`peer_median.py`, setting `debt.peer_min_funds`, default 6 under the Scorer V2 peer rule O9); the risk-free rate is one dated 91-day T-bill series loaded by `tbill-series-daily` (`risk_free.py`, `tbill_series.py`, backfill by script at one request per second with attribution; a failed fetch alerts and is never filled with invented dates).
4. **Debt screens (P2)** and **special cases (P5):** side-pocket split by NAV ratio with the holding period from the original purchase; returns on the gross payout with TDS shown as a credit; the section 10 tax-class table with a category-plus-declared-treatment method for the 65% equity test; unknown cost is never invented.
5. **Scenarios (P4):** five yield changes and a spread table stored as unapproved Admin rows; the owner is the Reviewer who approves them after the finance advisers check the numbers; `scenario_hypotheticals` flag (and `scenario_hypotheticals_enabled=False` default) keeps hypotheticals off; `CREDIT_SPREAD_NOTE` stays null.
6. Hypotheticals also need a markets-literate sign-off on values and a compliance-reviewed SEBI disclaimer before the flag flips (release gates since 8 Oct 2026).

## Consequences
Six Postgres-only test failures were open at the 4 Dec MF staging (record: `session.md`); debt Postgres tests are run by the manager and listed in the staging guide. The scenario hypothetical buckets were widened from 4 to 8 for attribute 11 only, leaving the 4-bucket `asset_class_bucket()` untouched.

## Not recorded
The adviser-checked values for the P4 tables; whether the flag is on anywhere.

## Evidence
`Docs/superpowers/plans/2026-12-02-debt-*.md`; `Docs/orchestration/2026-11-28-debt-funds-plan.html`; `decisions.md` 8 Oct, 3 Dec, 4 Dec 2026; `backend/app/services/analytics/{debt_*,risk_free,tbill_series,peer_median,scenario_*}.py`; migrations 0070, 0071.
