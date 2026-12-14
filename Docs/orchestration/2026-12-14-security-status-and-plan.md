# Security status and plan (14 Dec 2026)

Sources: the 4 Dec review (`2026-12-04-secrets-and-security-recommendations.md`, findings 1 to 10), the intern's research plan (`2026-12-14-security-hardening-research-plan.html`, 30 findings F1 to F30, three tabs), an independent Opus check of the intern's file against the real code (tag `debt-rc3`, which is what staging runs), and what was checked live on the server on 14 Dec.

## 1. How much is finished
Of the 10 findings from 4 Dec: **5 are done and verified in code** (headers, proxy no longer receives secrets, Vault refuses local disk, upload size limit at the proxy, the two Vault safety checks), **3 are open code work** (key versions and reused secrets, plus two low items), **2 wait for an owner decision** (head-of-family hand-over, Vault consent withdrawal). The owner actions (admin IP allowlist, encrypted key copy, BitLocker) are **not done**: no record shows them done, and the encrypted copy file does not exist yet.

Nothing from the intern's 30 items has been built yet. It is a plan, not work done.

## 2. Is the intern's file worth it? Yes, with edits
The Opus check verified 13 of the findings against the real code and **all 13 are true** (F1, F3, F4, F5, F7, F10, F11, F13, F17, F21, F23, F27). It is careful about what it did not check and it merges our earlier findings. Corrections:
- It says it checked a tag `gre-rc` (11 Dec) that **is not in the repository**; its line numbers are close but not exact (CORS is at `main.py:216-221`, not 240-243). Ask the intern which commit was used and push it, or re-measure before building.
- F18, F25, F26 are about AWS (RDS, CloudTrail). Staging is LeapSwitch. Drop them, or keep them only if AWS staging/production is still live (ask the owner).
- F2 and F30 repeat the 4 Dec items. F29 (virus scanning) is low value. F24 is about data accuracy, not security. The Dark Factory and post-quantum sections are process and research, not risks in this app (post-quantum: only "pin Caddy and check hybrid TLS" is cheap now).
- **Missing from the file** (verified in code or config): (1) `/docs` and `/openapi.json` are public and list about 413 routes including admin ones (`main.py:213`, one-line fix); (2) no restore drill is recorded; (3) no check of email spoofing (SPF/DKIM/DMARC); (4) Docker logs have no size limit (disk fill) and CERT-In asks for 180 days of logs; (5) SSH hardening and disk encryption of the VM; (6) no test that dev-only routes stay off in staging and production.
- **Already fine** (no work): the admin API is blocked on the main API host (admin origin check); no unmasked email/phone/PAN found in logs; no `dangerouslySetInnerHTML` in the app.

## 3. Live evidence from today
The server log shows a real internet scanner trying a Vite dev-server file-read exploit against `https://admin.unifolio.in/admin/@id/__vite-browser-external...`. It got 404 and is not exploitable here (that host serves only static files; no Vite process runs). It proves staging is already being probed, so the open items below are not theoretical.

## 4. Status table (all items)
| Item | Status |
|---|---|
| Head-of-family hand-over (4Dec-1, F6) | **Owner decided**: hold the old head's Vault/Journal/Contacts until the undo window ends, then move, then ask the new head for consent again. **Open code work.** |
| Admin allowlist and second factor (4Dec-2, F1) | **Open owner action** (give the IPs) and **open code work** (TOTP before production). Today admin sign-in is an email code only; allowlist is empty. |
| Security headers (4Dec-3) | Done, verified. **CSP: open code work** (F7), test in report-only first. |
| Proxy gets no app secrets (4Dec-4) | Done, verified. |
| Vault consent withdrawal, reading before consent (4Dec-5, F9) | **Open owner decision** (Q10). |
| Vault refuses local disk (4Dec-6); upload limit (4Dec-7) | Done, verified. |
| Key versions, reused secrets (4Dec-8, F12) | Open code work. |
| 4Dec-9, 4Dec-10, F30 | Open, low. |
| Encrypted two-person key copy, BitLocker, delete plain laptop copy (F2) | **Open owner action.** |
| pypdf upgrade (F3), CORS tighten (F10), CI scans (F11), non-root container and Chromium (F13), age-encrypted backups (F17), worker token on `/recompute` (F27), public API docs off, log limits, pinned Caddy | Open code work. |
| Login token in browser storage, 30-day session (F4) | Open code work; Q14 not answered. |
| Phone OTP code returned in the reply in "stub" mode (F5) | **Live risk now on staging.** Startup guard = code; a login wall or IP allowlist on staging = owner decision. |
| Shared rate limiter (F8), SES key scope (F20), VM facts (F21) | Code / owner checks. |
| Breach plan, privacy policy placeholders, data export, DPDP (F22, F23) | **Needs a lawyer** and a named owner. |
| Outside penetration test | Needs an outside party. |

## 5. Recommended order
**Before the next three staging releases (about 2 to 3 days):**
- Owner, half a day, no code: the admin allowlist IPs, the encrypted key copy plus BitLocker, a login wall or IP allowlist on staging while phone OTP stays stub, the SES key scope.
- Codex, about 1.5 days: pypdf upgrade and rerun the import gate; public API docs off; CORS tightened; stub-OTP startup guard; worker token on `/recompute`; encrypted backups; compose log limits; pinned Caddy.
- About half a day: Caddy changes and a Content-Security-Policy in report-only mode.

**Before real users (about 6 to 8 days):** cookie login with CSRF (about 3 days), shared rate limiter and SMS cap, non-root container with Chromium moved out, PDF parsing in a limited child process, security event log, cross-user access test sweep, CI security scans, a tested restore drill, SSH and disk checks.

**Before production:** admin TOTP (about 2 days), PAN key rotation (1.5 days), CSP enforced, privacy policy / data export / consent withdrawal (counsel), breach runbook with a named owner, secrets in a managed store or `sops`/`age`, SPF/DKIM/DMARC, an outside penetration test. The "dark factory" scenario lane (about 5 days) is optional and can run in parallel.

## 6. Owner answers already in the intern's file
Answered: staging gets production-level care (Q2); phone OTP stays stub on staging (Q3); head-of-family: hold, move, then re-consent (Q9); email OTP through SES, phone later (Q13); an active ZAP scan on a local synthetic copy only (Q17).
Still open: Q1 (which phases to commit to), Q4 (admin allowlist, second factor, the IPs), Q5 (pypdf timing), Q6 (where production secrets live), Q7 (encrypt backups), Q8 (SES key scope), Q10 (Vault consent withdrawal), Q11 (DPDP items first), Q12 (breach runbook owner), Q14 (login token storage), Q15 and Q16 (post-quantum, TLS key), Q18 (outside pen test), Q19 to Q21 (dark factory), Q22 (any pages public without login), Q23 (what to protect, data watcher strictness).
New questions: has the encrypted key backup been done (no)? Who checks SPF/DKIM/DMARC? Is AWS staging or production still live (decides F18, F25, F26)?
