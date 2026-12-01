# MF New Features: P3 What-If Rebalancing and Tax Impact (item 03)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans, task by task. Steps use checkbox (`- [ ]`) syntax. Read `Docs/orchestration/wave-common-rules.md` first; it wins where it differs. Read the master plan, the cross-plan contracts and the packet standard first. This program runs the **orchestrator and workers** strategy: Claude orchestrates; Codex builds the back end and the front-end foundation and red tests; Antigravity builds the front-end UI from very detailed packets.

**Goal:** A member-scoped What-If tab and API that answer one question: "If I sell these funds and move the money to others, what is my extra expected return after tax and costs?" Five steps (sell, replace, costs, assumptions, compare), blocked units listed with reasons, every rupee from sale value to reinvestable shown with its rule, keep versus switch after tax, break-even, a 5 x 5 grid, a per-year chart, and saving to the user's own Journal. Built to match mockup set `03` states 1 to 8, and to reproduce the spec's figure table to the rupee.

**Architecture:** One pure module (`whatif_math.py`) holds all arithmetic in `Decimal` and takes every rate and limit as an argument, so the known-answer tests need no database. One selection module (`whatif_lots.py`) chooses FIFO lots from P2-a's engine and sorts units into usable and blocked. One assembly module (`whatif.py`, the contract's `run_whatif`) is stateless: it reads, computes, returns, and writes nothing. Three routes (run, fund search, save). The front end adds `features/mutual-funds/whatif/` and a tab. No migration: exit-load rows are `app_settings` keys (Conflict 3) and saved notes use P1-c2's tables.

**Tech Stack:** Python 3.14, FastAPI, SQLAlchemy, Pydantic, pytest; React 19, TypeScript, Vite, Vitest (`fireEvent`), Tailwind tokens, lucide-react.

**Spec:** `Docs/orchestration/2026-11-26-mf-new-features-plan.html` (v12), item **03** "What-If Rebalancing & Tax Impact" (spec lines 1012 to 1076: the figure re-check table 1022 to 1031, "How it works, exactly", edge cases, data it needs, back end, front end, compliance); decisions Q16, Q17, Q18, Q21, Q33 to Q35, Q38, Q61 (spec section 8). Mockups: set `03` states 1 to 8 (authoritative).

## Global Constraints

This plan inherits the master plan's Global Constraints. Values specific to this plan, copied from the spec:

- **Scope:** one member (tax, the Rs 1.25 lakh exemption and the slab belong to one PAN). The family view shows a "pick a member" step first.
- **Sell:** one or more funds of that member, each by Rs, units or %; FIFO per folio; the user picks the folio or we take the oldest lots first and say so. **Replace:** 1 to 3 funds searched by name, split adds to 100%. **Returns:** one per side; **blank, no defaults** (Q21); **horizon 1 to 30 years, default 10**.
- **Per lot:** cost for tax is grandfathered where it applies (higher of actual cost and the lower of the 31 Jan 2018 value and the sale value); term from the holding period and the fund's tax class on the sale date; exit load if the lot is inside the load period, and it reduces the sale value.
- **Set-off within the sale:** short-term losses against short-term then long-term gains; long-term losses only against long-term gains; earlier years' carry-forward is out of scope.
- **Tax:** long-term gain minus the unused exemption (Rs 1.25 lakh minus what item 07 shows as used this year, editable) at the long-term rate; short-term at the short-term rate; slab rate for specified and debt funds; surcharge capped at 15% on these gains, by income band; 4% cess. **Costs:** STT 0.001% on equity-oriented sales; stamp duty 0.005% on the new purchase. **Reinvestable = sale value - exit load - STT - tax - stamp duty.**
- **Grow and compare:** keep side = sale value at the keep CAGR; switch side = reinvestable at the switch CAGR; at year H both sides are taxed as if sold, the exemption once each; a switch fund held under 12 months at H is short-term. **Break-even:** bisection on the switch CAGR to 0.01%. **Grid:** 5 x 5, keep CAGR +/-2% by rows, switch CAGR +/-2% by columns, centred on the inputs. **Projection:** the after-tax difference if sold in each year 1 to H.
- **Everything `Decimal`;** rupees round half-up only for display; rates and limits come from the rule table by date, never from code.
- **Known-answer figures (spec lines 1022 to 1031):** tax Rs 27,420 (27,419.60); reinvestable Rs 9,71,221 (stamp Rs 49); values after 10 years Rs 28,39,421 and Rs 32,96,875; tax in year 10 Rs 2,64,475 and Rs 2,86,085; after-tax difference +Rs 4,35,844 (1.58% a year); break-even 11.1528%; at equal returns (11% both) keeping ends Rs 33,234 higher; the before-tax break-even for contrast 11.32%.
- **Compliance text on every step (fixed):** "This is a calculator, not a recommendation. You choose the funds and the returns." (the mockup banner continues "Nothing here suggests what to buy or sell."), plus the standard line. No ranking, scoring, sorting by return, suggested funds, "switch now" or transaction links. **Owner gate (Q61): the owner reviews and accepts the disclaimer wording before the release; a formal legal review can come later.** Saved results go to the user's own Journal.
- **Both ways in:** lots come from our transactions, so CAS-only, MF Central-only and mixed members all work. Lien and "redemption allowed" exist only as MF Central facts (`lien`, `redeem_allowed`, P1-0b); a CAS-only member sees "Pledges not checked: your statement doesn't show them". ELSS lock-in works from transaction dates in both.
- **Size:** 10 to 12 working days after P2-a (spec); build order 3.

## Review Focus

1. **A wrong tax number:** a lot grandfathered wrongly, a short-term loss netted against the wrong side, the exemption applied twice or to a slab-taxed fund, surcharge above the 15% cap, tax rounded before the cess. [Task 1: `test_pdf_example_tax_and_reinvestable`, `test_set_off_rules`, `test_exemption_once_per_side`, `test_surcharge_capped_at_fifteen_percent`]
2. **Units sold that cannot be sold:** an ELSS instalment inside its 3 years, an opening-balance lot with no date, or a pledged unit going into the sale; or a request larger than the usable units returning a partial result. [Task 2: `test_elss_instalment_lock_in_per_lot`, `test_unknown_date_lot_is_blocked`, `test_sale_over_usable_units_is_refused`]
3. **A silent assumption:** exit load treated as zero when unknown; a debt or specified fund taxed at an equity rate when the slab is missing; a result shown before both returns are typed. [Task 3: `test_unknown_exit_load_asks_the_user`, `test_missing_slab_withholds_result`, `test_result_is_null_until_returns_present`]
4. **Wrong person or doubled money:** another account's member, the family scope, or the client adding amounts that the server already added. [Task 4: `test_member_of_another_account_is_404`, `test_family_scope_is_refused`; Task 6: `test_amounts_come_from_the_response`]
5. **Advice by accident:** fund search ranked or sorted by anything but name, a suggested fund, a "switch now" word, or the fixed text drifting between the server and the screen. [Task 4: `test_fund_search_is_alphabetical_and_unranked`, `test_copy_parity`; Task 6: `test_no_advice_words`]

## Waits for, branches and folders

- **Waits for:** P2-a merged into `mf-candidate` (tax lots, rule table, tax class, member tax profile; Conflict 1); P1-0a settings reader (`get_setting`); P1-0b facts (`read_facts`); P1-c2 notes service (Conflict 2); the Admin exit-load rows exist only as `app_settings` keys, so P1-ad-1's settings writer is enough to enter them. Task 1 starts at once (pure). P2-b1 (X) is **not** awaited: the PDF button is wired through a prop (Task 8).
- **Branches and folders** (master rules): integration `batch/p3` cut from `mf-candidate`; Codex back end `batch/p3-be`; red tests `batch/p3-rt`; Antigravity clone `ag/whatif` (folder `C:\Users\Dell\ag-p3`); worktrees `C:\Users\Dell\lanes\unifolio-p3`, `...-p3-be`, `...-p3-rt`. `wave-fe-check.sh` lane names: **`p3`** and **`ag-whatif`** (Claude adds both `case` lines in master Task M1). Lanes: Codex-2 (wave 3), AG-1 or AG-2, whichever is free.
- **Alembic:** no migration (master ledger: "P3, P2-b1 (X): none").

## File Structure

| File | Create / Modify | Responsibility |
|---|---|---|
| `backend/app/services/tax/whatif_math.py` | Create | Pure `Decimal` functions: grandfathering, set-off, tax, reinvestable, growth, year-H tax, break-even, grid, projection, rounding. No database. |
| `backend/app/services/tax/whatif_lots.py` | Create | FIFO selection over `build_lots`, the by-amount/units/% conversion, blocked units with reasons, the SIP fact line, the 31 Jan 2018 value. |
| `backend/app/services/tax/whatif_exit_load.py` | Create | `ExitLoadRule`, `exit_load_for`, the per-lot load, "ends in N days". |
| `backend/app/services/tax/whatif_schemas.py` | Create | Pydantic request and response (Decimals as strings). |
| `backend/app/services/tax/whatif_copy.py` | Create | Fixed text (disclaimer, standard line, blocked reasons, fact lines): one copy, tests import it. |
| `backend/app/services/tax/whatif.py` | Create | `run_whatif` (the contract), stages, withheld states, `whatif_note_doc`. |
| `backend/app/api/what_if.py` | Create | `POST /what-if`, `GET /what-if/funds`, `POST /what-if/save`. |
| `backend/app/main.py` | Modify (Claude, one `include_router` line) | Register the router. |
| `backend/tests/services/tax/test_whatif_math.py` | Create | Known-answer tests of the pure module. |
| `backend/tests/services/tax/test_whatif_lots.py` | Create | Selection, blocking, exit load. |
| `backend/tests/services/tax/test_whatif.py` | Create | Assembly, stages, withheld, both ways in, no writes. |
| `backend/tests/api/test_what_if_routes.py` | Create | Routes, ownership, scope, save, search. |
| `frontend/src/features/mutual-funds/whatif/whatIfTypes.ts` | Create | TypeScript mirror of the request and response. |
| `frontend/src/features/mutual-funds/whatif/whatIfCopy.ts` | Create | Every string, verbatim from the mockup states. |
| `frontend/src/features/mutual-funds/whatif/whatIfApi.ts` | Create | `runWhatIf`, `searchFunds`, `saveWhatIfNote`; the report button calls P2-b1's `createWhatIfReport` from `lib/reports` (reconciled 1 Dec, one name). |
| `frontend/src/features/mutual-funds/whatif/whatIfLogic.ts` | Create | Step state machine, input validation, heat alpha, bar height, lakh label. No money arithmetic. |
| `frontend/src/features/mutual-funds/whatif/useWhatIf.ts` | Create | Draft state across steps, debounced call, member pick. |
| `frontend/src/features/mutual-funds/whatif/WhatIfPage.tsx` | Create | Page shell: header, tab strip slot, step bar, banner, member chip, steps. |
| `frontend/src/features/mutual-funds/whatif/StepBar.tsx`, `MemberChip.tsx`, `PickMember.tsx` | Create | Step bar, member chip line, pick-a-member step. |
| `frontend/src/features/mutual-funds/whatif/SellStep.tsx`, `LotsTable.tsx`, `BlockedUnits.tsx` | Create | States 1 and 5. |
| `frontend/src/features/mutual-funds/whatif/ReplaceStep.tsx`, `FundSearchBox.tsx` | Create | State 2. |
| `frontend/src/features/mutual-funds/whatif/CostsStep.tsx`, `ExitLoadPrompt.tsx` | Create | States 3 and 4. |
| `frontend/src/features/mutual-funds/whatif/AssumptionsStep.tsx` | Create | State 6. |
| `frontend/src/features/mutual-funds/whatif/CompareStep.tsx`, `ResultTable.tsx`, `SensitivityGrid.tsx`, `YearBars.tsx` | Create | State 7, and the save action leading to state 8. |
| `frontend/src/features/mutual-funds/whatif/whatif.css` | Create | Only the classes the packet names (step, heat); values from tokens. |
| `frontend/src/features/mutual-funds/fixtures/whatIfFixtures.ts` | Create | The mockup's invented data and one named fixture per state. |
| `frontend/src/features/mutual-funds/types.ts`, `frame/MutualFundsFrame.tsx`, `frame/ComingSoonPages.tsx` | Modify (Claude) | Tab id `what-if`, tab entry, route. |
| `frontend/src/shell/nav/paths.ts`, `frontend/src/shell/routes/portfolio-mutual-funds-what-if.route.tsx` | Modify / Create (Claude) | `paths.mutualFunds.whatIf(opts?)`, route registration. |
| `frontend/src/features/individual-fund/FundPageFrame.tsx`, `frontend/src/features/mutual-funds/overview/HoldingsTable.tsx` | Modify (Claude) | The two entry points (Q35); plain links, no feature import. |
| `frontend/src/features/mutual-funds/guards.test.ts` | Modify (Claude at merge) | Bump the file count. |

