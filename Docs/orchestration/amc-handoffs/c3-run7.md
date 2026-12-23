# Handoff c3-run7: The addresses for the Admin page and the Collector, part A

**Worker:** Codex (back end only again). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c3`. **Branch:** `batch/amc-r3-c3b` (new; Claude has switched the folder to it: your extension together with lane 2's back end, head 0102).
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R3-5`. Do not read the rest of the plan or the artifact. Skip the commit step. This handoff wins where the two differ.
**Part A is everything whose service exists today.** Check, save and remove follow in part B, when lane 2 has built them. **You may touch** only `app/api/admin/pipelines.py`, `app/api/admin/collector.py`, `app/services/intake/intakes.py`, `app/main.py` and the tests. `app/services/intake/` is otherwise lane 2's, and `frontend/` and `tools/` are finished.

**The addresses**

| Method and path under `/admin/api/pipelines` | Answer |
|---|---|
| `GET /due?period=` (optional; default `default_period(today)`, India date) | `DueList` |
| `POST /intakes` `{kind, amc_name, period, source}` | `Intake`, 201 when new, 200 when it continues |
| `GET /intakes?period=` | `list[Intake]` (history) |
| `GET /intakes/{id}` | `Intake` |
| `POST /intakes/{id}/files` | `UploadResult` |
| `DELETE /intakes/{id}/files/{sha}` | `Intake` |
| `POST /intakes/{id}/cancel` | `Intake` |
| `GET /collectors`, `POST /collectors` `{name}`, `DELETE /collectors/{id}` | `list[CollectorDevice]`; `{"device": CollectorDevice, "key": "<shown once>"}`, 201; 204 |

Under `/admin/api/collector`: `due`, `intakes` (POST), `intakes/{id}`, `intakes/{id}/files` (POST and DELETE), `intakes/{id}/cancel`. No history, no devices, no remove.

**Decided by Claude, so you need not ask**
1. **The callers exist:** `frontend/src/admin/features/pipelines/panel/panelApi.ts` calls everything except history and the devices, whose callers come later. Read it and `panel/types.ts` for the exact request (how the file, its name and `page_url` are sent) and answer shapes, and match them. If the two disagree with the table, the front end wins; say so in the report.
2. **Rights:** the page's addresses use `require_admin("pipelines.run")`; the Collector's use `require_collector` and give its `device_id` to `add_file`. The source from the Collector is always `extension`; the page may send `admin_collect` or `admin_drop` only.
3. **`intakes.py`:** `start(db, admin, *, kind, amc_name, period, source) -> tuple[PipelineIntake, bool]`, `get(db, id)`, `cancel(db, admin, intake)`. Start returns the active intake of that house, kind and month if there is one, also when two requests arrive together (the unique index refuses the second: roll back and read). It refuses a house that is not in the registry of that kind or has no reader, a period that is not a month end, one in the future, and one more than 13 months old: 422 `invalid_intake`. Cancel works for an active intake that is not `checking`, removes its stored files, and writes an audit entry like the other admin actions; a second cancel gives the same answer.
4. **Errors** are `{"detail": "<code>"}`: `file_too_large` 413, `file_type_not_allowed` 415, `intake_closed` 409, `check_out_of_date` 409, `storage_unavailable` 503, `worker_unavailable` 503, not found 404 `intake_not_found`. One small function turns `IntakeError` into these for both files.
5. **Size:** a body whose `Content-Length` is over 61 MB is refused before it is read; without that header the reading stops at 60 MB (`add_file` does this). Uploads are streamed; do not read the whole file into memory in the route. Never log a file name together with a person, nor the key.
6. **One import path:** both files call the same functions. The routes are thin: no query and no rule in them.
7. **`main.py`:** include both routers with the others, and check that the size limits and middleware that already exist there let a 60 MB upload through on these addresses only.
8. **TestClient tests** (`tests/api/admin/test_pipeline_routes.py`, `test_collector_routes.py`, and the two wiring tests) are written but not run by you: they stall in your sandbox. Test `intakes.py` in `tests/services/intake/test_intakes.py` and run that. In the route tests replace the storage by a temporary folder, as `test_files.py` does.

**Neighbouring tests to run:** `tests/services/intake`.
**Most important to get right:** every address refuses a person without `pipelines.run`, and a Collector key opens nothing outside `/admin/api/collector`.
