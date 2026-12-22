# AMC pipelines: rules for Codex (read after the two standing rule files)

- **Scope:** only the task named in your handoff. No refactor, no new flag, no extra feature. `frontend/**` is off limits unless the handoff says otherwise.
- **Shell and git:** no git of any kind and no shell that changes anything; Claude commits. Run unit and service tests from `backend/` with `-q`. Do not run API (TestClient) or Postgres tests: list them under "For Claude to run".
- **Own temp folder, always:** add `--basetemp=C:/tmp/<your lane folder name>` to every pytest command (for example `python -m pytest <file> -q -p no:cacheprovider --basetemp=C:/tmp/unifolio-amc-c1`). Without it, lanes delete each other's test files and pass or fail at random.
- **Slow files:** `test_portfolio_disclosure_client.py` takes about 3 minutes and `tests/test_migrations.py` about 7. While working, run only your own tests in them with `-k`; run the first one whole once, at the end; leave the second whole run to Claude.
- **Tests first:** write the named tests, show that each fails for the stated reason, then implement. Test names in the task are exact. A test never calls a real website; files and pages are saved fixtures or built in the test.
- **Never loosen or delete an existing test** unless the task names it. If one breaks, stop and report which and why.
- **Migrations:** the base head is `0100`. Create only the one your task names, with a working downgrade.
- **Never** change how we present ourselves to a fund house's site, retry a refused request another way, or add a request to a site that the task does not ask for.
- **Data safety:** good saved holdings are never deleted on a failure path.
- **Copy:** user-facing text and e-mail text are word for word from the task.
- **Line numbers** are from commit `ee8f9ebd`. Find the symbol by name first.
- **Decide and report:** for a small open choice take the simplest one and list it under "decisions". If the code contradicts the task, stop that part and report; do not guess.

**Your report, 10 lines at most:** files changed · tests added and their result · neighbouring test files run and result · decisions · contradictions found · for Claude to run.