## Task list

| Id | What | Builder | Size (d) | Gate |
|---|---|---|---|---|
| T0 | Branches, folders, lane cases, baseline | Claude | 0.2 | none |
| T1 | `whatif_math.py`: all arithmetic, known-answer tests | Codex-BE | 1.8 | G1 |
| T2 | Lots, blocked units, exit load | Codex-BE | 1.7 | G1 |
| T3 | `run_whatif` assembly, stages, withheld, schemas | Codex-BE | 1.5 | G1 |
| T4 | Routes, fund search, save to Journal, copy parity | Codex-BE | 1.3 | G1; Claude runs API tests |
| T5 | Router line, full affected set, old-link check | Claude | 0.2 | whole-branch review |
| T6 | Front-end foundation: types, copy, API, logic, fixtures, red tests (all screens) | Codex-RT | 1.8 | none |
| T7 | Screen A: member pick, step bar, sell, lots, units we can't use (states 1, 5) | Antigravity | 1.1 | M3 |
| T8 | Screen B: replacement, costs, exit load unknown (states 2, 3, 4) | Antigravity | 1.2 | M3 |
| T9 | Screen C: assumptions, compare, save (states 6, 7, 8) | Antigravity | 1.4 | M3 |
| T10 | Tab, route, two entry points, guard count, screenshots, fidelity gate | Claude | 0.8 | M3; **owner gate: disclaimer wording (Q61)** |

