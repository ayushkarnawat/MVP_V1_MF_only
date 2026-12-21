# Handoff: gre-h-g6a (H-G6a: redemption, sale, exchange, pledge, past)
**Status:** OPEN (started early, 10 Dec night; H-G4 is merged). **Plan:** backend plan, "Task H-G6a: Depth part 1" (four service files and eight tests are listed there); rules `2026-12-10-gre-common-rules.md` (including "Fewer blocked reports"); spec 12.B.5, 12.B.6, 4.4 (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-m1`, branch `batch/gre-h-g6a` (cut from `batch/gre`). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, and the merged code you must reuse, not copy: `services/gold/{fine_grams,valuation,cost_basis,sgb_schedule}.py` (H-G4, H-G3: `GoldHolding`, `fine_grams.of`, `valuation.value`, `cost_basis.purchase_flow`), `services/assets/{cash_flows,lots,liabilities,valuations,owners}.py` (H-F3b: `FlowIn`, `add_flow`, `lots.Lot`, `lots.fifo_consume`, `liabilities`, `valuations.append`), `services/metals/provider.py` (`RateQuote`), models `Asset` (`status` is `active` or `past`), `GoldDetail` (`sgb_series_id`, `pledged`), `AssetLiability` (kind `gold_loan` is allowed), `MetalRateAnchor` (`kind='sgb_final_redemption'` or `'sgb_premature_redemption'`, `sgb_series_id`, `price_per_g_999`), `SgbSeries`. Cash-flow kinds are exactly the eight in `FlowKind` (`redemption`, `sale`, `exchange_out`, `exchange_in` among them); `source` may be `rbi_notice`.
## Task queue
**Services only.** The plan lists no API route for this task (spec 8 lists `POST /gold/holdings/{id}/exchange`: do not add it; Claude wires routes later; say so in the report). Create `services/gold/{redemption,sale,exchange,pledge}.py`; tests in `tests/services/gold/test_redemption.py`, `test_sale.py`, `test_exchange.py`, `test_pledge.py`. Exact test names from the plan:
- `test_auto_redemption_asks_did_you_still_hold_it` (a proposal is returned, default yes after 30 days, nothing closed before confirmation)
- `test_confirmed_redemption_writes_redemption_flow_source_rbi_notice_and_moves_to_past`
- `test_denied_redemption_writes_nothing`
- `test_sale_uses_fifo_lots`
- `test_past_holdings_kept_even_if_sale_action_disabled`
- `test_exchange_writes_one_credit_amount_both_sides_and_creates_new_piece`
- `test_exchange_default_credit_is_fine_grams_times_rate`
- `test_pledge_creates_gold_loan_liability_and_flags_holding`
Tests and implementation in the same pass; DB-using service tests use the `db_session` fixture (see `tests/services/assets/conftest.py`); they are not TestClient tests, so you may list them as "run by Claude" only if they stall.
## Behaviour (spec 4.4, 12.B.5, 12.B.6)
- Redemption amount = grams x the anchor's `price_per_g_999`, flow `redemption`, `source='rbi_notice'`, dated on the redemption date; then `Asset.status='past'`. Premature redemption only when the user marks it. Past holdings are kept whatever the sale setting says.
- Sale: FIFO by purchase lot (`fifo_consume` over `Lot`s built from purchase flows' `quantity`); writes a `sale` flow with `quantity`.
- Exchange: one credit amount on both sides (`exchange_out` on the old piece, `exchange_in` purchase on the new piece, same `amount`); default credit = fine grams x the 999 rate that day, or the jeweller's credit if typed. The new piece is a new `Asset` plus `GoldDetail` with the same owners.
- Pledge: creates an `AssetLiability(kind='gold_loan')` and sets `GoldDetail.pledged=True`.
## Decisions already taken
- No new table: the redemption proposal is a returned dataclass (`RedemptionProposal`: holding id, series, date, amount, `default_confirmed_after = proposed_on + 30 days`), computed on demand from `SgbSeries` and the anchor. Where "asked once" is remembered belongs to H-G7 (notifications). `confirm(db, proposal, held: bool, on)` does the writing.
- No migration is expected; if one seems needed, stop and report.
- A plan name that differs in the merged code: use the merged name and report it ("merged name is X").
## What the plan leaves to you
Function signatures beyond the plan's file names; decide and report. Report line: CODEX REPORT: H-G6a.
