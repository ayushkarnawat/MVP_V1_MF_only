# 01. Product overview

Unifolio is a wealth-tracking and research product for Indian households. A person imports a **Consolidated Account Statement (CAS)** from CAMS or KFintech and sees every mutual fund their family owns in one place, with accurate returns, tax, overlap and fund-quality information. They can also track gold and real estate, research any mutual fund (**Explore**), keep documents in a **Vault**, keep a **Journal**, get reminders, and export PDF reports.

It started as a free-core alternative to Mprofit for mutual funds only. Today it is multi-asset, with mutual funds the deepest module.

## Users
| Who | Needs |
|---|---|
| Head of Family (signs up, manages) | One family view, tax and gains, reminders, exports |
| Family member (tracked by the Head) | Own scoped view; own PAN-matched statement |
| Fund researcher | Screener, compare, category and AMC pages, scores, calculators |
| Asset tracker | Gold (physical, SGB, ETF, funds) and property values and reminders |
| Staff (admin web only, not part of the mobile app) | Jobs, data quality, flags, users |

**One flow for everyone.** No separate HNI and beginner screens; only tone and content differ.

## Principles
1. Honest data: every number carries its date; a missing value shows a reason, never a zero.
2. Exact money: decimal strings, never floating point.
3. Explicit consent, recorded against the exact text shown.
4. No advice: scores and scenarios are information, with disclaimers. Unifolio is not giving regulated investment advice or doing KYC.
5. Clear and calm, not game-like: no points, badges, streaks or confetti.

## Vocabulary
| Term | Meaning |
|---|---|
| CAS | Statement of all mutual fund holdings and transactions for a PAN, from CAMS or KFintech |
| Folio / scheme | An account with a fund house / a specific fund plan and option |
| XIRR | Annualised return allowing for dated cash flows |
| FIFO lot | Purchase lot, consumed first-in first-out on redemption; drives gains and tax |
| Head of Family | The one member holding the account owner role |
| TER | Fund expense ratio |

More: `Docs/Glossary.md`.

## How it is built (short)
One FastAPI backend and PostgreSQL 16; a React web app (plus a separate admin app). Hosted on one VM for staging. **There is no production environment yet.** Full picture: `Docs/PRDs/TDD-Unifolio.md`.
