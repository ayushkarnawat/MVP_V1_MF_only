# Staging record: November 2026 by-hand imports and the `nov-amc-rc1` fixes (21 Dec 2026)

System: LeapSwitch VM behind `ls-redesign.unifolio.in` (staging database only; nothing on AWS). Deployed tag `nov-amc-rc1` = `37fbc28c8ef06a345f886a9041ffe77fb5f21335` (was `qa-fixes-rc2`). No migration (Alembic stays 0099). Backup before deploy: `unifolio-20261221T135603Z.sql.gz`. Rollback image `leapswitch-backend:before-nov-amc` (= `:previous`); branch `before-nov-amc` on the VM.

## Why the first November run failed (all code, not the files)
- HSBC holdings: the header reader needed a literal `%`; HSBC prints "Percentage to Net Assets". Fixed in `portfolio_disclosure_parsing.py` (also the "(Ex Japan)" title cut).
- Factsheets: Kotak, Axis, Invesco, WhiteOak, JM, Trust returned `not_a_factsheet`, HDFC read 5 of 53 (with the table header glued to the first manager name) and ITI 7 of 21, because all houses changed the fund-manager wording in the November PDFs. New readers in `fund_manager_layouts.py`; Axis debt numbers, benchmark names and printed benchmark returns fixed in `fund_debt_layouts.py` / `benchmark_layouts.py`.
- Unmatched sheets: AMFI whitespace twins (Bandhan Money Market, Dynamic Term, Gilt, 10Y CM Gilt), a dead 2020 twin (JM Short Term), a "(Scrip Code ...)" title note (Invesco BSE Sensex ETF), abbreviated Edelweiss index names. Fixed in `portfolio_disclosure_matching.py` (`disclosure_families`, `live_scheme_ids`) and the Edelweiss `name_abbreviations`.

## Files (as of 30 Nov 2026) and results after the fixes
| House | Files | Result |
|---|---|---|
| Edelweiss | `Edelweiss.xlsx` (78 sheets; the site returns 403 to scripts, owner saved it from a browser) | matched=77 unmatched=0 schemes_written=300 |
| Mahindra Manulife | full monthly workbook `Mahindra.xlsx` (27 sheets) | matched=27 unmatched=0 schemes_written=122 (96 written, 26 failed weight checks: Arbitrage, Dynamic Term, Equity Savings, Short Term, Ultra Short to Short Term) |
| Invesco | 52 workbooks (18 equity + 34 debt/hybrid/FoF/ETF/index) | matched=52 unmatched=0 schemes_written=254 |
| JM Financial | 17 workbooks | matched=17 unmatched=0 schemes_written=149 |
| ITI | 1 workbook | matched=21 unmatched=0 schemes_written=114 |
| HSBC | 44 workbooks | matched=44 unmatched=0 schemes_written=228 |
| Bandhan | debt workbook + 76 per-scheme workbooks (FMP Series 209 has no file on the site) | matched=99 unmatched=0 schemes_written=632 (4 failed weight checks: Multi-Factor) |

Factsheets (as on 2026-11-30): HDFC active+passive 102 matched / 1 unmatched, ICICI 157/6, Kotak 121/0, Axis 87/0, Bandhan 86/0, Invesco 52/0, WhiteOak 23/0, ITI 21/0, JM 18/0, Trust 11/0. ITI, Invesco and Kotak raise `valuation_missing`: their November factsheets print no fund-level P/E or P/B (correct).

## Final read-only checks
- Newest disclosure date: 44 houses at 2026-11-30, 2 at 2026-10-31 (Groww, SBI), 6 at 2026-09-30 (AlphaGrep, Angel One, Bajaj Finserv, Trust, WhiteOak, Zerodha). Trust and WhiteOak have a factsheet but no holdings file this month; they were not in the files supplied.
- Fund managers: all ten factsheet houses at reference_period 2026-12-01; 0 manager names with header junk (the bad HDFC/ITI rows were replaced).
- Still `awaiting_manual_upload` for 2026-11-30 (no file covers them): Bandhan 17, Edelweiss 13, HSBC 54, Invesco 14, JM 29.

## Decisions and open points
- Owner approved (21 Dec 2026): code changes and deploy, the Edelweiss/Invesco/Bandhan/Mahindra/HDFC-passive downloads, Mahindra's residency declaration click.
- Not done (needs the owner): collapse double spaces in AMFI `base_name` at the source; decide whether schemes with a last NAV over a year old should stay active. A script spoofing browser headers to fetch Edelweiss was not allowed.
- Follow-ups from the Opus review: printed benchmark returns now also fill for ABSL, Nippon, Edelweiss and quant pages (checked right, no test yet); debt numbers for abakkus, axis, canara, capitalmind and DSP are written for the first time next run (spot-check one DSP and one Canara fund); the UTI segregated-portfolio tie-break may raise a harmless `duplicate_match` alert.
- Deploy lessons: `deploy-redesign.sh` has no execute bit (run it with `sh`); a hand build followed by `docker builder prune -a` forces a second full build inside the script.

## Still behind, checked on staging 26 Dec 2026 (tag `amc-all-rc1`)
- Holdings not on 2026-11-30 (7 houses): Groww 2026-10-31; AlphaGrep, Angel One, Bajaj Finserv, Trust, WhiteOak, Zerodha 2026-09-30. SBI is now on November.
- Fund-manager data still on reference_period 2026-11-01, a month behind (21 houses): 360 ONE, ASK, Angel One, Bank of India, Canara Robeco, Capitalmind, Choice, DSP, Edelweiss, Franklin Templeton, Groww, HSBC, Jio BlackRock, Motilal Oswal, NJ, Old Bridge, PGIM India, Quantum, Sundaram, The Wealth Company, Unifi. The "all at 2026-12-01" check above covered only the ten by-hand houses.
