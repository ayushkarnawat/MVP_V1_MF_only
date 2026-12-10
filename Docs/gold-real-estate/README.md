# Gold and Real Estate: everything in one place

*Created 1 Dec 2026. Status: planning only. Nothing is built; no emails have been sent (the owner sends
them). The module work starts after the Mutual Funds release program (M4, QA round) is finished.
All five new owner questions (N1 to N5) were answered on 1 Dec 2026; Phase 0 spikes ran the same day
(results in `research/` and in the plan's "Phase 0 results" chapter).*

**Direction (owner, 23 Nov 2026):** build in-house; free and legal sources only (a free API is fine, a
paid vendor is never a dependency); make adding gold and property effortless. The two stakeholder PDFs
stay the authority for **formulas, worked examples and screen content**. The PRDs here are the authority
for **scope, data sources, add flows and phasing**.

**Start here (10 Dec): [`PROGRAM-SCOPE.md`](PROGRAM-SCOPE.md)** is the document the intern plans from: the confirmed
scope, what is in and out, the answer to "why not by hand", the estimate (125 to 155 dev-days), the entry conditions
and the codebase as of 10 Dec. The spec's **section 12** holds the rules fixed by the three Opus reviews
(`review/`). PRD-07 and PRD-08 section 11 list the requirement IDs the review added.

The intern's question ("why by hand?") is answered in [`INTERN-ANSWER-why-not-by-hand.md`](INTERN-ANSWER-why-not-by-hand.md).

## Read in this order

| # | File | What it is | Time |
|---|---|---|---|
| 1 | [`study/2026-11-23-gold-real-estate-pdf-study.md`](study/2026-11-23-gold-real-estate-pdf-study.md) | Our reading of both stakeholder PDFs: verdict, how to read them, section-by-section reaction, what they miss | 15 min |
| 2 | [`plan/2026-11-21-gold-real-estate-plan.html`](plan/2026-11-21-gold-real-estate-plan.html) | The planning workbook (open in a browser): v2 chapter first, then research, backend, frontend, flows, screen mockups, phasing, decided and open questions | 40 min |
| 3 | [`prds/PRD-07-Gold-Tracker.md`](prds/PRD-07-Gold-Tracker.md) | Gold requirements GR-1 to GR-36, phasing, golden tests | 20 min |
| 4 | [`prds/PRD-08-Real-Estate-Tracker.md`](prds/PRD-08-Real-Estate-Tracker.md) | Real Estate requirements RR-1 to RR-36, phasing, golden tests | 20 min |
| 5 | [`specs/2026-11-23-gold-real-estate-data-model-and-engines.md`](specs/2026-11-23-gold-real-estate-data-model-and-engines.md) | Tables, the in-house gold rate engine, the property index engine, APIs, jobs, spikes | 30 min |
| 6 | `ADR-008` in [`../PRDs/ADR-Technical-Stack-Decisions.md`](../PRDs/ADR-Technical-Stack-Decisions.md) | The architecture decision (Proposed). It lives in the shared ADR file, not here, so there is one source of truth | 5 min |

## All files

| Folder | Contents |
|---|---|
| `source-pdfs/` | The two stakeholder requirement PDFs as received: `Unifolio_Gold_Analytics_Requirements.pdf` (17 pp, Oct 2026) and `Unifolio_Real_Estate_Analytics_Requirements.pdf` (18 pp, Sep 2026) |
| `study/` | The PDF study |
| `plan/` | The planning workbook (HTML). Owner answers saved inside the page are stored with the artifact, not in the file |
| `prds/` | PRD-07 Gold, PRD-08 Real Estate (PRD-05 and PRD-06 were already taken by Auth Flow and Mutual Funds page redesigns) |
| `specs/` | Data model, engines, APIs, jobs |
| `review/` | The three Opus review reports of 10 Dec 2026: A consistency and completeness, B codebase fit, C maths, privacy and legal |
| `research/` | Source research with confidence levels (gold prices, real estate data) and the four Phase 0 spike reports of 1 Dec 2026: 0a demat statements (unfinished, needs the owner's statement), 0b RBI HPI and NHB RESIDEX, 0c gold rate accuracy (PASS), 0d Ready Reckoner PDFs and Maharashtra |
| `outreach/` | Who to email and the draft emails |

There is no Excel file for this work. (`Docs/2026-11-13-live-feature-inventory.xlsx` is the live feature
inventory of the Mutual Funds app, not part of Gold and Real Estate.)

## Where the outreach emails are (for copy and paste later)

[`outreach/2026-11-23-gold-real-estate-data-outreach.md`](outreach/2026-11-23-gold-real-estate-data-outreach.md):
section 1 is the priority table of 10 organisations with addresses and a "verified" column; section 2
has a ready-to-paste draft for each (IBJA, NHB, RBI DSIM, RBI SGB, AMFI, IGR Maharashtra, data.gov.in,
NSE and BSE, property-data firms). The addresses behind it, with where each was seen, are in
`research/2026-11-23-gold-price-sources.md` (section 7) and
`research/2026-11-23-real-estate-free-sources.md` (section 9). The plan page's Research chapter, part H,
summarises them. Nothing has been sent; each email has `<placeholders>` for name, role and user numbers.

## Related records elsewhere in the repo

- `decisions.md`, entry "2026-11-23 - Gold and Real Estate plan v2: in-house first"
- `Docs/orchestration/delegation-log.md`, entry `gold-real-estate-v2-research`
- Existing demat research this work builds on: `Docs/superpowers/specs/2026-08-25-phase-2-demat-integration-decision-memo.md`
