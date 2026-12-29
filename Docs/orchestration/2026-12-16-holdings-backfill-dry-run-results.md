# Holdings-history backfill: dry-run results (run 16 Dec 2026, saved 29 Dec)

**Status:** dry run only. Nothing has been written to the database (`rows_written` 0 everywhere).

Command per house, on the staging VM: `scripts/backfill_holdings_history.py --amc "<name>" --months 36 --source both --pace-seconds 2 --dry-run`.
Source: the VM's `/tmp/bf-dry-first.log` and `/tmp/bf-dry2.log` (may not survive a restart). The log cuts long `notes` lines, so the error column can be incomplete.

## Summary
- **52 fund houses run:** 47 report `complete`, 5 report `no_archive` (Bandhan, Taurus, Mahindra Manulife, Invesco, HSBC).
- **`complete` does not mean there is data:** 14 of the 47 show **0 rows available**: Groww, Angel One, HDFC, Canara Robeco, Jio BlackRock, Abakkus, Bajaj Finserv, Baroda BNP Paribas, Trust, WhiteOak Capital, Monarch, Edelweiss, ITI, JM Financial. So 33 houses have rows to write.
- **Rows available in total:** 7,126,193.
- **Download errors seen:** HTTP 403 (Groww, Angel One, Tata, Bajaj Finserv, Mirae Asset, WhiteOak), 406 (Trust), 500 (Union), 504 (Canara Robeco), network errors (HDFC, Motilal Oswal, Samco).

## Before any `--commit`
1. One house at a time, `--pace-seconds 2` or slower, never 02:00 to 03:30 or 05:40 to 07:00 IST. Keep each `run_id` (undo: `--undo <run_id>`).
2. Check free disk first: 5.4 GB was free on 26 Dec.
3. Look at rows colliding, months without an archive and unreadable files (Nippon India: 471) before writing that house.
4. The owner's yes is still needed.

