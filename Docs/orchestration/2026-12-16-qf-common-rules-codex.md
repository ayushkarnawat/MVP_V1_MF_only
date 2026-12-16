# QA fixes program: extra rules for Codex (read after the two standing rule files)

- **Scope:** only the tasks named in your handoff. No refactors, no new flags, nothing from the off-limits list (holdings-history backfill, rankings rebuild, Tax D3 and D4, Vault consent withdrawal).
- **Shell and git:** no git of any kind and no shell that changes anything; Claude commits. You may run unit and service tests with `-q`. Do not run API (TestClient) or Postgres tests: list them under "For Claude to run".
- **Tests first:** write the named tests, show each fails for the stated reason, then implement. Test files go in the matching folder under `backend/tests` (`api`, `core`, `models`; make `unit` only if nothing fits). Test names in the task are exact.
- **Migrations:** the base head is `0097`. Create only the migration your task names, with the number it names (0098 admin_reminders, 0099 stamp-duty rule source, 0100 gold duplicate flag). Register new models where the other models are registered. Provide a working downgrade.
- **Money and percent:** whole-rupee integers on the contracts; percentages rounded to 2 decimals unless the contract says 1.
- **Decide and report:** where the task leaves a small choice, make the simplest reasonable one and list it under "decisions". If the code contradicts the task, stop that task and report; do not guess.
- **Copy:** no new user-facing wording beyond what the task lists.
