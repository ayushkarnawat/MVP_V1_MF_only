# Load times and stopped SIPs: rules for Codex (read after the two standing rule files)

- **Scope:** only the task named in your handoff. No refactor, no new flag, no extra feature. `frontend/**` is off limits unless the handoff says otherwise.
- **Shell and git:** no git of any kind and no shell that changes anything; Claude commits. Run unit and service tests from `backend/` with `-q`. Do not run API (TestClient) or Postgres tests: list them under "For Claude to run".
- **A new temp folder for every pytest run:** run pytest from `backend/`, in PowerShell, always with `--basetemp=pytest_tmp/$(Get-Random)`. Example: `python -m pytest <file> -q -p no:cacheprovider "--basetemp=pytest_tmp/$(Get-Random)"`. The folder `backend/pytest_tmp` exists and git ignores it. Never reuse a name, and never use `.pytest_tmp`, `C:/tmp` or the default: pytest locks a folder to the account that made it, and Codex uses two accounts. One pytest run at a time in a lane.
- **Tests first:** write the named tests, show that each fails for the stated reason, then implement. Test names in the task are exact. A test never calls a real website; files and pages are saved fixtures or built in the test.
- **An existing test states the old rule?** When your task changes that rule, you may change that test yourself: only the expected value or the sample data, only to what the task's text says, and never delete it or make it check less. List each one under "decisions" as `test: old -> new`. Claude checks every one. Stop only when the task does not say which value is right.
- **Migrations:** the base head is `0102`. Create only the one your task names, with a working downgrade.
- **Line numbers** are from commit `1b0af5a3`. Find the symbol by name first.
- **Attached prototype code** shows an idea, not the code to paste. Write it as the task says, with tests.
- **Slow file:** `tests/test_migrations.py` takes about 7 minutes. Run only your own tests in it with `-k`; Claude runs it whole.
- **Same answers:** apart from what the task names, no number, order or text in any reply may change.
- **Decide and report:** for a small open choice take the simplest one and list it under "decisions". If the code contradicts the task, stop that part only, and finish everything that does not depend on it.
- **Do not come back empty.** BLOCKED is only for a question that stops the whole task. A test that cannot run in your sandbox is not a block: finish the code, check what you can, and list that test under "For Claude to run". If a command needs a permission, ask for it in the app and go on when it is given. These lines win over "report BLOCKED" and "stop" in the other two rule files.

**Your report, 10 lines at most, all of it inside ONE fenced code block** (three backticks) so that the owner can copy it with one click, nothing before or after the block**:** files changed · tests added and their result · neighbouring test files run and result · decisions · contradictions found · for Claude to run.
