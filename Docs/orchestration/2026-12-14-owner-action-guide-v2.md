# Owner action guide, version 2 (14 Dec 2026)

Replaces `2026-12-04-owner-action-guide.md`. Do the steps in order. Tell me after each one.

## What changed since the 4 Dec guide
- Staging now runs `debt-rc3` (Alembic 0071), which includes the 4 Dec fix release `mf-rc2`. Explore, Scorer, Goals and Real Estate are **not** on staging yet.
- I checked on the server: the 01:00 IST backup ran `ok` on all ten nights from 4 to 13 Dec; your admin sign-in worked on the server on 4 Dec and 10 Dec; both consent texts are still **drafts**.
- The blank page after the code could not be reproduced: I ran the real admin page in a real browser with the real server data and the real permission list, and it showed the Today page correctly. The fix release `mf-rc3` makes any failure visible on screen (loading text, a visible error with its technical reason, a 20-second time limit). Once it is on staging, a blank page can no longer be blank: it will say what failed.

## Step 1. Sign in to admin (after I tell you `mf-rc3` is deployed)
1. Open https://admin.unifolio.in/ in your normal browser window (not InPrivate, no ad-block for this site), then press **Ctrl+F5** once (hard refresh). Why: before 14 Dec the server let browsers keep an old copy of the page for days; I fixed that, but a copy your browser saved earlier stays until you hard-refresh. If it is still empty after that, also try an InPrivate window.
2. Type `ayush.karnawat@unifolio.in`; the green **Send email code** button appears once an address is typed. Enter the six digits from the email.
3. If anything looks wrong, **press F12, open the Console tab, take a screenshot of the Console and of the page, and send it to me.** If the Network tab is open, filter on `admin` and screenshot that too. This is the one thing I need if the page is still empty.

## Step 2. Publish the Vault consent text
Why: users cannot use the Vault until a consent text is published. Publishing makes it the official text and records who approved it.
1. In the left menu click **Content**. The first tab is **Consent texts**.
2. Click the row **Vault: storing documents** (version 1, status Draft). Read the text on the right. If you want wording changes, change them now (it is a draft).
3. Click **Record approval**, type a reason such as "Owner approval, staging", click **Confirm**.
4. Click **Publish (needs legal OK)**, type a reason, click **Confirm**. The row changes from Draft to Published.
5. The second row, the forwarding consent (receive documents by email): leave it as a draft unless you are switching on email forwarding now.
6. Tell me; I check the database shows "published".
Note: the button is called "needs legal OK". If you want a lawyer to see the text first, publish later; staging users simply cannot use the Vault until then.

## Step 3. What each admin page is for (look, do not change yet)
Your owner account sees these menu items:
| Menu item | What it is for | What to do on first visit |
|---|---|---|
| Today | One page: jobs run today, things needing a person, data freshness, the last 24 hours of job runs | Look. The tile should say jobs today and a count that need attention (a few "attention" rows from the fund-house sites blocking us are known) |
| Jobs & schedules | Every scheduled job, its last run, run-now | Look; do not run anything |
| Stored results | Rebuild saved analytics results | Do not use unless I ask |
| Data pipelines | Start data loads | Do not use unless I ask |
| Imports & data quality | Quality checks on imports | Look |
| Source checks | Whether outside data sources (AMFI, SEBI, fund houses) are answering | Look; tell me any red |
| Rules & settings | Settings and tax rules (the tax-rules part currently shows made-up text: known, see the tax review) | Look only |
| Reference data | Lists the app uses (fund houses, tax classes) | Do not change |
| Feature flags | Switch features on or off per environment | Do not change |
| Users & support | Look up a user, support actions | Do not change; real tester data lives here |
| Privacy requests | Deletion and data requests | Look |
| Email & messages | Email log, suppression list, templates | Look; tell me if the log shows failures |
| System | Server health, versions | Look; note the version should read the release tag |
| Content | Consent texts, tutorial videos, email templates | **Step 2** |
| Admins & audit | The admin list and the audit log of every change | Check your own sign-in appears |
Rule: every change asks for a reason and is written to the audit log.

