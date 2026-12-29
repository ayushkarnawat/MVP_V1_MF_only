# Mira: rules for Codex (read after the two standing rule files; these win)

- **Scope:** only the tasks named in your packet. No refactor, no new flag, no extra feature. `frontend/**` is off limits; reading it is fine.
- **Never open** `Docs/orchestration/2026-12-29-mira-accuracy-test/`. It holds the tested questions and is hidden in your folder on purpose. If you see it, stop and say so. Write your own example questions.
- **Shell and git:** no git of any kind and no shell that changes anything outside the files of your task; Claude commits. Run unit and service tests from `backend/` with `-q`. Do not run API (TestClient) or Postgres tests: write them, and list them under "For Claude to run".
- **A new temp folder for every pytest run:** run pytest from `backend/`, in PowerShell, always with `--basetemp=pytest_tmp/$(Get-Random)`. Example: `python -m pytest <file> -q -p no:cacheprovider "--basetemp=pytest_tmp/$(Get-Random)"`. The folder `backend/pytest_tmp` exists and git ignores it. Never reuse a name, and never use `.pytest_tmp`, `C:/tmp` or the default: pytest locks a folder to the account that made it, and Codex uses two accounts. One pytest run at a time in a lane.
- **Tests first:** write the named tests, show that each fails for the stated reason, then implement. Test names in the task are exact. Short forms in the packet (`...`, a comment in place of a body) are yours to write out in full. A test never calls a real website or a real model.
- **An existing test states the old rule?** When your task changes that rule, you may change that test yourself: only the expected value or the sample data, only to what the task or the run note says, and never delete it or make it check less. List each one under "decisions" as `test: old -> new`. Claude checks every one. Stop only when neither says which value is right.
- **Migrations:** the base head is `0104`. Only task A1 makes migrations: `0105` to `0110`, linear, each with a working downgrade. No other task adds one.
- **Contracts:** names, fields and types in the packet's Contracts are fixed; the front end is being built to them at the same time. If one cannot work, report it, do not change it.
- **Shared files** (`crontab.leapswitch`, `docker-compose.yml`, the router, the job catalog): do not edit them unless your task names them. Write the line you need in your report; Claude adds it.
- **Private data:** no question text, amount or name in any log line, error text or `record_degraded` detail.
- **Finding code:** the packet names functions, not line numbers. Search for the name first.
- **Slow file:** `tests/test_migrations.py` needs Postgres and takes about 7 minutes. Do not run it; Claude does.
- **Same answers:** apart from what the task names, no number, order or text in any existing reply may change.
- **Decide and report:** for a small open choice take the simplest one and list it under "decisions". If the code contradicts the task, stop that part only, and finish everything that does not depend on it.
- **Do not come back empty.** BLOCKED is only for a question that stops the whole task. A test that cannot run in your sandbox is not a block: finish the code, check what you can, and list that test under "For Claude to run". If a command needs a permission, ask for it in the app and go on when it is given. These lines win over "report BLOCKED" and "stop" in the other two rule files.

## What 1a built, and how to build on it

- **Pattern of a skill:** read `skills/portfolio.py` first. A skill is a normal function; an `async` service is called with `asyncio.run(...)` inside it. The question route runs skills in a thread.
- **`skills/base.py`:** `scope_for(ctx, q)` checks the people; use `scope.member_ids`. A figure's `owner` is always `scope.member_name`, never `ctx.member_label`: one person's figure must not carry the family's name. A skill about several people gives each figure its own owner.
- **`skills/shared.py`:** `stored_holdings(ctx, scope)`, `missing_lines(ctx, scope, not_counted)` and `line(ctx, TEXTS, key, **slots)`. Use them; do not write a second version.
- **Units:** `pct` is out of a hundred. Most services give fractions (`"0.142"`), so multiply by 100 and prove it in the test. Money is `Decimal`, never `float`.
- **`missing`:** finished sentences in `ctx.language`, from `templates/`. If the page shows a warning beside a number (a young fund, one purchase only, an estimate), the skill says it here too. Nothing found is an empty `figures` with a line in `missing`, never a zero.
- **`money_text.py`:** `rupees`, `percent`, `day`, `show`. The only place where a figure becomes words.
- **Errors:** `MiraError(code, language, text=...)`; the codes are fixed, `text` picks another approved sentence.
- **Words belong to Claude.** Every skill needs `<key>.title` and `<key>.formula`, and every figure key a `figure.<key>`, in `templates/working.py`. Do not write them. `test_every_skill_has_a_title_and_a_formula` will fail for your new skills: that is expected. List in the report the new skill keys and figure keys, with a few plain words for each figure whose meaning is not clear from its name.

**The first line of the report is its title,** exactly as your prompt gives it, with DONE, PARTIAL or BLOCKED at the end: `REPORT <run> | <tasks> | Codex | <folder> | <branch> | DONE`.

**Your report, 10 lines at most (a line may be long; the lists of keys may follow as two extra lines), all of it inside ONE fenced code block** (three backticks) so that the owner can copy it with one click, nothing before or after the block**:** files changed · tests added and their result · neighbouring test files run and result · decisions · contradictions found · for Claude to run.
