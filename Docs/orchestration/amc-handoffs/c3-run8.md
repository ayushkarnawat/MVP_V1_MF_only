# Handoff c3-run8: Check, save and remove addresses

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c3`. **Branch:** `batch/amc-r3-c3b`. Your part A is reviewed and committed without changes; lane 2's `app/services/intake/run.py` is merged in.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R3-5`: this is part B. Skip the commit step. This handoff wins where they differ.
**You may change:** `app/api/admin/pipelines.py`, `app/api/admin/collector.py`, `app/services/intake/due.py` (point 5 only) and tests. `run.py` is used as it is.

1. **Admin:** `POST /intakes/{id}/check` and `/save` call `run.queue_action(db, admin, id, 'check' | 'save')` and answer the fresh `Intake` with 202. `POST /intakes/{id}/remove` with `{"reason": str}` calls `run.remove` and answers the fresh `Intake` with 200. The reason is trimmed, 1 to 500 characters; anything else is 422 before the service is called.
2. **Collector:** the same `check` and `save` with the key's own admin. **No remove address there**, and a test that says so.
3. **Errors:** `intake_http_error` knows only the codes of part A, so a new code would become a 500. Add `permission_denied` 403, `reason_required` 422, `invalid_action` 422. An unknown code must answer 500 with the detail `intake_error`, never raise `KeyError`. Add a test that reads every `IntakeError('...')` in `app/services/intake/` and requires each code in the map.
4. `queue_action` commits and `db` may hold an older copy: read the intake again before you answer (`intakes.get` does). `worker_unavailable` answers 503 and the intake has its earlier status again.
5. **Due list with a stopped check:** only `to_contract` calls `run_state`. An intake whose worker died stays `checking` and still blocks a new start for that house until someone opens it. In `intakes.start`, when the existing row is `checking`, answer it through `to_contract` as today and prove with a test that the answer is `open` with `error: check_stopped`. If the due list itself shows a wrong status in that case, correct it in `due.py` without one query per house.
6. **Two people at once:** save while a check runs is 409 `check_out_of_date`; check twice queues one job; save after another admin saved is 409 `intake_closed`.
7. **Whole path in one test**, with the worker replaced by a direct call of `run_check` and `run_save`: start, two files, check, get, save, history, remove, history. Small synthetic workbooks from the existing test helpers; no real fund-house file.

**Tests with TestClient hang in your sandbox:** write them, do not run them, list them for Claude. Test the service parts directly and run those, and all of `tests/services/intake`.
**Not yours:** `app/services/analytics/`, `app/services/admin/`, `scripts/`, `frontend/`, `tools/`.
**Report:** at most 10 lines inside ONE fenced code block, nothing before or after.
**Most important to get right:** nothing is saved without a check of exactly these files, and the Collector can never remove anything.