Total 12.0 days (spec: 10 to 12). T1 to T3 are sequential in one lane; T6 starts at once with T1 (it needs only the response shape in T3's schemas, which Claude fixes first, see T3 Step 1).

---

## Task 0: Lane setup (Claude)

- [ ] **Step 1:** Cut `batch/p3` from `mf-candidate` once P2-a is merged; create the `-be` and `-rt` branches and worktrees; add the `p3` and `ag-whatif` cases to `wave-fe-check.sh`; run `wave-fe-check.sh p3 types` on the untouched lane to prove it.
- [ ] **Step 2:** Record the baseline (affected test files, Alembic head) and write the Codex handoff docs (`2026-12-xx-p3-<task>-handoff.md`) from the template, with this header above each code block: **Worker: Codex-2; folder: `C:\Users\Dell\lanes\unifolio-p3-be`; branch: `batch/p3-be`; new or reuse.**
- [ ] **Step 3:** Confirm P2-a's real names against the list in Task 3 "Consumes"; any difference goes to the owner (Conflict 1) before Task 3.

---

## Task 1: The arithmetic (Codex-BE)

**Files:**
- Create: `backend/app/services/tax/whatif_math.py`
- Test: `backend/tests/services/tax/test_whatif_math.py`

**Interfaces:**
- Consumes: nothing (pure; the rates arrive as arguments).
- Produces (all `Decimal`, no rounding inside except where named):
  - `@dataclass(frozen=True) class LotSale`: `cost: Decimal`, `value: Decimal` (sale value before exit load), `long_term: bool`, `grandfather_value: Decimal | None` (units x NAV on 31 Jan 2018, only for lots bought before 1 Feb 2018 that are equity-oriented), `rate_key: Literal["equity","slab"]`.
  - `@dataclass(frozen=True) class TaxRates`: `stcg: Decimal`, `ltcg: Decimal`, `exemption: Decimal` (the unused part, already net of `exemption_used`), `slab: Decimal | None`, `surcharge: Decimal` (already capped), `cess: Decimal`, `stt: Decimal`, `stamp: Decimal`.
  - `cost_for_tax(actual_cost: Decimal, grandfather_value: Decimal | None, sale_value: Decimal) -> Decimal` = `max(actual_cost, min(grandfather_value, sale_value))` when `grandfather_value` is not `None`, else `actual_cost`.
  - `gains_after_set_off(lots: Sequence[LotSale]) -> SetOff` with `SetOff(short_gain, long_gain, slab_gain)` (non-negative; per rule: short losses against short then long; long losses only against long; slab-taxed lots net among themselves).
  - `tax_on_sale(lots: Sequence[LotSale], rates: TaxRates) -> TaxLines` with `TaxLines(long_tax, short_tax, slab_tax, surcharge, cess, total)`; `total` is **not rounded**; surcharge is `surcharge x (long+short+slab tax)`; cess is `cess x (tax + surcharge)`.
  - `round_rupee(x: Decimal) -> Decimal` (half-up to whole rupees, for display and for the cost-line step).
  - `reinvestable(sale_value, exit_load, stt, tax_rounded, stamp) -> ReinvestLines` with `ReinvestLines(stt, stamp_duty, reinvestable)`: `stt` is passed in; `reinvestable = round_rupee((sale_value - exit_load - stt - tax_rounded) / (1 + stamp))`, `stamp_duty = sale_value - exit_load - stt - tax_rounded - reinvestable`.
  - `grow(amount: Decimal, cagr: Decimal, years: Decimal) -> Decimal` = `amount x (1 + cagr) ** years` (Decimal power; `getcontext().prec` set to 40 inside a local context).
  - `compare_at_horizon(keep: Sequence[LotSale], switch: Sequence[LotSale], keep_cagr, switch_cagr, horizon_months: int, rates_keep: TaxRates, rates_switch: TaxRates) -> HorizonResult` with `HorizonResult(keep_value, switch_value, keep_tax, switch_tax, keep_after_tax, switch_after_tax, difference)`. `keep` lots are the sold lots (their `value` is today's sale value and `cost` the cost for tax **at the horizon**, recomputed with `cost_for_tax` against the grown value); `long_term` for each keep lot is re-derived by the caller and passed in; `switch` lots are the bought funds with `cost` = their reinvested amount, `long_term = horizon_months > 12` (held under or exactly 12 months is short-term).
  - `difference_per_year(difference: Decimal, keep_after_tax: Decimal, years: int) -> Decimal` = `((switch_after_tax / keep_after_tax) ** (1 / years) - 1)`; the "about 1.6% a year" figure (spec: 1.58%).
  - `break_even(f: Callable[[Decimal], Decimal], lo: Decimal = Decimal("0"), hi: Decimal = Decimal("0.5"), tol: Decimal = Decimal("0.0001")) -> Decimal` where `f(switch_cagr)` is the after-tax difference; bisection until `hi - lo <= tol`; returns the midpoint; raises `NoBreakEven` when `f(lo)` and `f(hi)` have the same sign.
  - `sensitivity_grid(f: Callable[[Decimal, Decimal], Decimal], keep_cagr: Decimal, switch_cagr: Decimal) -> list[list[Decimal]]`: rows `keep_cagr + (-2,-1,0,1,2) %`, columns `switch_cagr + (-2,-1,0,1,2) %`; cell `f(keep, switch)`; the centre is the user's case.
  - `projection(f: Callable[[int], Decimal], horizon_years: int) -> list[Decimal]`: `[f(1), ..., f(H)]`.

**Fixture constants for the tests (one block at the top of the test file):**

```python
D = Decimal
LOTS = [  # state 1 of the mockup: Beacon Large Cap Fund, Rs 10,00,000 sold on 20 Nov 2026
    LotSale(cost=D(195000), value=D(410000), long_term=True, grandfather_value=D(260000), rate_key="equity"),
    LotSale(cost=D(320000), value=D(460000), long_term=True, grandfather_value=None, rate_key="equity"),
    LotSale(cost=D(100000), value=D(130000), long_term=False, grandfather_value=None, rate_key="equity"),
]
RATES = TaxRates(stcg=D("0.20"), ltcg=D("0.125"), exemption=D(125000), slab=None,
                 surcharge=D(0), cess=D("0.04"), stt=D("0.00001"), stamp=D("0.00005"))
```

- [ ] **Step 1: Write the failing tests** (names and assertions):

```python
def test_cost_for_tax_grandfathering_cases():
    assert cost_for_tax(D(195000), D(260000), D(410000)) == D(260000)   # higher of cost and lower of FMV and sale
    assert cost_for_tax(D(195000), D(260000), D(230000)) == D(230000)   # sale below FMV: lower of the two is the sale value
    assert cost_for_tax(D(300000), D(260000), D(410000)) == D(300000)   # actual cost higher
    assert cost_for_tax(D(195000), None, D(410000)) == D(195000)        # no grandfathering

def test_pdf_example_tax_and_reinvestable():
    sold = [replace(l, cost=cost_for_tax(l.cost, l.grandfather_value, l.value)) for l in LOTS]
    tax = tax_on_sale(sold, RATES)
    assert (tax.long_tax, tax.short_tax) == (D("20625"), D("5740"))
    assert tax.cess == D("1054.6") and tax.total == D("27419.60")
    assert round_rupee(tax.total) == D(27420)
    r = reinvestable(D(1000000), D(1300), D(10), round_rupee(tax.total), RATES.stamp)
    assert (r.reinvestable, r.stamp_duty) == (D(971221), D(49))
    assert D(1300) + D(27420) + D(10) + r.stamp_duty == D(28779)       # "Costs Rs 28,779 (2.9%)"

def test_values_after_ten_years_and_year_ten_tax():
    keep = [LotSale(cost=D(680000), value=D(1000000), long_term=True, grandfather_value=None, rate_key="equity")]
    switch = [LotSale(cost=D(971221), value=D(971221), long_term=True, grandfather_value=None, rate_key="equity")]
    r = compare_at_horizon(keep, switch, D("0.11"), D("0.13"), 120, RATES, RATES)
    assert (round_rupee(r.keep_value), round_rupee(r.switch_value)) == (D(2839421), D(3296875))
    assert (round_rupee(r.keep_tax), round_rupee(r.switch_tax)) == (D(264475), D(286085))
    assert round_rupee(r.difference) == D(435844)
    assert round_rupee(difference_per_year(r.difference, r.keep_after_tax, 10) * 10000) == D(158)   # 1.58%

def test_equal_returns_keep_wins_by_33234():
    r = compare_at_horizon(KEEP, SWITCH, D("0.11"), D("0.11"), 120, RATES, RATES)
    assert round_rupee(r.difference) == D(-33234)

def test_break_even_by_bisection_and_before_tax_contrast():
    f = lambda s: compare_at_horizon(KEEP, SWITCH, D("0.11"), s, 120, RATES, RATES).difference
    assert (break_even(f) * 100).quantize(D("0.0001")) == D("11.1528")
    before_tax = (D(1000000) * D("1.11") ** 10 / D(971221)) ** (D(1) / 10) - 1
    assert (before_tax * 100).quantize(D("0.01")) == D("11.32")       # why taxing both sides at the end matters

def test_grid_centre_and_corners_match_the_mockup():
    g = sensitivity_grid(lambda k, s: compare_at_horizon(KEEP, SWITCH, k, s, 120, RATES, RATES).difference, D("0.11"), D("0.13"))
    assert [[round(c / 100000, 2) for c in row] for row in g] == [
        [1.70, 3.77, 6.03, 8.47, 11.11], [-0.27, 1.81, 4.06, 6.50, 9.14], [-2.41, -0.33, 1.92, 4.36, 7.00],
        [-4.73, -2.65, -0.40, 2.04, 4.68], [-7.24, -5.16, -2.91, -0.47, 2.17]]
    assert round_rupee(g[2][3]) == D(435844)                           # the user's own cell

def test_projection_values_by_year():
    p = projection(lambda y: compare_at_horizon(KEEP, SWITCH, D("0.11"), D("0.13"), 12 * y, RATES, RATES).difference, 10)
    assert [round(v / 100000, 3) for v in p][:3] == [0.27, 0.449, 0.672] and round(p[9] / 100000, 3) == 4.358
    assert len(p) == 10

def test_set_off_rules():
    s = gains_after_set_off([LotSale(D(0), D(-5), False, None, "equity"), LotSale(D(0), D(8), False, None, "equity"),
                             LotSale(D(0), D(-3), True, None, "equity"), LotSale(D(0), D(10), True, None, "equity")])
    assert (s.short_gain, s.long_gain) == (D(3), D(7))                 # ST loss against ST gain; LT loss against LT gain only
    s2 = gains_after_set_off([LotSale(D(0), D(-9), False, None, "equity"), LotSale(D(0), D(4), False, None, "equity"),
                              LotSale(D(0), D(10), True, None, "equity")])
    assert (s2.short_gain, s2.long_gain) == (D(0), D(5))               # ST loss left over goes against LT gain
    s3 = gains_after_set_off([LotSale(D(0), D(-9), True, None, "equity"), LotSale(D(0), D(4), False, None, "equity")])
    assert (s3.short_gain, s3.long_gain) == (D(4), D(0))               # LT loss never against ST gain

def test_exemption_once_per_side_and_never_negative():
    one = tax_on_sale([LotSale(D(0), D(100000), True, None, "equity")], RATES)
    assert one.long_tax == D(0)                                        # gain 1.00 L is inside the 1.25 L exemption
    two = tax_on_sale([LotSale(D(0), D(100000), True, None, "equity"), LotSale(D(0), D(100000), True, None, "equity")], RATES)
    assert two.long_tax == D("9375")                                   # (2.00 L - 1.25 L) x 12.5%, exemption once

def test_slab_fund_has_no_exemption_and_uses_the_slab():
    slab = replace(RATES, slab=D("0.30"))
    t = tax_on_sale([LotSale(D(0), D(200000), False, None, "slab")], slab)
    assert (t.slab_tax, t.long_tax, t.short_tax) == (D(60000), D(0), D(0)) and t.total == D(62400)

def test_surcharge_capped_at_fifteen_percent():
    t = tax_on_sale([LotSale(D(0), D(1125000), True, None, "equity")], replace(RATES, surcharge=D("0.15")))
    assert (t.long_tax, t.surcharge, t.cess) == (D(125000), D(18750), D(5750))   # (11.25 L - 1.25 L) x 12.5% = 1.25 L
    # the caller caps; math trusts TaxRates.surcharge (capping is tested in Task 3)

def test_break_even_raises_when_there_is_none():
    with pytest.raises(NoBreakEven): break_even(lambda s: D(1))

def test_short_term_switch_fund_when_horizon_under_twelve_months():
    r = compare_at_horizon(KEEP, SWITCH, D("0.11"), D("0.13"), 11, RATES, RATES)
    assert r.switch_tax > D(0)                                         # 20% STCG, no exemption relief for a small gain is still taxed above it
```

(`KEEP`, `SWITCH` are the two single-lot lists of `test_values_after_ten_years_and_year_ten_tax`, defined once beside `LOTS`.) In `test_short_term_switch_fund_when_horizon_under_twelve_months` replace the loose assertion with the exact value computed by the implementer's first run and pin it (Claude checks it by hand: gain x 20% x 1.04 with no exemption on the short-term part).

- [ ] **Step 2:** Run `cd backend && python -m pytest tests/services/tax/test_whatif_math.py -q`; expect FAIL: `ModuleNotFoundError: No module named 'app.services.tax.whatif_math'`.
- [ ] **Step 3:** Implement the signatures above. Notes that are not in the signatures: the exemption applies only to the long-term equity gain and is `min(long_gain, exemption)`; slab-key lots never use `stcg`, `ltcg` or `exemption`; `compare_at_horizon` grows each keep lot's `value` by `keep_cagr` for `horizon_months / 12` years and recomputes `cost_for_tax` against the grown value (so lot 1's cost stays 2,60,000 and the keep cost sums to 6,80,000); no STT, exit load or stamp duty is charged at the horizon (spec figures); the keep and switch sides each get the exemption once.
- [ ] **Step 4:** Run the file; expect `13 passed`. Then run `python -m pytest tests/services/tax -q -k whatif_math`.
- [ ] **Step 5: Commit** (Claude): `git add backend/app/services/tax/whatif_math.py backend/tests/services/tax/test_whatif_math.py` then `git commit -m "feat(whatif): pure tax and comparison arithmetic with the spec's known answers"`.

---

## Task 2: Lots, blocked units and exit load (Codex-BE)

**Files:**
- Create: `backend/app/services/tax/whatif_lots.py`, `whatif_exit_load.py`, `whatif_copy.py`
- Test: `backend/tests/services/tax/test_whatif_lots.py`

**Interfaces:**
- Consumes (contracts file): `build_lots(db, *, member_id, scheme_id=None, as_of=None) -> list[TaxLot]` (`TaxLot.folio_id`, `scheme_id`, `purchase_date: date | None`, `units`, `cost`, `term`, `grandfathered_cost`, `source_import_ids`); `tax_class_for(scheme, on) -> TaxClass`; `rule_for(db, tax_class, on) -> TaxRule`; `get_setting(db, key, default, *, on=None)` (P1-0a); `read_facts(db, folio_ids)` (P1-0b, facts `lien`, `redeem_allowed`); `NavHistory` (existing `models/reference.py`).
- Produces:
  - `ExitLoadRule(pct: Decimal, days: int)`; `exit_load_for(db, scheme_id: uuid.UUID, on: date) -> ExitLoadRule | Literal["none"] | None`: reads `app_settings` key `exit_load.<scheme_id>` (JSON `{"pct": "1", "days": 365}` or `{"none": true}`); `None` means unknown (never zero); `lot_exit_load(rule: ExitLoadRule | Literal["none"], purchase_date: date, sale_date: date, sale_value: Decimal) -> Decimal` (the load if `(sale_date - purchase_date).days < rule.days`, else 0); `exit_load_ends_in(rule, purchase_date, sale_date) -> int | None` (days left, `None` when past).
  - `nav_on_or_before(db, scheme_id, on: date) -> Decimal | None`; `value_on_grandfather_date(db, scheme_id, units: Decimal) -> Decimal | None` (units x NAV on or before 31 Jan 2018; the date comes from `rule_for(...).grandfather_date`, never from code).
  - `BlockedReason = Literal["elss_lock_in","unknown_date","pledged","redemption_blocked","nav_2018_missing"]`; `BlockedUnit(scheme_id, folio_id, units, value, reason, until: date | None, fix: str | None)`.
  - `select_lots(db, *, member_id, sell: SellInput, sale_date: date) -> Selection` with `SellInput(scheme_id, folio_id: uuid.UUID | None, by: Literal["amount","units","pct"], value: Decimal)` and `Selection(lots: list[SelectedLot], blocked: list[BlockedUnit], facts: list[str], holding_value: Decimal, usable_value: Decimal, folios: int)`; `SelectedLot(folio_id, purchase_date, units, cost, grandfathered_cost, value, long_term, load, load_ends_in, becomes_long_in)`.
  - `whatif_copy.py`: `DISCLAIMER_LINE_1` = "This is a calculator, not a recommendation. You choose the funds and the returns." ; `DISCLAIMER_BANNER` = DISCLAIMER_LINE_1 + " Nothing here suggests what to buy or sell." ; `STANDARD_LINE` = "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks." ; `BLOCKED_TEXT: dict[BlockedReason, str]` (below); `PLEDGES_NOT_CHECKED` = "Pledges not checked: your statement doesn't show them."; `FACT_OLDEST_LOTS` = "Taken from the oldest lots across {n} folios."; `FACT_SIP` = "An SIP of ₹{amount} runs on the {day}; future instalments are not part of this comparison"; `FACT_SAME_HOUSE` = "A switch inside the same fund house is still a sale for tax."; `FACT_REGULAR_TO_DIRECT` = "Moving from a regular plan to the direct plan of the same fund is still a sale for tax."; `FACT_LOAD_ENDS` = "Lot {n}: exit load ends in {d} days"; `FACT_BECOMES_LONG` = "Lot {n}: becomes long-term in {d} days". Blocked text: `elss_lock_in` "Lock-in till {date}" (fix line "3-year ELSS lock-in, per instalment"), `unknown_date` "Purchase date unknown" (fix "Upload a full-history statement"), `pledged` "Pledged (lien)" (fix "Shown only when MF Central data has it"), `redemption_blocked` "Redemption not allowed", `nav_2018_missing` "31 Jan 2018 NAV missing".

**Rules:** `by="pct"` is a percent of the holding's **usable** value; units are FIFO oldest first per folio (all folios when `folio_id` is `None`, with `FACT_OLDEST_LOTS` when more than one folio supplies lots); a lot whose `purchase_date` is `None` is `unknown_date` (Q17); an equity ELSS lot (the scheme's SEBI category contains "ELSS") with `sale_date < purchase_date + rule.elss_lock_in_years` is `elss_lock_in` (one lot per SIP instalment, so each instalment unlocks on its own date); a folio whose `lien` fact is a known pledge, or whose `redeem_allowed` fact is false, blocks its units (reasons `pledged`, `redemption_blocked`); a CAS-only folio has neither fact, so `facts` gets `PLEDGES_NOT_CHECKED` (the `unknown_reason_for(..., fact="lien")` reason is `not_in_source`); a lot bought before the grandfather date with no NAV on file is `nav_2018_missing`; `long_term` is decided by the lot's term on `sale_date` from `rule_for(db, tax_class_for(scheme, sale_date), sale_date)` (months from the rule, not code); a request larger than `usable_value` raises `WhatIfInputError(code="sale_over_holding", usable_value=...)`.

