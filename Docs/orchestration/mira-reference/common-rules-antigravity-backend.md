# Mira: rules for Antigravity when it builds the back end

Codex may run at most three chats, so Antigravity takes back-end tasks that nothing else waits for. The rules are those of `common-rules-codex.md` in this folder. Read it first: scope, contracts, private data, skills, units, words, "what 1a built". Where the two differ, this file wins.

- **File tools only.** No shell, no pytest, no pip, no git. Claude runs every test and commits. So read before you write: open every function you call, and copy its name, parameters and return type from the code, never from memory. Before you report, go through each new file once more, line by line, for imports, names and types.
- **Folder:** you may create and change files under `backend/` and `deploy/leapswitch/mira/` only. `frontend/**` is for reading.
- **Only new files,** plus the ones your packet names. Codex and Claude work on `resolve.py`, `understand.py`, `advice_rules.py`, `patterns*.py`, `verify.py`, `redact.py`, `guards.py`, `compose.py`, `skills/*` and `jobs/*` at the same time. Call them, do not change them.
- **Routes** are found by themselves: a file in `app/api/mira/` with a `router = APIRouter(route_class=MiraRoute)`, as in `sheets.py`. Sheets too: `@sheet('<name>')`, see `services/mira/__init__.py` and `outgoings.py` if it is there.
- **Every route** depends on `consented_user`. Everything a person names (id, fund, member, document, turn) is looked up with that user's id; anything else is `MiraError('not_found')`, with no hint that it exists. A child's holdings are never shown.
- **No website call, no model call, no commit in a read.** Use stored prices and stored documents.
- **Money** is `Decimal`, words of figures come from `money_text.py`. Sentences come from `templates/` through `line(...)`. **Never write a sentence for the person in your code.** If one is missing, use a key that says what it is, and list key, meaning and slots in the report. Claude writes it.
- **Tests:** the names in the packet are exact. Write each body in full, with a made-up family that has data. A test must fail if the thing it names is broken; "no error" is not a test. Look at `tests/services/mira/` for the fixtures, and at `tests/api/mira/test_status_api.py` for a route test (it signs in through `dependency_overrides`).
- **SQLite here, Postgres on the server.** No SQL that only one of them knows.
- **Never open** `Docs/orchestration/2026-12-29-mira-accuracy-test/` or `C:\Users\Dell\mira-exam`.

**Report:** at most 12 lines, all inside ONE fenced code block, first line the title from your prompt. Then: files created and changed, tests written, missing words (key, meaning, slots), decisions, contradictions, what is left out and why, what Claude must run.
