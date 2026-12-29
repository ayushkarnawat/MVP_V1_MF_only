# Handoff: November 2026 factsheet readers
**Status:** IN_PROGRESS

## Task
The monthly fund manager job finds no funds in these fund houses' November 2026 factsheets
(`looks_like_current_factsheet` returns `not_a_factsheet` with 0 scheme pages). Make each reader in
`backend/app/services/analytics/fund_manager_layouts.py` (`LAYOUTS`) read the current file again.

- Group A: `360`, `ask`, `boi`, `choice`, `franklin`, `hsbc`, and `capitalmind` (reads 4 funds but no
  "as on" date is found: see `as_on_pattern` in `fund_manager_resolvers.py`).
- Group B: `motilal` (two files), `nj`, `oldbridge`, `pgim`, `wealth`, `unifi`, `edelweiss`.

Work only on your group.

## Inputs (outside git, read only)
- `D:\nov-work\factsheets-auto\<layout>-N.pdf`, and `text\<layout>-N.txt`: exactly what
  `extract_page_text` returns, pages split by `=====PAGE i=====`, `\r` removed. Edelweiss has text only.
- `D:\nov-work\factsheets-auto\last-loaded-funds.txt`: `house|month|base_name` loaded last time (September
  data). The November read should find about these funds; explain every one that is missing.

## Done means
1. For each house: scheme pages >= the entry's `min_schemes`, every manager on the page with name and
   "since" text as printed, and the latest "as on" date is in November 2026.
2. Tests in `backend/tests/services/analytics/test_factsheet_nov2026_auto_layouts_<a|b>.py`, in the style
   of `test_fund_manager_nov2026_layouts.py` (real page text trimmed to title and manager block, inline).
3. Existing tests of these readers still pass: an older layout that works today must keep working.

## Constraints
- Never add a factsheet file, or a whole-file text dump, to git. No new dependencies. No network access needed.
- A reader must not invent: skip a page rather than guess a fund title or a manager. A wrong manager on a
  fund is worse than none.
- Do not touch another group's readers, the weight checks, the job, or the database. Do not commit.

## Approaches rejected
- Loosening the "not a factsheet" or month checks: they are the guard against loading the wrong file.
- One generic reader for all houses: layouts differ, and a generic one matches holdings tables.

## Open questions
If a house cannot be read safely, say which and why instead of forcing it. Report per house: funds
found, funds expected, missing ones.
