# P5 Task 6: where "approximate" is shown for funds with opening-balance lots (audit, 4 Dec 2026)

**Method:** static search of `batch/debt-candidate` (`2a4d7312` and later: `rg` for `opening_lot`, `cost_source`, `approximate`, then the files that print invested, returns or gain). Nothing was looked at in a browser, so each "missing" row is a candidate, not a seen bug; the owner's look decides which rows get the label. The label text is the existing one. **No mockup exists for any added placement**, so this is the list for the owner's look before the packet (Task 10, second part) is written.

## 1. Where the label exists today
| Screen | File | Wording today |
|---|---|---|
| Overview holdings table (row note under the fund) | `features/mutual-funds/overview/HoldingsTable.tsx:581` | "Includes an opening balance" (shown when `opening_lot` is set) |
| Fund detail pop-up (desktop) | `components/mf/FundDetailModal.tsx:68` | Badge "cost approximate" when `opening.cost_source === "nav_on_start"` |
| Fund detail (mobile) | `mobile/features/holdings/MobileFundDetailView.tsx:511` | same badge, same rule |

Note the two wordings differ and the rules differ (a note for any opening lot; a badge only when the cost was estimated from the NAV on the start date). The spec's word is "only in some places"; unifying them is an owner choice, not made here.

## 2. Where cost, returns or gain are shown with no label (candidates)
The backend already sends `opening_lot` on holdings rows and on the fund page summary (`fund_page/summary.py`, `OpeningLotOut`); these screens ignore it.
| # | Screen | File | Shows |
|---|---|---|---|
| A1 | Individual fund page, investment details and stat band | `features/individual-fund/overview/InvestmentDetails.tsx`, `StatBand.tsx` (type has `opening_lot: unknown`, unused) | invested, gain, returns for the fund |
| A2 | Printed report, holdings table | `print/groups/overview/OverviewSections.tsx` | invested, returns per fund (the print path uses the Overview table's columns, so check whether the note prints) |
| A3 | Printed report, returns and XIRR | `print/groups/performance/ReturnsXirrPrint.tsx` | returns, XIRR (the screen has an XIRR opening-balance disclaimer; check the print does) |
| A4 | Sold funds section and the new Closed holdings card | `components/mf/SoldFundsSection.tsx`, `features/mutual-funds/overview/ClosedHoldings.tsx` | realised gain and payout (an opening lot sold or matured has an estimated cost) |
| A5 | Portfolio summary strip (portfolio and Home totals) | `features/portfolio/sections/SummaryStrip.tsx` | invested and returns totals that include opening lots |
| A6 | Mobile holding cards | `mobile/features/dashboard/MobileHoldingCard.tsx`, `MobileHoldingCardSummary.tsx` | invested and returns per fund |
| A7 | Mobile detail sheet | `mobile/features/holdings/MobileFundDetailSheet.tsx` | invested and returns |

## 3. Backend side
`opening_lot` is present on `HoldingRow` and the fund page summary only. Realised rows (`RealizedFund`) carry no opening flag: A4 needs a backend field (`opening_cost_estimated: bool`) before a label can show there. Totals (A5) have no flag either.

## 4. Proposed split for the owner's look
- **Do in Task 10 (no new design, existing text):** A1 and A7 (the same note or badge already used elsewhere), A2 (print the note the table already shows).
- **Needs an owner decision on wording or placement:** A3 (print disclaimer), A5 (totals), A6 (compact cards: icon or dot?).
- **Needs a backend field first:** A4.
- **Out of this release:** nothing is dropped; a placement not approved stays a recorded gap.

Allowed-file list for the Task 10 second packet follows the owner's choices above.

## 5. Owner decisions (4 Dec, "go with your recommendations")
A1, A2, A7 as proposed; A3 (print the same note), A5 (one muted line under the totals when the data says any holding has an opening lot) and A6 (the `≈` marker before the invested value, with an accessible name) as recommended. All use the one existing wording (`frontend/src/lib/approximateCopy.ts`). A4 stays a recorded gap (needs a backend `opening_cost_estimated` flag on realised rows); it is not in this release unless the owner asks. Packet: `2026-12-04-debt-p5-t10b-packet.md`.