## Per house
| Fund house | Status | Rows available | Months without archive | Scheme-months skipped | Rows colliding | Sheets rejected / unmatched / files unreadable | Errors seen |
|---|---|---|---|---|---|---|---|
| Nippon India Mutual Fund | complete | 1,077,239 | 2 | 1,219 | 3,580 | 0 / 471 / 0 |  |
| Shriram Mutual Fund | complete | 42,346 | 1 | 0 | 18 | 0 / 0 / 0 |  |
| PPFAS Mutual Fund | complete | 74,364 | 0 | 0 | 8 | 1 / 0 / 0 |  |
| Groww Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 | http_403 |
| Helios Mutual Fund | complete | 33,946 | 1 | 0 | 0 | 0 / 0 / 0 |  |
| Capitalmind Mutual Fund | complete | 4,732 | 19 | 0 | 0 | 0 / 0 / 0 |  |
| Angel One Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 | http_403 |
| Union Mutual Fund | complete | 187,023 | 7 | 278 | 0 | 0 / 3 / 0 | site_error_http_500 |
| HDFC Mutual Fund | complete | 0 | 35 | 353 | 0 | 0 / 0 / 0 | network_error |
| Canara Robeco Mutual Fund | complete | 0 | 34 | 0 | 0 | 0 / 0 / 0 | site_error_http_504 |
| Kotak Mahindra Mutual Fund | complete | 80,348 | 30 | 784 | 0 | 0 / 14 / 0 |  |
| AlphaGrep Mutual Fund | complete | 1,092 | 34 | 0 | 0 | 1 / 0 / 0 |  |
| Tata Mutual Fund | complete | 497,559 | 1 | 0 | 3,504 | 24 / 205 / 0 | http_403 |
| Sundaram Mutual Fund | complete | 388,172 | 0 | 324 | 0 | 0 / 186 / 0 |  |
| Choice Mutual Fund | complete | 34 | 27 | 0 | 0 | 0 / 0 / 0 |  |
| UTI Mutual Fund | complete | 340,148 | 9 | 1,107 | 0 | 29 / 442 / 0 |  |
| PGIM India Mutual Fund | complete | 122,638 | 17 | 0 | 602 | 0 / 3 / 0 |  |
| Navi Mutual Fund | complete | 52,132 | 19 | 200 | 0 | 0 / 49 / 0 |  |
| Bandhan Mutual Fund | no_archive | 0 | 36 | 0 | 0 | 0 / 0 / 0 |  |
| Jio BlackRock Mutual Fund | complete | 0 | 34 | 0 | 0 | 0 / 0 / 0 |  |
| Unifi Mutual Fund | complete | 4,478 | 22 | 2 | 0 | 4 / 0 / 0 |  |
| Zerodha CASE Mutual Fund | complete | 32,397 | 0 | 20 | 0 | 0 / 13 / 0 |  |
| Abakkus Mutual Fund | complete | 0 | 33 | 0 | 0 | 0 / 0 / 0 |  |
| quant Mutual Fund | complete | 119,736 | 0 | 266 | 0 | 17 / 108 / 0 |  |
| Bajaj Finserv Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 | http_403 |
| ICICI Prudential Mutual Fund | complete | 609,395 | 16 | 1,117 | 1,510 | 112 / 444 / 0 |  |
| DSP Mutual Fund | complete | 458,018 | 0 | 698 | 940 | 5 / 563 / 0 |  |
| Motilal Oswal Mutual Fund | complete | 322 | 32 | 191 | 0 | 0 / 0 / 0 | network_error |
| NJ Mutual Fund | complete | 44,815 | 0 | 0 | 0 | 1 / 0 / 0 |  |
| Franklin Templeton Mutual Fund | complete | 93,160 | 0 | 0 | 36 | 0 / 64 / 0 |  |
| Quantum Mutual Fund | complete | 17,922 | 16 | 0 | 0 | 0 / 32 / 0 |  |
| Samco Mutual Fund | complete | 35,450 | 1 | 52 | 0 | 0 / 0 / 0 | network_error |
| 360 ONE Mutual Fund | complete | 38,530 | 10 | 0 | 204 | 0 / 0 / 0 |  |
| The Wealth Company Mutual Fund | complete | 15,007 | 22 | 48 | 0 | 2 / 0 / 0 |  |
| Old Bridge Mutual Fund | complete | 4,932 | 25 | 8 | 0 | 0 / 0 / 0 |  |
| Baroda BNP Paribas Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 |  |
| SBI Mutual Fund | complete | 541,885 | 2 | 835 | 370 | 0 / 1,680 / 0 |  |
| Bank of India Mutual Fund | complete | 178,368 | 1 | 136 | 427 | 1 / 57 / 0 |  |
| Trust Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 | http_406 |
| Mirae Asset Mutual Fund | complete | 403,625 | 0 | 528 | 27 | 0 / 187 / 0 | http_403 |
| LIC Mutual Fund | complete | 317,548 | 0 | 295 | 28 | 0 / 92 / 0 |  |
| Axis Mutual Fund | complete | 687,937 | 0 | 784 | 1,853 | 0 / 590 / 0 |  |
| Aditya Birla Sun Life Mutual Fund | complete | 620,895 | 1 | 1,210 | 1,778 | 1 / 682 / 1 |  |
| Taurus Mutual Fund | no_archive | 0 | 36 | 0 | 0 | 0 / 0 / 0 |  |
| WhiteOak Capital Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 | http_403 |
| Monarch Mutual Fund | complete | 0 | 33 | 0 | 0 | 0 / 0 / 0 |  |
| Edelweiss Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 |  |
| Mahindra Manulife Mutual Fund | no_archive | 0 | 36 | 0 | 0 | 0 / 0 / 0 |  |
| Invesco Mutual Fund | no_archive | 0 | 36 | 0 | 0 | 0 / 0 / 0 |  |
| ITI Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 |  |
| JM Financial Mutual Fund | complete | 0 | 35 | 0 | 0 | 0 / 0 / 0 |  |
| HSBC Mutual Fund | no_archive | 0 | 36 | 0 | 0 | 0 / 0 / 0 |  |
