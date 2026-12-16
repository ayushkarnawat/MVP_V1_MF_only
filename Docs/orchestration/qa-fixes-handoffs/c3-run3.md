# Handoff c3-run3: bound the grouped-contacts lookups (review finding)

**Worker:** Codex (backend only). **Folder:** `C:\Users\Dell\lanes\unifolio-q-c3`. **Branch:** `batch/q-c3-mf-explore-be` (reuse). Rules as in `c3-run1.md`.
**Task:** in `backend/app/services/contacts/suggestions.py` (the grouped suggestions added in run 1c) the unresolved-ARN lookups run one after another, each with a 3 s timeout, so a user with 10 unresolved ARNs can wait about 30 s; `asyncio.wait_for` can also cancel a coroutine that is using the shared request db session.
- Cap the work: resolve at most 5 unresolved ARNs per request (the rest return `name: null, name_source: null`), and give the whole lookup phase one overall budget of 4 seconds; when the budget is spent the remaining ARNs return null names, never an error.
- Resolve the ARNs concurrently (`asyncio.gather`) but never share the request `db` session across the concurrent tasks: do any db cache read before the gather and any db cache write after it, in the request task.
- Everything else stays: response shape (`ContractCContacts`), the 24-hour cache, ownership checks, and the old `/contacts/suggestions` route untouched.
Tests: `test_grouped_at_most_five_lookups`, `test_grouped_total_budget_returns_null_names_not_error` (patch the lookup to sleep), `test_grouped_lookup_does_not_use_db_session_concurrently` (assert the lookup callable is never handed the session). Existing grouped tests stay green.
**Report:** CODEX REPORT block; list the API tests under "For Claude to run".
