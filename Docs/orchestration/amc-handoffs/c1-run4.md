# Handoff c1-run4: The date printed in the file; one month end, one set of files

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c1`. **Branch:** `batch/amc-r2-c1` (new; already switched by Claude). **Base:** all of Release 1, reviewed.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R2-1`. Do not read the rest of the plan or the artifact. Skip the commit step. This handoff wins where the two differ.

**Decided by Claude, so you need not ask**

1. **`read_as_on(rows) -> date | None`** in `portfolio_disclosure_parsing.py`. Looks at the rows above the header row, at most 15, top to bottom, left to right, and returns the first date that follows one of these phrases: `as on`, `as at`, `as of`, `period ended`, `month ended` (any case; `ason` without a space too; then an optional `date`, `:` or `-`).
   - The date is in the same cell, or, when the cell ends right after the phrase, in the next non-empty cell of that row (text, a real date cell, or an xls date serial; `_maturity_cell` shows how serials are read).
   - Forms to read: `November 30,2026`, `November 30, 2026`, `30 Nov 2026`, `30-Nov-2026`, `30th September 2026`, `30.11.2026`, `30/11/2026` (day first). A form that is not a real date is skipped, never guessed.
   - A date without one of the phrases is ignored (Capitalmind prints an inception date first). A title with only a month ("FOR SEPTEMBER 2026", "Disclosure November, 2026") gives `None`.
2. **`ParsedSheet.as_on: date | None = None`**, last field, set by `parse_workbook`.
3. **Real title lines, for the text extracts** (`tests/fixtures/portfolio_disclosures/as_on_text/<house>.txt`, one row per line, cells separated by a tab; the lines below are the whole content, plus one invented header row). Claude read them from the November files:

| House | Row | Text |
|---|---|---|
| Bandhan | 0 | `Portfolio Statement as on November 30,2026` |
| Edelweiss | 0 | `PORTFOLIO STATEMENT OF EDELWEISS CRISIL IBX 50:50 GILT PLUS SDL SEP 2028 INDEX FUND AS ON NOVEMBER 30, 2026` |
| Mahindra | 1 | `Fortnightly Portfolio Statement as on November 30, 2026` |
| Invesco | 1 | `Monthly Portfolio Statement as on November 30, 2026` |
| ITI | 4 | `Monthly Portfolio Statement as on November 30,2026` |
| JM | 2 | `Monthly Portfolio Statement for the period ended 30.11.2026` |
| HSBC | 3 | `Portfolio Statement as of November 30, 2026` |

   For Bajaj, WhiteOak, Trust and Angel One use the September workbooks already in `tests/fixtures/portfolio_disclosures/`, and expect 30 September 2026.
4. **All saved workbooks:** add one test over every `*_asof_*` workbook there: each sheet with holdings gives the date in the file's name or `None`, never another date. Claude's trial found no wrong date. `None` is right for Shriram, Zerodha and some Tata sheets only; Capitalmind, Choice gold, Helios (date in the next cell), Navi and Sundaram (`month ended`) must give the date.
5. **`check_file_date(filename: str, named: date | None, sheets: list[ParsedSheet]) -> tuple[date | None, str]`** in `portfolio_disclosure_manual.py`; the second value is `"sheet"` or `"file_name"`. Only sheets with holdings count, over all members of a ZIP. A sheet date on or after the last business day of its month counts as that month's end: use `client._month_end_disclosure(day, <last day of that month>)`.
   - two dates left: `ValueError` with `{filename}: has two different dates, 31 October 2026 and 30 November 2026` (oldest first);
   - the sheet date is not `named`: `ValueError` with `{filename}: the file says 31 October 2026, expected 30 November 2026`;
   - no sheet date: `(named, "file_name")`; no `named` but a sheet date: `(sheet date, "sheet")`.
6. **`import_manual_files`** calls it before any database write, with `named = as_of or _filename_as_of_date(...)`. The month-end, future and 45-day checks then run on the date it returns; `date missing` is raised only when both are missing. `--allow-any-date` skips only the comparison with `named`, and then `named` is used. **The returned dict keeps its three keys**; two tests compare the whole dict. In the plan's tests, `file_result.date_from` means the second value of `check_file_date`.
7. **The daily job** never refuses a file for this. When a sheet with holdings has a date (month end rule as in 5) other than `file.as_of_date`, log once per file `_alert(amc_name, 'sheet_date_differs', f'file={file.source_url} sheet={first} file_date={file.as_of_date}')`. No alert for `None`. Nothing else changes: status, counts and saving stay as they are.
8. **F6, in `_fetch_dated_records`:** a record dated on the last business day is dropped only when an exact month-end record exists **for the same fund**: compare the hints with digits, month names and punctuation removed, in lower case (`None` equals `None`). Different funds may use different dates, and none of them may be lost. When both exist, the exact one is also taken when it is listed second and `keep_all=False`.
   - Tests: the three of the plan with one hint; one where fund A lists 31 and 29 and fund B lists only 29 (A's 31 and B's 29 are taken); one with `keep_all=False` and the 29 listed first.
   - Also in the static-page path (`_iter_located_files`): when an exact month end is in `references`, a reference of the same month whose date is only its last business day is dropped if its file name, with digits and month names removed, is the same. Test it with `portfolio-29-Jan-2027.xlsx` and `portfolio-31-Jan-2027.xlsx`.

**Existing tests:** any that break because an invented workbook prints another date than its name: change the workbook's title, not the rule, and list them.
**Neighbouring tests to run:** `tests/services/analytics/test_portfolio_disclosure_parsing.py`, `_manual.py`, `_client.py`, `_first_run_fixes.py`, `_retention.py`, `tests/services/analytics/test_debt_file_alerts.py`.
**Most important to get right:** a wrong-month file loaded by hand is refused with both dates in the message (three Invesco files in the November folder really were October's), and a file with no readable date still loads.
