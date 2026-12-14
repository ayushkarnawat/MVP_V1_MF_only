# MF new-features release on staging: full report (4 Dec 2026)

For: the intern (QA and the next build: Debt Explorer and Scorer). From: Ayush. Read this first, then `2026-11-19-combined-qa-checklist.md` (MF section, MF-01 to MF-15).

## 1. Where everything lives (so nothing is confusing)
Everything runs on **one LeapSwitch virtual machine** (`45.64.107.180`, name `unifolio-staging-1`). It runs four containers: Postgres, backend (the API), worker (background jobs) and Caddy (web server). There is **no AWS app server**. AWS is used for one thing only: Route 53 holds the DNS records for `unifolio.in`. Files for the Vault are stored in a LeapSwitch object-storage bucket (`unifolio-staging-vault`).

| Address | What it is |
|---|---|
| `https://ls-redesign.unifolio.in` | The app testers use (this is the one to test) |
| `https://ls-staging-api.unifolio.in` | Its API |
| `https://admin.unifolio.in` | The new admin site (staff only, email-code sign-in) |
| `ls-staging.unifolio.in` | The older front door to the same VM; not tested this round |

## 2. What was released
Tag `mf-rc` (first release, 35da28c8) and then the fix release **`mf-rc2` (0408153f)**. Database version (Alembic) **0069**; the fix release changed no tables. The release holds MF-01 to MF-13: Vault (documents), Contacts, Journal, Reminders, Freshness and folio health, Tax Information, head-of-family change, notifications, the admin site and others (see the QA checklist for each).

## 3. How the staging happened, in order
1. DNS record `admin.unifolio.in` created (same address as ls-redesign). Private Vault bucket created, put/get/delete tested with the app's credentials.
2. Safety first: pre-flight checks, full database backup (189 MB, saved in the bucket), old image tagged `before-mf` for rollback.
3. Six new secrets and 11 new settings added to the VM's settings file (never printed anywhere).
4. Build, then a **rehearsal** of the database change on a copy (up, down, up again: all fine), then the real migration to 0069.
5. Deploy of the new code, then the admin site build; one-off data scripts (source layer, TDS check, recompute) ran with zero failures.
6. New crontab installed (33 job lines), including the new watcher job that emails if a job did not start.
7. First admin Owner created (`ayush.karnawat@unifolio.in`).

## 4. Problems found and what we did
| # | Problem | Cause | Fix | Status |
|---|---|---|---|---|
| 1 | Six Postgres-only tests failed during rehearsal | Five: test tables built without the `security_account` notification row (a migration inserts it in real life). One: a test expected the second head-change to wait; the code now refuses at once with "A statement is being saved" (safe) | Tests seed the row; lock test now asserts the fast refusal | Fixed, green |
| 2 | "Unifolio job did not start" emails (host-stats, vault-hourly, vault-inbox-worker) | (a) Install timing: the watcher counted slots from before the crontab existed. (b) **Real bug:** `record-wrap.sh` had no executable bit, so cron got "Permission denied" (this would also have skipped the 01:00 backup). (c) **Real bug:** `host-stats.sh` used `docker compose exec`, which skips the container start-up step and falls back to SQLite, so it failed every 15 min | Wrapper marked executable; `host-stats` uses `run --rm -T` (Postgres). Hotfixed on the VM first, then committed | Fixed; `host-stats` now records ok |
| 3 | Admin sign-in page had no visible "Send code" button | The admin page did not load the colour definitions, so the button was drawn white on white | Colours loaded; added a test | Fixed, checked in a real browser |
| 4 | Admin "Send code" did nothing even when clicked | Page called `/admin/api/email/request`; the real address is `/admin/api/auth/email/request`. It also showed no error on failure | Paths corrected; a visible message "We could not send the code..." now appears | Fixed, tests updated |
| 5 | Consent text could not be published | The start-up code that creates the two consent drafts skipped an admin still in "invited" status | Now also accepts "invited"; two drafts are present | Fixed |
| 6 | Four route groups (Contacts, folio health, Freshness, Reminders) returned 404 | Routers were written but never mounted in `main.py` | Mounted; they now ask for login (401) instead of 404 | Fixed |
| 7 | Journal and Tax pages | Journal screens expected data shapes the API did not send; `/profile/tax` still showed a "Coming soon" page | Adapter and wire-shape tests; Tax Information route wired in; three stale tests updated | Fixed |
| 8 | Vault could silently store files on the container's disk (wiped at every deploy) | No check outside development | App now refuses to start unless storage is `s3` | Fixed |
| 9 | The public web server container received every app secret | `env_file: .env` on the proxy | Only the three domain names are passed now | Fixed |
| 10 | No security headers, no upload size limit | Not configured | HSTS, no-sniff, frame-deny, referrer policy added; upload limit at the proxy | Fixed (Content-Security-Policy still to do, see section 7) |
| 11 | `deploy.sh` could record the new image as `:previous`, making rollback a no-op | Hand-built image before the script | Script reads the running container's image; rollback refuses a no-op | Fixed |
| 12 | The Vault test used a fixed 2026-12-03 date | Date rot | Relative clock | Fixed |
| 13 | Deploy script stopped for low disk (9 GB free, needs 10) | Docker build cache | Cleared the regenerable cache, re-ran without `--force` | Resolved |
Also fixed from the review: alert emails on successful runs, one watcher summary per run instead of one email per job, and an admin error screen instead of a blank page. Standing lessons 10 to 19 in `deploy-guide-standing-lessons.md` record each so they are not repeated.