- [ ] **Step 1: Failing tests** (fixtures: member Rahul, funds Alpha, Beacon, Crest, Echo ELSS; the Beacon lots of the mockup: 12 Jan 2017 / 15 Mar 2023 / 10 Jun 2026):

```python
def test_amount_sale_takes_oldest_lots_first(db, beacon_member):          # Beacon: 3 lots, Rs 14,82,600 in 2 folios
    sel = select_lots(db, member_id=beacon_member.id, sell=SellInput(beacon.id, None, "amount", D(1000000)), sale_date=date(2026, 11, 20))
    assert [l.purchase_date for l in sel.lots] == [date(2017, 1, 12), date(2023, 3, 15), date(2026, 6, 10)]
    assert sum(l.value for l in sel.lots) == D(1000000) and sel.holding_value == D(1482600)
    assert FACT_OLDEST_LOTS.format(n=2) in sel.facts

def test_units_and_pct_modes_agree_with_amount(db, beacon_member):
    by_units = select_lots(..., SellInput(beacon.id, None, "units", UNITS_OF_10L), ...)
    by_pct = select_lots(..., SellInput(beacon.id, None, "pct", D("67.4503")), ...)
    assert by_units.lots == amount_sel.lots and abs(sum(l.value for l in by_pct.lots) - D(1000000)) < D("1")

def test_elss_instalment_lock_in_per_lot(db, echo_member):                 # SIPs 14 Mar 2024, 14 Apr 2024, 14 Mar 2027-eligible
    sel = select_lots(..., SellInput(echo.id, None, "pct", D(100)), sale_date=date(2027, 4, 1))
    assert [b.reason for b in sel.blocked] == ["elss_lock_in"] and sel.blocked[0].until == date(2027, 5, 14)   # only the newest instalment is still locked
    assert all(l.purchase_date <= date(2024, 4, 14) for l in sel.lots)

def test_unknown_date_lot_is_blocked(db, opening_balance_member):
    sel = select_lots(...)
    assert sel.blocked[0].reason == "unknown_date" and BLOCKED_TEXT["unknown_date"] == "Purchase date unknown"
    assert sel.usable_value == sel.holding_value - sel.blocked[0].value

def test_sale_over_usable_units_is_refused(db, beacon_member):
    with pytest.raises(WhatIfInputError) as e: select_lots(..., SellInput(beacon.id, None, "amount", D(99999999)), ...)
    assert e.value.code == "sale_over_holding"

def test_both_ways_in_pledge_handling(db):                                 # CAS-only, MF Central-only, mixed
    assert PLEDGES_NOT_CHECKED in select_lots(db, member_id=cas_only.id, ...).facts
    mfc = select_lots(db, member_id=mfc_only_with_lien.id, ...)            # lien fact {"pledged": true} on the Delta folio
    assert mfc.blocked[0].reason == "pledged" and PLEDGES_NOT_CHECKED not in mfc.facts
    assert select_lots(db, member_id=mixed.id, ...).blocked == []          # lien fact known and false, redeem_allowed true

def test_grandfather_nav_missing_blocks_not_guesses(db):
    assert select_lots(db, member_id=old_lot_no_nav.id, ...).blocked[0].reason == "nav_2018_missing"

def test_load_period_and_facts(db, beacon_member):
    set_setting(db, f"exit_load.{beacon.id}", {"pct": "1", "days": 365})   # writer from P1-0a tests' helper
    lot3 = select_lots(...).lots[2]
    assert lot3.load == D(1300) and lot3.load_ends_in == 202 and lot3.becomes_long_in == 203
    assert lot_exit_load(ExitLoadRule(D("1"), 365), date(2026, 6, 10), date(2027, 6, 11), D(130000)) == D(0)

def test_exit_load_unknown_is_none_never_zero(db):
    assert exit_load_for(db, crest.id, date(2026, 11, 20)) is None
    set_setting(db, f"exit_load.{crest.id}", {"none": True}); assert exit_load_for(db, crest.id, date(2026, 11, 20)) == "none"

def test_sip_running_on_the_sold_fund_gets_a_fact_line(db): assert "An SIP of ₹10,000 runs on the 15th" in sel.facts[0]
```

