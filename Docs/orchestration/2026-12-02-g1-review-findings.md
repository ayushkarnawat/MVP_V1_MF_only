# Independent reviews (G1), 2 Dec 2026

Four read-only Sonnet reviews of committed work. No cross-account access, PAN leak or raw-CAS storage found. Static reading (Journal findings 1-2 reproduced). Vault not yet reviewed.

## Freshness and import (fix: Codex-6)
1. High: silent PA-8 match when two detected people share one name makes the statement impossible to import (people_resolution.py:172).
2. High: missing-folio warnings lost after a statement deletion; coverage.py writes last_seen_source "cas" (missing.py:44).
3. Medium: new "Units differ" issue never notifies (health snapshot taken after post_import).
4. Medium: an already missing folio is re-announced on every later statement (view.py:56).
5. Integration: p1-b lacks 0b's newer write_fact history; merge 0b and test an unchanged nominee.

## Journal (fix: Codex-2)
1. High: editor null attributes rejected, edits lost (doc.py:65).
2. High: one missed instalment splits a SIP and raises a false "started" (generators.py:159).
3. High: one fund without disclosure or NAV silences all stock alerts (generators.py:309).
4. Medium: dismissed threshold cards come back on every recrossing (generators.py:345). Owner question.
5. Medium: older statement import duplicates SIP events (generators.py:181).
6. Medium: removing a mention removes an explicit link (notes.py:110).
7. Medium: "largest move this year" fires in early January (generators.py:427). Owner question.
8. Medium: journal models not in models/__init__.py.
Also: link kinds other than member not ownership-checked (Task 8); _href accepts /portfolio/../api; NUL in text.

## Admin modules (fix: Codex-4)
1. Family rebuild recorded as the daily all-households run (results.py:68).
2. Resolving "add" can wipe the units check (quality.py:202).
3. close-stuck-cams-requests from the panel never passes --apply (job_catalog.py:48).
4. Rebuild-all shows ok when households fail (run_analytics_recompute.py:104).
5. Quality CSV silently cut to 100 rows.
6. admin_notes.account_id would block account erasure.
7. Stuck-claim release misreads aware timestamps (results.py:90).
8. Minor: host-stats failure emails every 15 minutes.

## Notifications and tax (fix: Codex-1)
1. SNS certificate host regex also matches an S3 bucket (feedback.py:28); the plan's regex is wrong too.
2. Member merge fails once the member has a notification preference.
3. Queued email still sends after unsubscribe or snooze (outbox.py:72).
4. Equity index funds and ETFs get no tax rule (classes.py:30): owner and CA.