## 5. What is on staging now (verified 4 Dec, about 13:30 IST)
| Check | Result |
|---|---|
| Code | `mf-rc2` = 0408153f, recorded by the deploy; database 0069 (head) |
| Containers | backend, worker, caddy up; Postgres healthy 3 weeks; no "Refusing to start" |
| Web addresses | ls-redesign, API and admin all 200; Caddy configuration reports "Valid configuration" |
| Security headers | present on all three hosts (HSTS, no-sniff, frame-deny, referrer policy) |
| Admin sign-in page | renders; button is grey while the box is empty and **turns green when an address is typed** (checked in a real browser) |
| Admin API | a cross-origin request is refused (403) |
| Consent | two drafts seeded (`vault_storing`, `vault_forwarding`); **not yet published** |
| Routers | Contacts, Freshness, Reminders ask for login (401), no more 404 |
| Jobs | in the last 3 hours: notification-outbox 27 ok, vault-inbox-worker 117 ok, watch-missed-runs 9 ok, host-stats ok after the fix; the earlier "missed" and "failed" lines are the pre-fix period |
| Backup | taken before this deploy, exit 0 |
| Rollback | old images tagged `before-mf`; crontab copies saved on the VM |

**Not yet verified (honest list):**
- The emailed admin code arriving and completing sign-in (owner does this, section 2 of the owner's guide).
- The 01:00 backup record on 5 Dec (checked tomorrow morning).
- The Journal editor tests: the test machine lacks the `@tiptap` editor library; run them where it is installed.
- A real Vault upload through the app (MF-07) and the other MF-xx checks: that is your QA round.
- `ls-staging.unifolio.in` sign-in and holdings.

## 6. What you (the intern) do
1. Wait for the owner to say the Vault consent is published.
2. Build Debt Explorer and Scorer on their own branches (do not touch `mf-rc2`/`mf-fix`).
3. When those are also on staging, run the QA checklist **once**: MF-01 to MF-15 plus the Debt Explorer and Scorer sections. Use a fresh test account; never use real people's data.
4. Write each failure with the screen, what you did, what you expected, what happened.
5. Never paste any secret, token or password into chat, tickets or screenshots.

## 7. Security summary
Done in this release: per-file Vault encryption checked (each file has its own key, wrapped by a master key; deleting a file destroys its key); every new route checks the logged-in user and household (no cross-account access found); admin cookie is `__Host-`, HttpOnly, Secure, SameSite=Strict with an Origin check; proxy no longer holds app secrets; Vault must use object storage; security headers and upload limit; secrets kept off the VM's logs.

Still open, and owner decisions (not built until decided): what happens to the old head's Vault, Journal and Contacts at a head-of-family change (HIGH); user withdrawal of Vault consent and statement reading before consent (MEDIUM); the admin IP allowlist and a second sign-in factor (HIGH while real people's data is on staging); a Content-Security-Policy; separate keys per purpose; unsubscribe link expiry. Full table: `2026-12-04-secrets-and-security-recommendations.md`.