## Step 4. Protect the secret copy (what each part is)
- **`protect-secrets.ps1`** is a small script I wrote. On your laptop there is a plain text file with the VM's six new secrets (`C:\Users\Ayush\unifolio-secrets\ls-redesign-mf-release-secrets-2026-12-04.env`). The most important is the **Vault master key**: it unlocks every Vault document and saved PDF password. If it is lost, the documents are gone for ever; if it leaks together with a copy of the database, they can all be read. The script makes an **encrypted copy** (`.gpg`, AES-256) locked by a passphrase you choose. It prints nothing secret and deletes nothing. The encrypted copy does not exist yet (I checked the folder).
- **What to do:**
  1. Open PowerShell and run:
```powershell
powershell -ExecutionPolicy Bypass -File C:\Users\Ayush\unifolio-secrets\protect-secrets.ps1
```
  2. It asks for a passphrase twice: choose a long phrase of four or five words. **Put the passphrase in your password manager.**
  3. Test it opens (prints only the names, not the values):
```powershell
wsl -e bash -c "gpg --decrypt '/mnt/c/Users/Ayush/unifolio-secrets/ls-redesign-mf-release-secrets-2026-12-04.env.gpg' | cut -d= -f1"
```
  4. Store the `.gpg` file **somewhere different from the passphrase**: a password manager attachment and a USB stick kept offline. A second named person should be able to recover it (a lost laptop must not lose every document).
- **BitLocker** is Windows full-disk encryption: if the laptop is lost or stolen, nobody can read the disk without the key. Right now the file with the secrets sits on that disk. I cannot read its status from here (it needs administrator rights), so check yourself: Start, type "Manage BitLocker", open it. If C: says "BitLocker on", you are done. If it says off, click "Turn on BitLocker", choose to save the recovery key to a **file or print it, then put it in the password manager** (not on this laptop), and let it encrypt (it can take an hour; you can keep working). If the option is missing or greyed out, this laptop is managed by an organisation: ask whoever manages it.
- Only after step 3 works and BitLocker is on: you may delete the plain `.env` copy from the laptop.

## Step 5. Decisions only you can make
Tell me your choice; I build it. The full table is in `2026-12-14-security-status-and-plan.md`.
1. **Admin allowlist (HIGH on staging):** give me your office and home public IP addresses (search "what is my IP" on each network). With an allowlist only those addresses can reach the admin API. I add a fallback way in via the server so you cannot lock yourself out. Second factor (authenticator app) comes before production.
2. **Staging login wall:** phone sign-in uses a "stub" on staging (the code is returned in the reply), which means anyone who finds the site could sign up. Choose: an IP allowlist or a password wall in front of staging until real phone OTP exists.
3. **Vault consent withdrawal (Q10):** recommended: a "withdraw" button that pauses email forwarding and offers deletion; and no reading of a statement before the consent is given.
4. **Content-Security-Policy:** I add it in report-only mode first so nothing breaks; say go.
5. **Intern's plan questions** (still open): Q1 phases to commit to, Q5 pypdf upgrade timing, Q6 production secrets location, Q7 encrypt backups (recommended yes), Q8 SES key scope, Q11/Q12 DPDP items and who owns the breach plan, Q14 login token storage (recommended: cookie), Q18 outside penetration test, Q22 any page public without login.
6. **Head-of-family hand-over:** already decided (hold until the undo window ends, then move, then ask the new head again). I build it.
7. **Tax:** see `2026-12-14-tax-engine-review.md`; book one meeting with a chartered accountant using its six questions.
8. **Journal "Worth noting" bar:** two owner answers needed for the links on it: where "See all" goes (suggestion: the Timeline view) and where "Manage" goes (suggestion: the "Journal prompts" notification setting). Also confirm the strip should hide the frame's "Data as on" bar as in the mock-up, or keep it.

## Step 6. Still to verify, and who does it
| Item | Status |
|---|---|
| 01:00 backups | Verified: ok on all ten nights |
| Admin page after the code | Hardened in `mf-rc3`; needs your sign-in screenshot if still empty |
| Consent published | Waiting for you (step 2) |
| Journal editor tests | Need a machine with the `@tiptap` library; being run |
| A real Vault upload (MF-07) and the other MF checks | After consent is published; the intern's QA round |
| `ls-staging.unifolio.in` sign-in and holdings | Not checked; I will check with the deploy |
| Six items in the intern's report not yet built | See the security plan |
