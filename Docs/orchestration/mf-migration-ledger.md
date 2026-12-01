# MF new features: migration ledger (master plan Task M2 step 2)

Lanes write migrations unnumbered (`down_revision = "0054"`, comment `# NUMBERED AT MERGE`). Claude numbers them in merge order at merge into `mf-candidate`, checks each is additive, and fills the number here. Other programs (debt, Explore, AMC pipelines, MF Central) take numbers from this same list.

Head on 1 Dec 2026: **0054** (`0054_auth_request_guard.py`).

| Plan | File (unnumbered) | Lane commit | Number | Tables and columns | Additive check |
|---|---|---|---|---|---|
| P1-c3 | `p1_c3_contacts.py` | `e627f132` (batch/p1-c3-be) | at merge | new `contacts`, `intermediary_registers`, `escalation_directory`; nullable `arn_directory` detail columns; `users.contact_suggestions_dismissed` (JSON, default `[]`) | passed (Claude, 1 Dec: 2 migration tests, new NOT NULL only on new tables) |

Note: each lane edits `backend/tests/test_migrations.py`'s head literal to its own unnumbered revision; Claude rewrites it once at each numbering.