- [ ] **Step 2:** `cd backend && python -m pytest tests/services/tax/test_whatif_lots.py -q`; expect FAIL: `ModuleNotFoundError: No module named 'app.services.tax.whatif_lots'`.
- [ ] **Step 3:** Implement the signatures and rules above. `exit_load_for` reads the key through `get_setting` with the sale date as `on`.
- [ ] **Step 4:** Run the file; expect all passed (DB fixtures run on SQLite here; the engine tests that use Postgres types are Claude's, reported BLOCKED by the worker).
- [ ] **Step 5: Commit** (Claude): `git add backend/app/services/tax/whatif_lots.py backend/app/services/tax/whatif_exit_load.py backend/app/services/tax/whatif_copy.py backend/tests/services/tax/test_whatif_lots.py` then `git commit -m "feat(whatif): lot selection, blocked units and exit load"`.

---

## Task 3: `run_whatif`, stages and withheld states (Codex-BE)

**Files:**
- Create: `backend/app/services/tax/whatif_schemas.py`, `whatif.py`
- Test: `backend/tests/services/tax/test_whatif.py`

**Interfaces:**
- Consumes: Task 1 and 2 names; contracts `run_whatif(db, request: WhatIfRequest) -> WhatIfResult`; from P2-a (**names to confirm, Conflict 1**): `TaxRule` fields `stcg_rate`, `ltcg_rate`, `ltcg_exemption`, `long_term_months`, `surcharge_cap`, `cess_rate`, `stt_rate`, `stamp_duty_rate`, `grandfather_date`, `elss_lock_in_years`, `slab_based: bool`, plus a rule-table version label `TaxRule.version`; `member_tax_profile(db, member_id) -> MemberTaxProfile | None` with `slab_rate: Decimal | None` and `surcharge_rate: Decimal | None` (income band); `exemption_used_this_year(db, member_id, on: date) -> Decimal` (reads `tax_report` realised long-term equity gains of the financial year).
- Produces (response field names are the contract with the front end; every money value is a string):
  - `WhatIfRequest`: `member_id: uuid.UUID`, `sells: list[SellIn]` (min 1), `buys: list[BuyIn] = []` (`scheme_id`, `pct: Decimal`; 0 or 1 to 3 items, sum exactly 100), `keep_cagr: Decimal | None`, `switch_cagr: Decimal | None`, `horizon_years: int = 10` (1 to 30), `overrides: Overrides = {}` where `Overrides(exit_loads: list[ExitLoadIn] = [], no_exit_load: list[uuid.UUID] = [], exemption_used: Decimal | None = None)`, `sale_date: date | None` (default today IST). The spec's single `exit_load_pct` cannot carry days or several funds (Conflict 4).
  - `WhatIfResult`: `stage: Literal["lots","costs","compare"]`, `lots: list[SellBlock]` (per sell: `scheme_id`, `scheme_name`, `holding_value`, `folios`, `lots`, `facts`), `blocked: list[BlockedOut]`, `needs_input: list[NeedsInput]` (`kind: "exit_load"`, `scheme_id`, `scheme_name`), `withheld: Withheld | None` (`reason: "slab_missing" | "exit_load_unknown"`, `text`), `costs: CostLines | None` (`sale_value`, `exit_load`, `stt`, `long_tax`, `short_tax`, `slab_tax`, `surcharge`, `cess`, `tax_total`, `stamp_duty`, `reinvestable`, `total_costs`, `total_costs_pct`, each with `rule` text), `settings_used: SettingsUsed` (`exemption_used`, `exemption_source: "tax_and_gains" | "edited"`, `income_band_text`, `rates_as_on: date`, `rule_version`), `buy_amounts: list[BuyAmount]` (rounded half-up, last fund takes the remainder so the sum is exact), `result: CompareResult | None` (`rows` Invested today, Yearly return, Value after H, Tax if sold in year H, After-tax value, each `keep`, `switch`, `difference`; `break_even_pct`, `equal_returns_keep_ahead_by`, `difference_per_year_pct`, `grid: list[list[str]]`, `grid_keep_axis`, `grid_switch_axis`, `projection: list[str]`), `facts: list[str]`, `disclaimer: str`, `standard_line: str`.
  - `WhatIfInputError(code, **ctx)`; the route turns it into HTTP 422 with `{code, message}`.
  - `whatif_note_doc(request, result, names) -> dict` (Task 4).

**Staging rule (Conflict 5):** the same call serves all five steps. `stage="lots"` when only sells are present; `"costs"` once the costs are computable (they need no buys: stamp duty is on the whole reinvestable); `"compare"` only when `buys` sum to 100 **and** both `keep_cagr` and `switch_cagr` are present. Otherwise `result` is `None`; an input that is present but invalid is an error, never a partial result.

- [ ] **Step 1: Failing tests** (the PDF example is built from the Task 2 Beacon fixture; `run_whatif` is called with Crest 60 and Delta 40):

```python
def test_pdf_example_end_to_end(db, beacon_fixture):
    r = run_whatif(db, request(sells=[sell(beacon, "amount", "1000000")], buys=[buy(crest, 60), buy(delta, 40)],
                               keep_cagr="0.11", switch_cagr="0.13", horizon_years=10, sale_date=date(2026, 11, 20)))
    c = r.costs
    assert (c.exit_load, c.stt, c.long_tax, c.short_tax, c.cess, c.stamp_duty) == ("1300", "10", "20625", "5740", "1055", "49")
    assert (c.tax_total, c.reinvestable, c.total_costs) == ("27420", "971221", "28779")
    assert [b.amount for b in r.buy_amounts] == ["582733", "388488"]
    rows = {x.label: x for x in r.result.rows}
    assert (rows["Value after 10 years"].keep, rows["Value after 10 years"].switch) == ("2839421", "3296875")
    assert (rows["Tax if sold in year 10"].keep, rows["Tax if sold in year 10"].switch) == ("264475", "286085")
    assert rows["After-tax value"].difference == "435844"
    assert r.result.break_even_pct == "11.15" and r.result.equal_returns_keep_ahead_by == "33234"
    assert r.result.grid[2][3] == "435844" and len(r.result.projection) == 10

def test_stage_lots_then_costs_then_compare(db, beacon_fixture):
    assert run_whatif(db, request(sells=[...])).stage == "costs" and run_whatif(db, request(sells=[...])).result is None
    assert run_whatif(db, request(sells=[...], buys=[buy(crest, 100)])).result is None            # returns missing
def test_result_is_null_until_returns_present(db, beacon_fixture): ...                              # keep_cagr only -> result None; both -> result present
def test_unknown_exit_load_asks_the_user(db, crest_fixture):
    r = run_whatif(db, request(sells=[sell(crest_no_load_row, "amount", "500000")]))
    assert r.needs_input[0].kind == "exit_load" and r.costs is None and r.withheld.reason == "exit_load_unknown"
    r2 = run_whatif(db, request(..., overrides=Overrides(no_exit_load=[crest.id])))
    assert r2.costs.exit_load == "0" and r2.needs_input == []
    r3 = run_whatif(db, request(..., overrides=Overrides(exit_loads=[ExitLoadIn(scheme_id=crest.id, pct="1", days=365)])))
    assert r3.costs.exit_load != "0"
def test_missing_slab_withholds_result(db, debt_fixture):                                          # Delta Short Duration, no profile slab
    r = run_whatif(db, request(sells=[sell(delta_debt, "amount", "200000")]))
    assert r.withheld.reason == "slab_missing" and r.withheld.text == "add your slab" and r.costs.tax_total is None and r.result is None
def test_debt_fund_at_slab(db, debt_fixture_with_slab_30):                                         # no exemption, 30% plus cess
    assert run_whatif(...).costs.slab_tax == "60000" and run_whatif(...).costs.long_tax == "0"
def test_loss_set_off_inside_the_sale(db, loss_fixture): ...                                       # one fund with a loss lot, one with a gain: tax on the net, exact rupees
def test_grandfathering_on_and_off(db, beacon_fixture):                                            # bought 12 Jan 2017 -> cost 2,60,000; bought 2 Feb 2018 -> actual cost
    assert lot1.cost_for_tax == "260000" and post_2018_lot.cost_for_tax == post_2018_lot.cost
def test_exemption_used_is_editable_and_defaults_from_tax_and_gains(db, beacon_fixture):
    assert r.settings_used.exemption_source == "tax_and_gains"
    assert run_whatif(db, request(..., overrides=Overrides(exemption_used="125000"))).costs.long_tax == "36250"   # 2,90,000 x 12.5%
def test_surcharge_is_capped_by_the_rule_table(db, rich_member_fixture):                           # band rate 25% -> 15% applied
    assert r.costs.surcharge == expected_with_15_percent
def test_horizon_bounds_and_no_partial_result(db, beacon_fixture):
    for h in (0, 31): 
        with pytest.raises(WhatIfInputError) as e: run_whatif(db, request(..., horizon_years=h)); assert e.value.code == "horizon_out_of_range"
    # horizon default is 10 when omitted; split not adding to 100 -> code "split_not_100"; 4 buys -> "too_many_buys"; keep_cagr "-0.01" -> allowed; "5" (500%) -> "cagr_out_of_range"
def test_same_house_and_regular_to_direct_facts(db, beacon_fixture): assert FACT_SAME_HOUSE in r.facts
def test_both_ways_in_cas_mfc_and_mixed(db): ...                                                    # same lots and tax for a CAS-only, MF Central-only and mixed member with identical transactions; blocked list differs only by pledges
def test_run_whatif_writes_nothing(db, beacon_fixture):
    before = row_counts(db); run_whatif(db, ...); assert row_counts(db) == before
def test_other_member_data_never_read(db, two_members): assert no lot of member B appears for member A
```

- [ ] **Step 2:** `python -m pytest tests/services/tax/test_whatif.py -q`; expect FAIL: `ModuleNotFoundError: No module named 'app.services.tax.whatif'`.
- [ ] **Step 3:** Implement. Decisions that the signatures do not carry: the tax class comes only from `tax_class_for` (the debt plan's classifier replaces its body later; this plan picks no debt answer); the surcharge rate is `min(profile.surcharge_rate, rule.surcharge_cap)`; exemption default is `max(rule.ltcg_exemption - exemption_used_this_year(...), 0)`; STT is charged only on lots whose class is equity-oriented; the rounded tax (`round_rupee(tax.total)`) feeds `reinvestable` (spec step); display strings are `str(round_rupee(x))`; `break_even_pct` is `str((be*100).quantize(Decimal("0.01")))` and the full 4-decimal value is kept in `break_even_exact`; `equal_returns_keep_ahead_by` is `-difference` at `switch_cagr == keep_cagr` when positive, else `None`; the grid and projection use the same `compare_at_horizon` closure as the result so no figure can disagree; the rule-table version and `rates_as_on` come from `rule_for` on the sale date, and the horizon-end tax uses the same rule (rates "as on" the sale date, stated in `settings_used`).
- [ ] **Step 4:** Run the file; expect all passed (DB tests; Claude runs the Postgres-typed ones).
- [ ] **Step 5: Commit** (Claude): `git add backend/app/services/tax/whatif.py backend/app/services/tax/whatif_schemas.py backend/tests/services/tax/test_whatif.py` then `git commit -m "feat(whatif): run_whatif with staged results and withheld states"`.

---

## Task 4: Routes, fund search, save to Journal (Codex-BE; Claude runs the API tests)

**Files:**
- Create: `backend/app/api/what_if.py`
- Modify: `backend/app/services/tax/whatif.py` (add `whatif_note_doc`)
- Test: `backend/tests/api/test_what_if_routes.py`

**Interfaces:**
- Consumes: `get_data_user`, `get_db`, `require_member` (existing, as in `api/scenarios.py`); P1-c2 notes service (**name to confirm, Conflict 2**): `create_note(db, *, user_id: uuid.UUID, member_id: uuid.UUID, type_key: str, title: str, body_doc: dict, links: Sequence[NoteLinkIn], snapshot: dict | None = None) -> JournalNote` (`.id`) and the note type key `fund_note`.
- Produces:
  - `POST /what-if` body `WhatIfRequest` -> `WhatIfResult` (422 `{code, message}` on `WhatIfInputError`; 404 for a member of another account; 422 `member_required` when `member_id` is missing, because the family scope is refused).
  - `GET /what-if/funds?q=&limit=20` -> `[{scheme_id, name, plan_label}]`: active schemes whose name contains every word of `q` (case-insensitive), **ordered by `name` ascending only**, `plan_label` like "Direct · Growth"; minimum two characters; no score, rank, return or popularity field anywhere.
  - `POST /what-if/save` body `{request: WhatIfRequest, as: "note", my_view: str | None}` -> `{note_id, link}`; `link` is `/portfolio/mutual-funds/journal?note=<id>`. It runs `run_whatif`, refuses unless `stage == "compare"` (422 `nothing_to_save`), builds the note and creates a Fund note linked to the sold fund(s) and the member, with the request and result as the note's snapshot. The note carries `DISCLAIMER_LINE_1` and `STANDARD_LINE` as its last paragraph. Saving a report is P2-b1 (X)'s `POST /what-if/report` (Conflict 10), not here.
  - `whatif_note_doc(request, result, names: Mapping[uuid.UUID, str]) -> dict` (editor JSON of P1-c2): title `What-If: <sold short name> → <bought short names>` (short name = the scheme's `base_name`; for two or three bought funds, the first word of each, joined with " + "; a new rule, flagged for the owner), heading "The comparison", a three-column table (blank, Keep, Switch) with the rows "Invested today", "Return I assumed", "After tax, 10 years" (the horizon is in the label), the line "Break-even for the new funds: **11.15% a year**. Tax and costs today: ₹28,779.", heading "My view" followed by an empty paragraph (or `my_view`), then the disclaimer paragraph.

- [ ] **Step 1: Failing tests** (`client`, `auth_headers`, `import_helpers` fixtures as in the other API tests):

```python
def test_post_what_if_returns_the_spec_figures(client, rahul_with_beacon, auth):
    r = client.post("/what-if", json=pdf_body(rahul_with_beacon), headers=auth)
    assert r.status_code == 200 and r.json()["costs"]["reinvestable"] == "971221" and r.json()["result"]["break_even_pct"] == "11.15"
def test_member_of_another_account_is_404(client, other_users_member, auth): assert client.post("/what-if", json=body(other_users_member), headers=auth).status_code == 404
def test_family_scope_is_refused(client, auth): r = client.post("/what-if", json={**body, "member_id": None}); assert r.status_code == 422 and r.json()["detail"]["code"] == "member_required"
def test_invalid_input_has_a_code_and_no_partial_result(client, ...): assert client.post(..., horizon_years=0).json()["detail"]["code"] == "horizon_out_of_range"
def test_fund_search_is_alphabetical_and_unranked(client, funds_alpha_beacon_crest_delta, auth):
    rows = client.get("/what-if/funds?q=cap", headers=auth).json()
    assert [x["name"] for x in rows] == sorted(x["name"] for x in rows) and set(rows[0]) == {"scheme_id", "name", "plan_label"}
def test_fund_search_needs_two_characters(client, auth): assert client.get("/what-if/funds?q=a", headers=auth).json() == []
def test_save_creates_a_fund_note_with_the_comparison(client, db, ..., auth):
    r = client.post("/what-if/save", json={"request": pdf_body(...), "as": "note"}, headers=auth)
    note = db.get(JournalNote, uuid.UUID(r.json()["note_id"]))
    assert note.title == "What-If: Beacon Large Cap → Crest + Delta" and note.type_key == "fund_note"
    text = flatten_text(note.body_doc)
    assert "Break-even for the new funds: 11.15% a year. Tax and costs today: ₹28,779." in text and "My view" in text
    assert DISCLAIMER_LINE_1 in text and STANDARD_LINE in text
    assert note.snapshot["result"]["costs"]["reinvestable"] == "971221"
def test_save_refuses_before_compare(client, ...): assert client.post("/what-if/save", json={"request": sells_only_body, "as": "note"}, headers=auth).json()["detail"]["code"] == "nothing_to_save"
def test_what_if_post_writes_no_rows(client, db, ...): counts_before == counts_after for transactions, folios, notes
def test_copy_parity(): assert whatif_copy.DISCLAIMER_LINE_1 == load_front_end_copy("whatIfCopy.ts", "DISCLAIMER_LINE_1")   # reads the .ts file text; same for STANDARD_LINE and the blocked texts
def test_no_advice_words_in_any_response_text(client, ...): for word in ("switch now", "recommend", "best", "top pick", "suggest"): assert word not in json_text_without_the_disclaimer
```

(The last test excludes the fixed disclaimer sentence, which itself says "not a recommendation".)

- [ ] **Step 2:** `python -m pytest tests/api/test_what_if_routes.py -q`; expect FAIL: `404 Not Found` on `/what-if` (router not registered) or `ModuleNotFoundError: app.api.what_if`. The worker writes these, tries once, reports BLOCKED if `TestClient` stalls; Claude runs them.
- [ ] **Step 3:** Implement the three routes in `api/what_if.py` (`router = APIRouter(prefix="/what-if", tags=["what-if"])`, `async def` with `asyncio.to_thread` around the sync service, as `api/scenarios.py` does) and `whatif_note_doc`. Claude adds the `include_router` line (Task 5).
- [ ] **Step 4:** Run the file (Claude); expect all passed.
- [ ] **Step 5: Commit** (Claude): `git add backend/app/api/what_if.py backend/app/services/tax/whatif.py backend/tests/api/test_what_if_routes.py` then `git commit -m "feat(whatif): routes, fund search and save to Journal"`.

---

## Task 5: Integration (Claude)

- [ ] **Step 1:** add `from app.api import what_if` and `app.include_router(what_if.router)` in `backend/app/main.py`.
- [ ] **Step 2:** run `python -m pytest tests/services/tax tests/api/test_what_if_routes.py -q`, the old-link check (old routes still answer; this plan adds no migration), then G1 on Tasks 1 to 4 and a Sonnet whole-branch review.

---

## Task 6: Front-end foundation and red tests (Codex-RT)

**Files:** all `features/mutual-funds/whatif/*` non-component files and `fixtures/whatIfFixtures.ts` from the File Structure table; tests `whatIfLogic.test.ts`, `whatIfCopy.test.ts`, `whatIfApi.test.ts`, `SellStep.test.tsx`, `BlockedUnits.test.tsx`, `ReplaceStep.test.tsx`, `CostsStep.test.tsx`, `AssumptionsStep.test.tsx`, `CompareStep.test.tsx`, `PickMember.test.tsx`, `WhatIfPage.test.tsx`.

**Interfaces:**
- Consumes: Task 3's response (as `whatIfTypes.ts`, a field-for-field mirror); `useScope()`; `apiClient` helpers as `features/mutual-funds/api.ts` does; `lib/decimal` helpers (existing).
- Produces: `WhatIfStep = "sell" | "replace" | "costs" | "assumptions" | "compare"`; `stepState(step, current): "done" | "on" | "todo"`; `canAdvance(step, draft, response): boolean` (sell needs a fund and a valid amount; replace needs 1 to 3 funds and `splitTotal == 100` as reported by the server's `buy_amounts` check, not by client addition; costs needs `needs_input == []`; assumptions needs both returns typed; **nothing is prefilled except the horizon "10"**); `validateReturn(text): "ok" | "not_a_number" | "out_of_range"` (string tests only, no `parseFloat`); `heatAlpha(lakh: string): number` = `min(0.63, 0.08 + 0.06875 x |v|)` from the mockup (+1.70 gives 0.196875; +3.77 gives 0.339188; -0.27 gives 0.0985625; +11.11 gives 0.63), and `heatSign(lakh): "pos" | "neg"`; `barHeightPx(value: string, max: string): number` = `value / max x 80` (4.358 gives 80); `lakhLabel(rupees: string, decimals: 1 | 2, signed: boolean): string` (display only, string-based half-up); `useWhatIf()`; API functions `runWhatIf(body, signal)`, `searchFunds(q, signal)`, `saveWhatIfNote(body)`, the report button imports P2-b1's `createWhatIfReport(request, title)` from `lib/reports` (`POST /what-if/report`, Conflict 10).

**The copy file (`whatIfCopy.ts`), every string verbatim from the mockup states (state numbers in brackets):**
- Page [1]: title "What-If"; subtitle "The tax and costs of a switch, worked out before you make it."; steps "Sell", "Replace", "Costs", "Assumptions", "Compare"; `DISCLAIMER_BANNER` "This is a calculator, not a recommendation. You choose the funds and the returns. Nothing here suggests what to buy or sell." (shown on steps 1 and 4; also on every step per the spec's compliance line, in the same banner); `STANDARD_LINE` as above; member line "Tax is worked out per person (PAN), so What-If runs for one member at a time."; "Data as on" strip (existing component).
- Sell [1]: "Fund to sell"; "Beacon Large Cap Fund" (data); hint "{Member} holds ₹{value} in {n} folios"; "Sell by"; segments "Amount ₹", "Units", "% of holding"; "Amount"; hint "{pct}% of this holding · ₹{rest} stays invested"; link "Sell from another fund too"; card heading "Lots that would be sold (oldest first)"; sub "Sale date {date} · NAV {date}"; columns "Lot", "Bought", "Cost for tax", "Value now", "Term", "Gain"; chips "Long · grandfathered", "Long", "Short"; sub "{date} value (paid ₹{paid})" written "31 Jan 2018 value (paid ₹1,95,000)"; "−₹1,300 exit load (1%)"; fact chips "Lot 3: exit load ends in 202 days", "Lot 3: becomes long-term in 203 days"; "Facts only. No advice on timing."; button "Next: choose replacement".
- Units we can't use [5]: heading "Units that can't be used in this comparison"; "They stay in \"Keep\" and are left out of the sale. Nothing is guessed."; columns "Fund · lot", "Value", "Why"; rows "Echo ELSS Tax Saver · 3 SIP lots" with "Lock-in till 14 Mar 2027" / "3-year ELSS lock-in, per instalment"; "Beacon Large Cap · opening balance" with "Purchase date unknown" / "Upload a full-history statement"; "Delta Short Duration · 1 folio" with "Pledged (lien)" / "Shown only when MF Central data has it".
- Replace [2]: "Where ₹{reinvestable} would go"; "Worked out on the Costs step"; placeholder "Search any fund by name"; columns "Fund you chose", "Split", "Amount"; "Direct · Growth"; "Total"; side card "How the fund search works"; "Funds are listed A–Z by name. We don't rank, score, sort by return or suggest anything, and there is no \"switch now\" button. You pick the funds."; banner "A switch inside the same fund house is still a sale for tax."; buttons "Back", "Next: costs".
- Costs [3]: "From ₹{sale} sold to what you can reinvest"; rows "Sale value" / "3 lots, FIFO"; "Exit load" / "Lot 3: 1% × ₹1,30,000"; "STT" / "0.001% on an equity fund sale"; "Long-term gain tax" / "(₹2,90,000 − ₹1,25,000 exempt) × 12.5%"; "Short-term gain tax" / "₹28,700 × 20%"; "Cess" / "4% of ₹26,365"; "Stamp duty on the new purchase" / "0.005%"; "Reinvestable" / "Costs ₹28,779 (2.9%)"; side card "Tax settings used"; "LTCG exemption already used this year" with "from Tax & gains · edit"; "Income band (for surcharge)" with "Up to ₹50 lakh: no surcharge" and "from Profile › Tax"; "Rates as on 20 Nov 2026 from the CA-approved rule table. Debt and specified funds would use your slab rate."; buttons "Back", "Next: assumptions". (The rule text of each line is server data in `costs.*.rule`.)
- Exit load unknown [4]: "Costs of selling"; banner "We don't have Beacon Large Cap's exit load. Check the fund's factsheet and enter it, or confirm there is none." (bold first sentence); "Exit load", placeholder "e.g. 1", suffix "%", error hint "Required to continue"; "If sold within" "365 days"; switch "This fund has no exit load"; rows "STT (0.001% on sale)", "Stamp duty (0.005% on the new purchase)"; "Next: assumptions" disabled.
- Assumptions [6]: "Your assumptions"; "Yearly return if you keep Beacon Large Cap"; placeholder "Type a %"; suffix "% a year"; hint "Your own estimate. Past returns are not a guide."; "Yearly return for the new fund (Crest Flexi Cap)"; "Compare over" "10 years"; buttons "Back", "Compare" (disabled until both returns are valid).
- Compare [7]: "Keep vs switch over 10 years"; "Your assumptions"; columns "Keep", "Switch", "Difference"; rows "Invested today", "Yearly return (you entered)", "Value after 10 years", "Tax if sold in year 10", "After-tax value"; break-even line "Switching comes out ahead only if the new funds return more than **11.15% a year**. At equal returns, keeping ends **₹33,234** higher, because its tax is paid later."; buttons "Save to Journal", "Change assumptions", "PDF"; grid title "After-tax difference (₹ lakh)" with "rows: keep return · columns: switch return"; legend "Outlined: your case. Green: switch ends higher. Orange: keep ends higher."; chart title "Difference if sold in each year (₹ lakh)".
- Saved [8]: the Journal tab with the note open; the only P3 text is the navigation target (`/portfolio/mutual-funds/journal?note=<id>`); everything else is P1-c2's.
- **New strings (not in any mockup; flag for the owner):** the pick-a-member step (no mockup exists; Conflict 13); "add your slab" and its sentence; validation messages for `sale_over_holding`, `horizon_out_of_range`, `split_not_100`, `too_many_buys`, `cagr_out_of_range`, `member_required`; `PLEDGES_NOT_CHECKED`; `FACT_OLDEST_LOTS`; `FACT_SIP`; `FACT_REGULAR_TO_DIRECT`; "nav_2018_missing" and "Redemption not allowed"; the loading and error lines; the disabled "PDF" title until P2-b1 (X).

- [ ] **Step 1: Failing tests** (exact assertions; fixtures `whatIfFixtures.ts`: `sellStepBeacon`, `blockedUnits`, `replacementCrestDelta`, `costsPdf`, `exitLoadUnknown`, `assumptionsEmpty`, `comparePdf`, `slabMissing`, `familyScope`):

```ts
it("heatAlpha and barHeightPx reproduce the mockup", () => {
  expect(heatAlpha("1.70")).toBeCloseTo(0.196875, 6); expect(heatAlpha("-0.27")).toBeCloseTo(0.0985625, 6);
  expect(heatAlpha("11.11")).toBe(0.63); expect(barHeightPx("4.358", "4.358")).toBe(80);
});
it("lakhLabel signs and rounds half-up", () => { expect(lakhLabel("435844", 2, true)).toBe("+4.36"); expect(lakhLabel("-27000", 2, true)).toBe("-0.27"); expect(lakhLabel("44864", 1, false)).toBe("0.4"); });
it("canAdvance never prefills returns", () => { expect(draftDefaults().keepCagr).toBe(""); expect(draftDefaults().horizonYears).toBe("10"); expect(canAdvance("assumptions", draftDefaults(), costsPdf)).toBe(false); });
it("amounts come from the response", () => { render(<ReplaceStep {...replacementCrestDelta} />); expect(screen.getByTestId("mf-wi-buy-amount-0")).toHaveTextContent("₹5,82,733"); expect(screen.getByTestId("mf-wi-buy-total")).toHaveTextContent("₹9,71,221"); });
it("sell step shows the lots table and the fact chips", () => { /* every string of the Sell block; mf-wi-lot-row x3; the grandfathered chip text "Long · grandfathered" */ });
it("units we can't use lists all three reasons with the fix text", () => { /* three mf-wi-blocked-row; "Upload a full-history statement" is a link; "Pledged (lien)" */ });
it("costs step prints every cost line with its rule and the total", () => { /* eight rows; mf-wi-cost-total "₹9,71,221"; "Costs ₹28,779 (2.9%)" */ });
it("exit load unknown blocks Next until a value or the switch", () => { /* Next disabled; type "1" enables; toggle "This fund has no exit load" enables; mf-wi-exit-load-error "Required to continue" */ });
it("compare disabled until both returns valid", () => { /* Compare has aria-disabled="true"; typing "11" and "13" enables */ });
it("compare outlines the user's cell and colours by sign", () => { /* mf-wi-grid-cell-2-3 has outline style; cells with "+" are mf-wi-grid-pos, with "-" mf-wi-grid-neg */ });
it("slab missing withholds the result", () => { render(<CostsStep {...slabMissing} />); expect(screen.getByText("add your slab")).toBeInTheDocument(); expect(screen.queryByTestId("mf-wi-cost-total")).toBeNull(); });
it("family scope shows pick a member first", () => { render(<WhatIfPage {...familyScope} />); expect(screen.getByTestId("mf-wi-pick-member")).toBeInTheDocument(); expect(screen.queryByTestId("mf-wi-step-sell-body")).toBeNull(); });
it("no advice words anywhere on the page", () => { for (const w of ["switch now", "recommend", "best fund", "top pick"]) expect(document.body.textContent?.toLowerCase().includes(w)).toBe(false); });
it("save to Journal calls the API and navigates", () => { fireEvent.click(screen.getByTestId("mf-wi-save-journal")); expect(saveWhatIfNote).toHaveBeenCalledOnce(); expect(navigate).toHaveBeenCalledWith("/portfolio/mutual-funds/journal?note=n1"); });
it("copy equals the server copy", () => { expect(DISCLAIMER_LINE_1).toBe("This is a calculator, not a recommendation. You choose the funds and the returns."); });
```

- [ ] **Step 2:** `wsl.exe -d Ubuntu -- bash "/mnt/d/Unifolio code/Docs/orchestration/wave-fe-check.sh" p3 test features/mutual-funds/whatif`; expect FAIL: `Failed to resolve import "./whatIfLogic"`.
- [ ] **Step 3:** Implement the foundation files (types, copy, API, logic, hook, fixtures). Components are not built here (Antigravity); the component tests stay red.
- [ ] **Step 4:** Run the logic, copy and API tests: expect passed; component tests: expect FAIL (`Failed to resolve import "./SellStep"`), the intended red state.
- [ ] **Step 5: Commit** (Claude): `git add frontend/src/features/mutual-funds/whatif frontend/src/features/mutual-funds/fixtures/whatIfFixtures.ts` then `git commit -m "feat(whatif): front-end foundation and red tests"`.

---

## Antigravity task cards (Tasks 7 to 9)

Common to all three. **Reference:** set `03` in `Docs/orchestration/mf-mockups/03/` (`<NN>-<slug>.html`, `.dark.html`, `.png`, `.dark.png`, `.tree.json`); route `/portfolio/mutual-funds/what-if`. **Folder:** `C:\Users\Dell\ag-p3`; **branch** `ag/whatif` cut from `batch/p3` after Task 6. The mockup wins over this card; if it and an owner decision disagree, stop and report. **Forbidden:** `backend/**`, every file not listed, every red test, `frame/MutualFundsFrame.tsx`, `types.ts`, shell files, other features. **Commands:** only `wave-fe-check.sh ag-whatif test|types|lint|build <paths under src/>`. Buttons carry `data-clickable` and a `data-effect`; no `parseFloat`, `toFixed`, `Intl.`, `console.`, `any`; no client arithmetic on money. Colours via tokens (`--ui-*`, `--pos*`, `--neg*`, `--warn*`; map in `token-map.md`); heat colours `rgba(34,197,94,a)` and `rgba(217,119,6,a)` come from the `--pos` and `--warn` tokens with the alpha from `heatAlpha`. Page frame (all steps), read from every state: `.ph` header `h1` "What-If" and `.sub`; the `.tabs` strip (Claude's frame); `.ds` Data as on strip (existing component); step-bar card `cd` `padding:14px 20px; margin-bottom:16px` holding `.f` with `gap:10px` of `.step` (`.on` or `.dn`, with `<i>` number or a check icon) and `.stepline`; banner `ban b-i` `margin-bottom:16px`; member line `.f sm` `margin-bottom:14px; gap:8px` with `chip k-i` plus `.mu` text; footer row `.f` `justify-content:flex-end; margin-top:16px` with `btn o` (Back) and `btn` (Next; `btn off` when disabled); standard line `.disc` at the foot.

### Task 7: Screen A, member pick, sell, lots, units we can't use (Antigravity; states 1 and 5)

- **Reference:** `01-1-what-to-sell`, `05-1b-units-we-can-t-use`. **Tree:** `WhatIfPage` > `StepBar`, `MemberChip` | `PickMember`, `SellStep` > (`FundPicker`, `SellBy` segmented control, `AmountField`, `AddSellRow` link), `LotsTable` (> fact chips), `BlockedUnits`.
- **Files allowed (create):** `StepBar.tsx`, `MemberChip.tsx`, `PickMember.tsx`, `SellStep.tsx`, `LotsTable.tsx`, `BlockedUnits.tsx`, `WhatIfPage.tsx`, `whatif.css`.
- **Test ids:** `mf-wi-page`, `mf-wi-stepbar`, `mf-wi-step-{sell|replace|costs|assumptions|compare}`, `mf-wi-banner`, `mf-wi-member-chip`, `mf-wi-pick-member`, `mf-wi-step-sell-body`, `mf-wi-sell-fund`, `mf-wi-sell-by-{amount|units|pct}`, `mf-wi-sell-amount`, `mf-wi-sell-hint`, `mf-wi-add-sell`, `mf-wi-lots-table`, `mf-wi-lot-row`, `mf-wi-term-chip`, `mf-wi-fact-chip`, `mf-wi-blocked`, `mf-wi-blocked-row`, `mf-wi-next`, `mf-wi-standard-line`.
- **Regions, state 1 (top to bottom):** step bar (step 1 `.on`); banner; member chip; two-column grid `grid-template-columns:1fr 1.5fr; align-items:start` at 1440: left `cd g` `gap:14px` with the label/input stack (`.lbl`, `.inp`, `.hint`, `.seg` with `.on`), the amount input `.inp fo`; right `cd` `padding:8px 20px` with a `.fb` header row (`h3` "Lots that would be sold (oldest first)" and `xs mu` sale date), the six-column table (cost and value columns `r num`, gain `r num pos b6`, exit load line `xs wrn`, sub-line `xs mu`), a chip row `.f` `gap:8px; padding:10px 0; flex-wrap:wrap` of `chip k-m` fact chips with a clock icon, then `xs mu` "Facts only. No advice on timing."; footer "Next: choose replacement".
- **Regions, state 5:** the same header, then one `cd` `padding:8px 20px` with `h3` `padding:12px 0 4px`, a `sm bd` line, the four-column table with chips `k-n` (lock icon) and `k-w`; the fix cell is `xs lnk` for the upload link and `xs mu` otherwise. **States table:** state 1 = fixture `sellStepBeacon`; state 5 = fixture `blockedUnits` (blocked card shown above Next; it also shows under state 1 whenever `blocked` is non-empty); family scope = fixture `familyScope` shows `PickMember` (**no mockup: Antigravity builds the plainest member list with the existing member chip style and stops for the owner's review**).
- **Layout:** left column about 38% and right about 62% at 1440; at 1280 and 1536 the same fractions; the lots table scrolls inside its card, the page does not scroll sideways. **Accessibility:** the segmented control is a radio group; the fund picker is a combobox; Enter in the amount field validates; focus ring from the existing token.
- **Red tests:** `SellStep.test.tsx`, `BlockedUnits.test.tsx`, `PickMember.test.tsx`, `WhatIfPage.test.tsx` (the sell and pick parts). Report block `ANTIGRAVITY REPORT: P3-T7`.

### Task 8: Screen B, replacement, costs, exit load unknown (Antigravity; states 2, 3, 4)

- **Reference:** `02-2-replacement`, `03-3-costs-and-tax`, `04-3b-exit-load-unknown`. **Tree:** `ReplaceStep` > `FundSearchBox`, `BuyTable`, `SearchNote`; `CostsStep` > `CostTable`, `TaxSettings`; `ExitLoadPrompt`.
- **Files allowed (create):** `ReplaceStep.tsx`, `FundSearchBox.tsx`, `CostsStep.tsx`, `ExitLoadPrompt.tsx`, and edits to `whatif.css`.
- **Test ids:** `mf-wi-buy-search`, `mf-wi-buy-result`, `mf-wi-buy-row`, `mf-wi-buy-split-{i}`, `mf-wi-buy-amount-{i}`, `mf-wi-buy-remove-{i}`, `mf-wi-buy-total`, `mf-wi-search-note`, `mf-wi-cost-row`, `mf-wi-cost-total`, `mf-wi-exemption-used`, `mf-wi-income-band`, `mf-wi-rates-as-on`, `mf-wi-exit-load-banner`, `mf-wi-exit-load-input`, `mf-wi-exit-load-days`, `mf-wi-exit-load-error`, `mf-wi-exit-load-none`, `mf-wi-stt-row`, `mf-wi-stamp-row`, `mf-wi-withheld`.
- **Regions, state 2:** grid `1.4fr 1fr; align-items:start`: left `cd` with `.fb` header (`h3` "Where ₹9,71,221 would go", `xs mu`), a search input `.inp` height 38px with a search icon, the three-row table (split cell is an `.inp` width 76px height 32px; amount `r num`; trash icon; total row `b6`); right `cd g` `gap:10px` with `h3`, `sm bd` text, and a `ban b-i`. **State 3:** grid `1.25fr 1fr`: left `cd` `padding:8px 20px` with `h3` `padding:12px 0 6px` and the eight-row table (rule text `xs mu`, amounts `r num`, loss lines with U+2212 minus, final row `b6` with value `font-size:16px`); right `cd g` `gap:12px` with the two settings fields (the exemption input is editable: `₹0` plus `xs mu` "from Tax & gains · edit") and the `xs mu` note. **State 4:** a single `cd g` `gap:14px; max-width:760px` with `h3`, a `ban b-w` (warn icon, bold first sentence), a two-column grid `1fr 1fr; gap:12px` (`.inp err` with `%` suffix and `hint e`; the days input), a switch `.sw off`, two `rw sm` rows; footer "Next: assumptions" as `btn off`. **States table:** 2 = `replacementCrestDelta`; 3 = `costsPdf`; 4 = `exitLoadUnknown`; withheld = `slabMissing` (the cost table shows the line "add your slab" in place of the tax lines; no total row; **new string, flagged**).
- **Layout/accessibility:** the search results list is a listbox A to Z, Arrow keys and Enter select, Esc closes; the split inputs announce the running total from the server's `buy_amounts`. **Red tests:** `ReplaceStep.test.tsx`, `CostsStep.test.tsx`. Report block `ANTIGRAVITY REPORT: P3-T8`.

### Task 9: Screen C, assumptions, compare, save (Antigravity; states 6, 7, 8)

- **Reference:** `06-4-assumptions`, `07-5-compare`, `08-saved-to-journal` (the Journal screen is P1-c2's; here only the save action and the navigation). **Tree:** `AssumptionsStep`; `CompareStep` > `ResultTable`, `BreakEvenLine`, `ActionRow`, `SensitivityGrid`, `YearBars`.
- **Files allowed (create):** `AssumptionsStep.tsx`, `CompareStep.tsx`, `ResultTable.tsx`, `SensitivityGrid.tsx`, `YearBars.tsx`, and edits to `whatif.css`.
- **Test ids:** `mf-wi-keep-cagr`, `mf-wi-switch-cagr`, `mf-wi-horizon`, `mf-wi-compare-btn`, `mf-wi-result-table`, `mf-wi-result-row`, `mf-wi-after-tax-row`, `mf-wi-break-even`, `mf-wi-save-journal`, `mf-wi-change-assumptions`, `mf-wi-save-pdf`, `mf-wi-grid`, `mf-wi-grid-cell-{r}-{c}`, `mf-wi-grid-pos`, `mf-wi-grid-neg`, `mf-wi-grid-legend`, `mf-wi-year-bars`, `mf-wi-year-bar-{n}`, `mf-wi-saved-toast`.
- **Regions, state 6:** banner, then `cd g` `gap:14px; max-width:760px` with `h3` "Your assumptions", a two-column grid `1fr 1fr; gap:12px` of two `.inp` fields with placeholder `mu` "Type a %" and suffix "% a year" (first has `fo` and the hint), then the horizon field with a chevron; footer "Back", "Compare" as `btn off`. **State 7:** grid `1.2fr 1fr; align-items:start`: left `cd` `padding:8px 20px` with `.fb` header, a four-column table (the last body row has `background:var(--posbg)` via the token, label `b6`, difference `b6`), a `ban b-i` `margin:12px 0` break-even line with two bold figures, and an `.f` row of `btn o s` (bookmark icon) "Save to Journal", `btn q s` "Change assumptions", `btn q s` (download icon) "PDF"; right a `g` `gap:16px` stack of two `cd` `padding:16px 20px` cards: the heat table `font-size:12.5px` (header cells centred; row labels `b6`; cells `class="h"` with the background from `heatAlpha`; the user's cell `outline:2px solid var(--tx); outline-offset:-2px`), the legend `xs mu` `margin-top:6px`; then the bar chart: `display:flex; align-items:flex-end; gap:8px; height:110px`, each column a flex column with the value `xs num`, an `<i>` bar `width:100%; background:var(--c1); border-radius:4px 4px 0 0` of height `barHeightPx`, and the year `xs mu`. **State 8:** clicking "Save to Journal" calls `saveWhatIfNote` and navigates to the returned link; no screen of its own here.
- **States table:** 6 = `assumptionsEmpty` (Compare disabled); 7 = `comparePdf`; the PDF button is `aria-disabled` with a title until the page passes `onSaveReport` (P2-b1 (X)). **Layout:** the heat table does not wrap; the bars share the card width equally; the horizon dropdown lists 1 to 30 years, 10 preselected. **Red tests:** `AssumptionsStep.test.tsx`, `CompareStep.test.tsx`. Report block `ANTIGRAVITY REPORT: P3-T9`.

---

## Task 10: Tab, route, entry points, guards and the fidelity gate (Claude)

- [ ] **Step 1:** add tab id `what-if` after `tax-and-gains` (order: the contracts file list) to `MfTabId` and `TAB_DEFS` (title "What-If", subtitle "The tax and costs of a switch, worked out before you make it."), `paths.mutualFunds.whatIf(opts?: { sell?: string })`, and `portfolio-mutual-funds-what-if.route.tsx` (`scope: "family-or-member"`, page loads `features/mutual-funds/whatif/WhatIfPage`). Tab dot "New" as drawn in the mockup tabs.
- [ ] **Step 2:** entry points (Q35): the fund page ellipsis (`FundPageFrame.tsx`) and the Overview holdings row get a link "What if I sell some?" to `paths.mutualFunds.whatIf({ sell: schemeId })`; `useWhatIf` preselects the fund from `?sell=`. Links only, so no feature imports another.
- [ ] **Step 3:** bump `guards.test.ts` for the new files; run the affected front-end sets, `npx tsc -b`, `npx oxlint`, `npm run build`.
- [ ] **Step 4:** fidelity gate (master M3): render states 1 to 7 at 1440x810, 1280x600, 1536x730, light and dark, with the fixtures; compare against the `.tree.json`; send the exact difference list back until empty.
- [ ] **Step 5: Owner gate (Q61):** give the owner the disclaimer wording (`DISCLAIMER_BANNER`, `STANDARD_LINE`, the blocked texts and fact lines) in one list; the release does not go out until the owner accepts it. A change to the wording is made in `whatif_copy.py` and `whatIfCopy.ts` together (the parity test fails otherwise).
- [ ] **Step 6: Commit:** explicit paths only, per file listed above.

---

## QA rows (for the one QA round)

1. As Rahul (CAS-only), open What-If from the tab, from a fund page ("What if I sell some?") and from a holdings row: the fund is preselected from the last two. In the family view the page asks for a member first.
2. Sell Rs 10,00,000 of Beacon Large Cap: three lots oldest first, lot 1 "Long · grandfathered" with cost Rs 2,60,000, lot 3 "Short" with "-Rs 1,300 exit load (1%)". Switch to Units and to % of holding: the same lots.
3. A member with an ELSS instalment inside three years, an opening-balance lot and (MF Central-only member) a pledged folio: each appears under "Units that can't be used" with its reason; a CAS-only member sees "Pledges not checked: your statement doesn't show them".
4. Replace with Crest 60% and Delta 40%: amounts Rs 5,82,733 and Rs 3,88,488, total Rs 9,71,221; the search is A to Z and shows no ranking.
5. Costs step shows the eight lines of the spec table, tax Rs 27,420, reinvestable Rs 9,71,221; change "exemption already used" and the tax changes.
6. A fund with no exit-load row: the step asks for it; Next stays off until a number or "This fund has no exit load".
7. A debt fund with no slab in Profile > Tax: "add your slab", no result. Add the slab: the result appears.
8. Assumptions open blank (horizon 10 only); Compare stays off until both returns are typed; 11% and 13% give +Rs 4,35,844, break-even 11.15%, keeping ahead by Rs 33,234 at equal returns, the outlined cell +4.36, ten bars.
9. Save to Journal: a Fund note opens with the table, the break-even line, an empty "My view" and the disclaimer; it carries no recommendation wording. The PDF button works only after P2-b1 (X).
10. Both themes; the owner has accepted the disclaimer wording.

## Conflicts to resolve with the owner

1. **P2-a's plan is not written yet.** This plan assumes `TaxRule` fields (`stcg_rate`, `ltcg_rate`, `ltcg_exemption`, `long_term_months`, `surcharge_cap`, `cess_rate`, `stt_rate`, `stamp_duty_rate`, `grandfather_date`, `elss_lock_in_years`, `slab_based`, `version`), `member_tax_profile(db, member_id)` with `slab_rate` and `surcharge_rate`, and `exemption_used_this_year(db, member_id, on)`. The contracts file names only `rule_for`, `build_lots`, `tax_report`. Confirm or rename before Task 3. The 31 Jan 2018 value is read from `nav_history` here, so P2-a's "small backfill" must at least cover held schemes.
2. **P1-c2's notes service is not written.** `create_note(...)`, the type key `fund_note` and the editor JSON shape in Task 4 are guesses; the contracts file lists no notes contract. Confirm before Task 4.
3. **Where the exit-load list lives.** The spec says "kept in the Admin panel" (Q16, module 8) but no table appears in the migration ledger (P1-ad-2 lists none). This plan reads `app_settings` keys `exit_load.<scheme_id>` (no migration; written through the Admin settings writer) and supports one slab (percent and days) per fund. Owner: accept, or add an `exit_loads` table to P1-ad-2 (also whether stepped schedules such as 1% under 30 days and 0.5% under 90 are needed).
4. **Request shape.** The spec's `overrides.exit_load_pct` cannot carry the days or more than one fund; this plan uses `overrides.exit_loads[]`, `overrides.no_exit_load[]` and `overrides.exemption_used`.
5. **One endpoint, five steps.** The spec says "no partial results" for invalid input; the screens need the lots on step 1 and the costs on step 3 before returns exist. This plan returns a `stage` (`lots`, `costs`, `compare`) and a null `result` until buys and both returns are present; invalid input is always an error.
6. **Mockup chart year 2.** The bar label for year 2 reads 0.5, but the spec's own arithmetic gives Rs 44,864 (0.449 lakh, shown "0.4"); every other year agrees. Fixtures use the computed values; the mockup label is the mockup's error. Year 1 (exactly 12 months) is treated as long-term, which is what the mockup's 0.3 requires.
7. **Exit load and the taxable gain.** The spec's example taxes lot 3 on 28,700 (value minus cost) and does not reduce the gain by the Rs 1,300 load, although the load "reduces the sale value". The known answer forces this; the CA should confirm it when signing the case suite.
8. **Tab id.** The contracts file lists `other-analytics`; the live `MfTabId` is `analytics`. Claude resolves it in the tab-bar task; this plan only adds `what-if`.
9. **State 8 and the note title.** The mockup's list shows the note dated 20 Nov 2026 while the open note shows 02 Jul 2026, and its title shortens "Crest Flexi Cap Fund" and "Delta Large & Mid Cap Fund" to "Crest + Delta". This plan derives the title by a new rule (base name for the sold fund, first word for two or three bought funds); the owner may prefer full names.
10. **The PDF button.** "Save as report" is P2-b1 (X)'s. This plan produces the button; it calls P2-b1's `createWhatIfReport` (`POST /what-if/report`); P2-b1 (which absorbed P2-b1 (X) on 1 Dec) merges before P3, so the button works at P3 merge.
11. **The fixed disclaimer (Q61).** The owner must accept the wording before release (an owner gate in Task 10). The mockup banner adds "Nothing here suggests what to buy or sell." to the spec's text; both are used.
12. **Debt.** Tax class comes only from `tax_class_for` behind its seam; no debt answer is chosen here. The debt plan's classifier, when merged, changes which funds take the slab path without changing this plan.
13. **No mockup for "pick a member".** The family view must ask for a member first (spec) but set `03` has no state for it. The owner supplies a drawing or accepts the plainest list; the strings are new.
14. **The lien fact's value shape** (`{"pledged": bool}`) is assumed from P1-0b's fact name `lien`; confirm against P1-0b's normaliser.

## Self-review

- Spec coverage: scope, sell modes, FIFO, grandfathering, set-off, tax with exemption, slab, surcharge cap and cess, STT and stamp duty, reinvestable, growth, year-H tax, break-even, grid, projection, all nine edge cases (ELSS, unknown date, lien, no exit load, same house, running SIP, debt at slab, validation, merged funds handled by P2-a), data inputs, routes, entry points (Q35), compliance and both ways in each map to a task. The figure table is pinned in Task 1 and again end to end in Task 3, and the grid and projection values were checked by hand against the mockup (centre +4.36, corners +1.70, +11.11, -7.24, +2.17).
- Types: every function used is defined in a task here or in the contracts file; consumed P2-a, P1-c2 and P1-0b names are listed as assumptions in Conflicts 1, 2 and 14.
- Both ways in: Task 2 and Task 3 have the CAS-only, MF Central-only and mixed tests. Every screen has a Codex-RT part (Task 6, all screens, one copy file and one fixture file) and an Antigravity card (Tasks 7 to 9).
- New cross-plan names introduced: `POST /what-if/report` (P2-b1 (X) produces), `GET /what-if/funds`, `paths.mutualFunds.whatIf`, `app_settings` key pattern `exit_load.<scheme_id>`.
