# ADR-015: Money and numbers are Decimal; one XIRR implementation; fixed rounding places

**Status:** Accepted (a project non-negotiable since the first backend, formalized here from scattered decisions).
**Date decided:** 2026-07 (original `calc.py`), reinforced 7 Aug 2026 (a `Decimal`-never-`float` bug fixed on the dashboard), 26 Oct 2026 (frontend formatting rules C68), 23 Nov 2026 (single XIRR for assets).
**Deciders:** Owner, Claude.
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
Financial figures must reconcile to the paisa across the dashboard, analytics, the PDF export and asset modules.

## Decision
1. **Backend money, units, NAV, grams and areas are `Decimal`.** Rounding places live in `backend/app/core/decimal_utils.py`: units 3 dp, amounts 2 dp, NAV 4 dp, grams 4 dp, area 4 dp, all `ROUND_HALF_UP`. Database columns are `Numeric`. A float in a money path is a defect; the asset cash-flow service rejects floats explicitly (`services/assets/cash_flows.py::_reject_float`) and the tax rule admin refuses rule data containing a float.
2. **Stamp duty is stored and counted in cost and cash flows** (`transactions.stamp_duty`, migration 0032, 8 Oct 2026), through one helper used by every lot replay.
3. **One XIRR.** All returns for all asset classes go through `backend/app/services/analytics/xirr.py` (ADR-008 item 2). A second, faster solver (`xirr_fast`, same Newton method and tolerance) is used only for windowed benchmark numbers; the two may differ only for absurd rates above about 1e9 a year (MB3b, C42 to C47).
4. **Dates shown to people are India time** (`backend/app/core/time_format.py`).
5. **Frontend** formats from the digit string, never through a float: half-up rounding, the minus sign before the rupee sign, no negative zero, lakh from 1,00,000 and crore from 1,00,00,000 with carry, percent inputs are percent numbers (C68, 26 Oct 2026). The words "pp" are not used in the UI; write "%" (owner, 1 Dec 2026).
6. **Known exceptions that are not money:** `float()` is used for parsing Excel serial dates (`portfolio_disclosure_parsing.py`) only.

## Consequences
Rounding conventions are fixed by tests (for example stamp-duty tolerance in the synthetic gate: 1 rupee plus what a 4 dp NAV can round on that fund's units).

## Evidence
`backend/app/core/decimal_utils.py`; `decisions.md` 7 Aug, 8 Oct 2026; `Docs/orchestration/ui-redesign-decisions-register.md` C8, C11, C42 to C47, C67, C68; `AGENTS.md` non-negotiables.
