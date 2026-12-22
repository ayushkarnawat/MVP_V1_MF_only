# Handoff c1-run7: Finish the server browser, and lock a house while the daily jobs write it

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c1`. **Branch:** `batch/amc-r2-c1`. Your c1-run6 work is committed and lane 2's upload code (`house_lock.py`, `app/services/intake/run.py`) is merged in.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Also read:** `c1-run6.md` in this folder: its limits and decisions still hold. This handoff wins where they differ. You were right to stop: `backend/app/services/admin/degraded.py` is now yours to change.

**Part A: bookkeeping that nobody is e-mailed about**
1. In `degraded.py`, rows with feature `Server browser` are records, not failures. Leave them out of `due_for_email`, of the digest and of everything Admin Today reads. One constant and one filter, used in each query; read who else queries `DegradedPart` and list it in the report. `intake/due.py` already filters by feature: leave it.
2. Record `visited` before the visit starts, and `refused` after a refusal, with the India date in the detail. `record_degraded` drops a repeat within ten minutes, swallows errors and replaces the detail: that is not enough for a rule that protects a site. Write these rows in `server_browser.py` in their own short session. **If the `visited` row cannot be saved, do not visit.** The detail keeps every different day (at most 10). `scope_key` is `<house in lower case>|<holdings or factsheet>|<YYYY-MM>`, as `may_visit` reads it.
3. `may_visit` counts a visit per house, whatever the kind. Keep that.

**Part B: corrections to the visit (found in review)**
4. The guard stops at any answer of 400 or more, from any address. Real pages load trackers, fonts and pictures that often answer 404 or 403, so the visit would nearly always end as `changed` or `refused`. New rule:
   - **Page and file** (the main frame's document, `robots.txt`, and the file itself): as today. 401, 403, 406 and 429 are `refused`, other 4xx and 5xx are `changed`; a missing `robots.txt` (404) allows.
   - **Other requests to the same site** (same registrable host or a subdomain of it): 401, 403, 406 and 429 on a `fetch` or `xhr` stop the visit as `refused`; every other error is passed on to the page.
   - **Other sites:** never a reason to stop; pass the answer on.
5. Human check and sign-in: look only at the main frame's document, and only at what a visitor sees after the page has settled (visible text; a password field that is visible). A hidden sign-in form in a menu, or a script file that contains the word captcha, is not a refusal. A visible check still stops at once.
6. `robots.txt` decides over the page address and the file address, not over the page's own scripts and data calls.
7. Playwright does not send the hops of a redirect through the route again. Prove with a local test server (`http.server` on 127.0.0.1) what happens when a page or a file redirects to an address that answers 403 or that robots.txt disallows; the visit must end as `refused`. If the comment in the code is wrong, correct it.

**Part C: into the two daily jobs** (points 3, 4 and 5 of c1-run6)
8. Holdings: the by-hand branch in `refresh_portfolio_disclosures`. Factsheets: the by-hand houses in `amfi_factsheet_client`. Only when the switch is on, the entry has a spec, the month is missing and `may_visit` says yes. `asyncio.to_thread(fetch_with_browser, ...)`. Order: visit, load, commit, then report or close the house.
9. Outcomes for the house alert: `refused` → `refused`; `changed` → `no_file_found`; `not_out_yet` → nothing; loading failed → `could_not_read`. A by-hand house is otherwise named exactly as today.
10. Holdings go through `import_manual_files` as it is today. Both of your failing tests from c1-run6 must pass without changing what they assert.

**Part D: one writer per house**
11. Call `lock_house(db, amc_name)` in both daily jobs before the first write of each house, inside the transaction that writes it, so it is held until that house's commit. **Never hold it while a file is being downloaded or a browser runs.** Where downloading and writing alternate inside one house, take it at the first write; if a download can follow in the same transaction, say so in the report with the line, do not restructure the job. `import_manual_files` and `import_manual_fund_managers.py` called from the command line take it too.
12. After the lock is taken, a month that lane 2's upload saved meanwhile (`source_url` starts with `manual:i`) must not be replaced by the automatic file. Check what the existing rules do first; add a test either way.

**Tests to add (names free, one per numbered point at least);** nothing may reach a real site; tests with Chromium skip when it is missing. With the switch off: no visit, no row in `degraded_parts`, no browser import, the same summary as before.
**Neighbouring tests to run:** all of `tests/services/analytics/test_portfolio_disclosure_client.py`, `test_portfolio_disclosure_first_run_fixes.py`, `test_amfi_factsheet_client.py`, `test_house_alerts.py`, `test_server_browser.py`, `tests/scripts/test_refresh_jobs_summary.py`, `tests/services/intake`, and every test that names `degraded` (not those with TestClient: list them).
**Not yours:** `app/api/admin/`, `app/services/intake/`, `frontend/`, `tools/`.
**Report:** at most 10 lines inside ONE fenced code block, nothing before or after.
**Most important to get right:** after a refusal not one more request goes to that site, today or in a second job; and with the switch off nothing changes.
