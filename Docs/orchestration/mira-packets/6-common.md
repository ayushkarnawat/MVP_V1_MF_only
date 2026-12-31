# Mira check scripts (task T6 step 2): rules for runs 6a to 6d

These scripts show whether a finished part of Mira keeps its promises on many made-up cases. They are not unit tests: each one ends in **one line**, for example `jobs: 100 of 100 right`, and fails when a single case is wrong.

- **Where:** `backend/tests/mira_checks/check_<name>.py`, one test function `test_<name>(db_session)` (or without the database), printing its one line at the end with `print(...)`. The name starts with `check_`, so the normal test run does not collect it. Claude starts it by its path. Shared helpers go into `backend/tests/mira_checks/<run>_cases.py`, for example `6a` uses `a_cases.py`. **Create new files only.** If a check finds a fault in the app, do not repair the app: write the fault in your report.
- **The right answer never comes from the code you check.** Build each case from numbers you choose first, so the expected answer is known before the app runs. A check that calls the app twice and compares the two proves nothing.
- **Cases are written by rules, not one by one:** lists of parts that are combined with `random.Random(20261231)`, so every run is the same. Take care that the cases differ in what matters: person, language (English, Hindi script, Hindi typed in English letters), date, order of the lines, missing parts.
- **On failure** collect all wrong cases and show at most ten, each with its number, what was expected and what came. Never stop at the first.
- **Time:** the whole script in under one minute on SQLite. Make the family once and reuse it where a case changes nothing.
- **Made-up people only.** No real name, folio, PAN or phone number. Bodies of PDFs are not needed: give the app the lines it would have read.
- Open the tests that exist for the same part first (`backend/tests/services/mira/`): they show how the made-up family is built. Copy the way, not the cases.
- Never open `Docs/orchestration/2026-12-29-mira-accuracy-test/` or `C:\Users\Dell\mira-exam`.
