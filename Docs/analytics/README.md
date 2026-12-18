# Analytics planning records (Oct 2026)

**Status: Historical.** **Last reviewed:** 2026-12-18 against `36a7d8f1` (`qa-fixes-rc2`, Alembic 0099). These are dated specs, plans, investigations and visual maps from the two analytics sub-projects. They are kept as the record of why things were built; **they are not rewritten** and may disagree with the code. For the current system use `Docs/PRDs/PRD-04-MF-Analytics-Dashboard.md`, `Docs/Calculation-Reference.md` and `Docs/PRDs/Database-Schema-Unifolio.md`.

| Attribute (PDF number) | Records here | Built state at rc2 |
|---|---|---|
| 04 Fund manager allocation | `2026-10-08-attribute-04-*`, `2026-10-09-attribute-04-*`, `plans/...attribute-04...` | Built (`fund_manager_*` services; monthly job `fund-managers-monthly`; factsheet access gaps open, see `session.md`) |
| 09 Mutual fund ranking (composite) | `2026-10-08-attribute-09-*`, `plans/...attribute-09...` | Not built as specified; composite tables dropped (migration 0048); replaced by Fund Scorer V2 (PRD-11, ADR-018) |
| 11 Scenario simulator | `2026-10-08-attribute-11-*`, `plans/...attribute-11...` | Built (PRD-21; `scenario_engine.py`) |
| 12 TRI benchmark sourcing | `plans/...attribute-12...`, `investigations/2026-10-06-tri-sourcing-*` | Benchmark registry built (79 indices); whether TRI series are loaded was not re-verified |
| 14 Investment and withdrawal | `2026-10-08-attribute-14-*`, `plans/...attribute-14...` | Built (`investment_withdrawal.py`) |
| 02, 06, 10, 13, 15 look-through consumers (sub-project 2) | `2026-10-09-sub-project-2-*`, `2026-10-12-attributes-02-06-10-13-15-*`, `plans/` | Built (look-through, cap allocation, overlap, valuation; ADR-023 sets sourcing policy) |
| AMC portfolio disclosure sourcing | `investigations/` (spike batches A to D, reconciliation) | Built as the disclosure jobs (`Docs/Background-Jobs-Reference.md`) |
