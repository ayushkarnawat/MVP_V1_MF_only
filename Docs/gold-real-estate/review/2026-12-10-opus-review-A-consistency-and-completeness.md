# Opus review A: consistency and completeness of the Gold and Real Estate package

*10 Dec 2026. Read-only review. Lens: requirement coverage, cross-document consistency, estimate, readiness for execution plans. Figures recomputed in Python (dates, floats, bisection XIRR); PDFs read with `pdftotext -layout`; codebase checked at tags `mf-rc` and `debt-rc3`.*

## (a) Verdict

**READY AFTER FIXES.** The scope is right and the phase lists agree. But the package describes an old codebase (Alembic 0054, "no admin UI"), one golden figure cannot be reproduced, Home double-counts gold funds, and the estimate leaves out integration and ops work. Every fix is a document edit.

## (b) Findings

| # | Rank | Where | What is wrong | Why it matters | Fix |
|---|---|---|---|---|---|
| 1 | **Blocker** | PROGRAM-SCOPE §6 (empty); spec §1 and §3; plan Q14 | §6 is a placeholder. Spec §1: "Alembic head 0054". Plan: "I found no admin UI in the repo". Spec §3 adds a new `app_config` table. At `debt-rc3` the head is **0071**, and `app_settings`, `feature_flags`, the `notifications*` tables, `content_versions`, `privacy_requests`, `vault` and `services/admin/` (job_catalog, settings_admin, privacy) already exist. | The intern would plan a duplicate config table, reminders outside the notification system, unregistered jobs, tables missing from privacy export, and colliding migration numbers. | Write §6: base branch or tag, next migration number (coordinate with the Explore lanes), modules to reuse. Use `app_settings`. Route reminders through `notification_kinds`. Register the jobs in the job catalog. Add the tables to privacy export. Re-open Q14: an admin site exists now. |
| 2 | High | PRD-07 §8 | "Every figure must match … family 20.74%". The PDF never gives purchase dates for the SBI Gold Fund (₹2,71,200) or the coins ("bought in 2018"). The dates implied by their own XIRRs (coins 10 Nov 2018, fund 17 Nov 2020) give a family XIRR of **20.72%**. No consistent lump-sum dates give 20.74%, and a fund SIP cannot reach 23.46%. | A required golden test cannot pass. The intern either invents data or weakens the test. | Add a fixture file with every dated flow for both X families. For RE, give purchase dates and loan terms for Kothrud, Andheri, FC Road and Lonavala, which only appear as totals. Record 20.72% (or the result of the chosen flows) as a stated deviation. Set tolerances (see #13). |
| 3 | High | PRD-07 GR-33/35/36; spec §7 | GR-36: "Home allocation 'Gold' = MF look-through gold + Gold module". The Gold module total (₹40,00,020) includes the SBI Gold Fund, and look-through already counts the fund's gold. | This double-counts gold funds on Home, the exact failure PRD-07 §1 targets ("zero tickets… counted twice"). | Define Home Gold = MF look-through gold + Gold-module assets whose source ≠ `mf_link`. Add a golden test with a CAS-held gold fund. |
| 4 | High | PROGRAM-SCOPE §3; plan | (i) "plus 25%" against the plan's "±25%": is contingency in the figures? (ii) "12 to 15 weeks, two lanes": the critical path F + R-lane + X runs 65 to 77 days, so 13 to 15.4 weeks with no slack and two engineers. (iii) Work is missing; see (e). | The owner plans from this number. | Clarify both points. Adopt (e). |
| 5 | High | PROGRAM-SCOPE §4, cut 3 | Cutting "Past holdings and sale (GR-23)" leaves GR-21 in, and GR-21 "moves to Past holdings". The 2015-16 to 2018 tranches have already matured, so adding one creates a past holding at once. | The cut breaks a kept requirement. | Keep the Past holdings list and cut only the sale action, or cut GR-21 with it. |
| 6 | High | PROGRAM-SCOPE lines 19, 41–42 | Line 19: "about **105 to 125**"; line 84: "about 103 to 124". Two links point nowhere: "but see the Vault note in the review fixes" and "(see review fixes)". | The plan-from document is internally inconsistent and refers to text that does not exist. | Use 103–124 (or the revised figure). Replace both dangling references with the actual decisions on the Vault and the admin site. |
| 7 | High | ID coverage (table in section (c)) | RR-35 and RR-36 have no phase in PRD-08 §7. X claims "PRD-07/08 §5.6 and §5.7", which re-assigns GR-35/36 (G1) and RR-25–34 (R1/R2). GR-7 and GR-27 are split across G1 and G2 with no sub-IDs. GR-29 says "Phase 1 here" but PRD-07 §7 puts it in **G2**. RR-13a is missing from PRD-08 §7. GR-34 (gold disclaimer) is in G1 while RR-35 (RE disclaimer) is in X. | The intern's per-phase plans will drop or duplicate work. | X = RR-35, RR-36 plus the spec items. Add GR-7a/7b/7c and GR-27a/27b. Fix the GR-29 text to read "Phase 2 here too". Add RR-13a to PRD-08 §7. Name one owner (F or X) for `asset_reminders_daily`. |
| 8 | High | Spec §3 against §4.2a, §4.2b, §6.1, §9 | Missing columns: anchor averaging window and `window_partial` (4.2b), and `gold_etf_backing.kind` (4.2a). `price_index_series` codes clash with §6.1, and its loader ("RBI from DBIE export, NHB from its press-release PDF") contradicts §9. Nothing stores RBI revisions or reminder state. | Migrations are written from §3. | Add the columns and align the codes. Store reminder state, or use `notifications`. |
| 9 | Medium | RR-11; PRD-08 §4; ADR-008; plan Q2 | RR-11: "**RBI HPI Pune**". PRD-08 §4: "our own ingested tables where states publish them". ADR-008: "calibrated on their monthly gold disclosures". Spec 4.2a: calibrate on RBI anchors; the RR table covers Delhi only. | Engineers will build to the old text. | Fix all three. Accept ADR-008 before build. |
| 10 | Medium | PRD-07 §4, §7 G3, §10; README; plan Q6; decisions.md | These still say demat comes "after spike 0a" and needs "the owner's real-statement test". decisions.md has **no 10 Dec entry** for the scope statement or the estimate. | Stale direction; unrecorded decision. | Update the text. Add the 10 Dec entry. |
| 11 | Medium | Plan; RR-13a | Hero stat "~13 new tables (9 user data, 4 reference)" against 19. "The table … below are the 21 Nov figures" sits above the 10 Dec table. Q21: "10 to 12 weeks". RR-13a says notifications will come "once that exists"; they exist. | Contradictory numbers. | Edit them. |
| 12 | Medium | PDF requirements missing with no recorded reason | **Gold:** advisor target band (§10); resale deduction % (§07); the note on a "loss" for new jewellery (§07); tap-to-drill and slice filters (§08/§09); Gold Fund manual entry (§01), now statement-only; "Amount paid *" made optional. **RE:** loan "Current outstanding *" mandatory → estimated (not in "Differences"); "Last professional valuation" tile; source badge colours; "Not rented – add rent"; rented-yield table; gross donuts against a net tile; the "Commercial Property" and Residential "Other" types; valuation source "Other". | The PDFs are the authority for screen content. | Map each one to an ID or to "Differences". |
| 13 | Medium | PRD-08 §8 | "EMI ₹44,693, outstanding ₹45,00,648" holds only with the **unrounded** EMI (rounded: ₹45,00,640). "RR ₹1,07,00,000, +26.2%" is rounded; exact is ₹1,07,02,341 and +26.14%. | The tests will fail on rounding. | State the rounding rule and the expected exact values. |
| 14 | Medium | PRD-08 RR-3, §10; spec `stamp_duty_rules` | Which states get seeded is undefined. The Pune rule comes from a third-party guide and pre-fills ₹5,55,000, while the fixture uses ₹5,00,000. | Unbounded data work, and the fixture conflicts with the pre-fill. | Name the seeded states (or Maharashtra plus Delhi only, with "not available" elsewhere). Have the fixture override the estimate. |
| 15 | Medium | RR-13a against RR-14; GR-11; RR-7 | The two property reminders (12-month nudge, R1; index reminder, R2) never say how they interact. The "500 g+" band has no midpoint. The `value_mode` of a rough property is not stated. | Each is an open behaviour decision. | Decide each and write it down. |
| 16 | Low | Several | The §4 cuts add up to 12–13 days, not "12 to 15". The README omits PROGRAM-SCOPE and the 10 Dec reports. The PRD status lines still say 23 Nov. The study says "state by state" and "We have none". The fixture's Series III (tranche 66) is one of the 12 unconfirmed SGB rows. | Small. | Recount, update, and review tranche 66 first. |

## (c) Requirement-ID phase map (PRD §7 / PROGRAM-SCOPE §1 / plan)

| IDs | PRD §7 | PROGRAM-SCOPE | Plan | Issue |
|---|---|---|---|---|
| GR-1–6, 8, 9, 12–20, 26, 28, 31–36 | G1 | G1 | G1 (no IDs) | none |
| GR-7 | G1 (b, c in G2) | same | — | split, no sub-ID |
| GR-27 | G1; second lens G2 | same | lens missing from plan G2 | split |
| GR-10, 11, 21–25, 30 | G2 | G2 | G2 | none |
| GR-29 | G2 | G2 | G2 | GR-29 text says "Phase 1 here" |
| RR-1–6, 8–11, 14–16, 25–28, 33 | R1 | R1 | R1 | none |
| RR-7, 12, 13, 17–24, 29–32, 34 | R2 | R2 | R2 | none |
| RR-13a | §9 only | R2 | R2 | missing from PRD-08 §7 |
| RR-35, RR-36 | **none** | X only by "§5.7" | X (text only) | unassigned |
| GR-35, 36, RR-25–34 | G1/R1/R2 | also X via "§5.6, §5.7" | — | double assignment |

## (d) Checked and confirmed OK

- **Scope statement:** right, given the RR-27 correction (PRD-08 §7 R1 lists RR-27). Out everywhere: silver, digital gold, IBJA, other RR states, N5, loan certificates. Demat is out too, apart from the stale lines in #10.
- **Phase lists:** G1, G2, R1 and R2 ID lists equal PRD §7. The phase figures add up to 103 and 124. The plan's table matches §3.
- **Table count:** "19 tables (10 user, 9 reference)" matches spec §2 and §3 and ADR-008.
- **PRD numbering:** PRD-05 and PRD-06 are taken.
- **SGB CSV:** 67 tranches. Series I and III issue prices and dates match the PDF. The first tranches carry 2.75%. **NHB CSV:** 980 rows.
- **Owner answers:** N1–N5 are worded the same in the plan, the PRDs and decisions.md. The Haryana/UP line is recorded as superseded.
- **XIRR:** `xirr.py` uses the PDF §05 formula.

## (e) Estimate: my range

The counts are sound per requirement. What they leave out:

| Missing item | Days |
|---|---|
| Integration with the shipped platform (notifications, job catalog, app_settings, privacy export, content_versions consent wording, deletion/merge/HoF tests for 10 tables, SQLite and Postgres migrations with a deferred share-sum trigger) | +6–9 |
| Data loads and ops (PIN directory of about 1.6 lakh rows, 3-base-year NHB chain-linking, about 200 anchors backfilled to 2007 including pre-2015 RBI statistics, stamp-duty seed per state, alerts) | +4–8 |
| Home and Investments regression against the reviewed MF goldens, and the gold dedupe | +3–5 |
| Fixture authoring (#2) and frontend goldens | +2–3 |
| Two milestone deploy guides and records, one QA round, Opus gates (the M1–M4 pattern) | +5–8 |

**My range: 125 to 155 dev-days.** That is about 14 to 18 calendar weeks with two engineers after F, or 25 to 31 weeks with one. Most uncertain: **G1** (rate history to 2007, 14 historical unit breaks, ops gates), **R1** (PIN and NHB loaders, stamp-duty coverage), **X** (changes to screens already reviewed).

## (f) Recomputed numbers

| Figure | PDF / PRD | Recomputed | OK? |
|---|---|---|---|
| SGB '20 XIRR with / without interest | 22.28 / 20.65% | 22.279 / 20.646% | yes |
| SGB '20 interest, 12 payments | 13,917 | 13,917.00 (28 Oct 2020 to 28 Apr 2026) | yes |
| SGB '23: 5 payments / XIRR | 11,623 / 41.39% | 11,623.13 / 41.386% (39.40% without) | yes |
| ETF / necklace XIRR | 31.16 / 15.72% | 31.156 / 15.719% | yes |
| Fund / coins XIRR | 23.46 / 21.42% | no dates in the PDF | **undefined** |
| Family XIRR | 20.74% | 20.721% with the implied dates | **no** |
| Value / invested / P&L / % | 40,00,020 / 12,66,950 / 27,33,070 / 215.7% | same; 215.72% | yes |
| Fine gold | 258.07 g | 258.066 g | yes |
| Allocation / paper share | 19.4/20.5/23.4/36.8; 63% | 19.37/20.46/23.37/36.80; 63.20 | yes |
| Share of net worth | 3.32% | 3.3195% | yes |
| Benchmark 1/3/5/10Y | 34.20/38.93/27.39/17.46 | 34.20/38.93/27.39/17.46 | yes |
| Baner CAGR | 9.62%, 1,933 d | 1,933 d; 9.620% (10.22% at 5 y) | yes |
| EMI / outstanding after 63 | 44,693 / 45,00,648 | 44,692.90 / 45,00,648 (45,00,640 at rounded EMI) | yes* |
| LTV / remaining / interest in next 12 months | 33.3% / 14 y 9 m / 3.76 L | 33.34% / 177 m / 3,76,421 | yes |
| Yields: gross / cost / net / rented / all | 4.00/6.51/3.41/4.83/2.19 | 4.00/6.506/3.407/4.831/2.188 | yes |
| RE totals: appreciation / LTV / net share / gross share | 63.5/24.7/53.1/60.1 | 63.46/24.71/53.11/60.07 | yes |
| RR value / difference | 1,07,00,000 / 26.2% | 1,07,02,341 / 26.14% | rounded |
| Stamp duty, Pune rule, on ₹75 L | ₹5,55,000 | 5,25,000 + 30,000 | yes |
