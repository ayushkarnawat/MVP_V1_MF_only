# Owner's action guide (Ayush), 4 Dec 2026

Do these in order. Tell me after each so I can verify on the VM. Nothing here needs a code change.

## Step 1. Sign in to the admin site (2 minutes)
1. Open https://admin.unifolio.in/ in a normal browser window.
2. Type `ayush.karnawat@unifolio.in`. The green **Send email code** button appears once the address is typed.
3. Open the email "Unifolio admin sign-in code" (check spam). Type the code. Sessions last 30 minutes of inactivity, 8 hours in all.
4. If "We could not send the code" appears: wait a minute and retry; tell me the time so I can read the log.

## Step 2. Publish the Vault consent text (the thing blocking Vault)
Why: users cannot use the Vault until a consent text is published; the app asks them to agree to it before storing or forwarding documents. Publishing makes it the official text with a record of who approved it and when.
1. In the admin, open **Content > Consent texts**.
2. Click the row **vault_storing**. Read the draft. If you want wording changes, edit it now (it is a draft).
3. Click **Record approval**, write a reason such as "Owner approval, staging", and confirm.
4. Click **Publish** and confirm. The row's status changes from draft to published.
5. **vault_forwarding** (the email-forwarding inbox): publish only if you will use forwarding now. It is not usable until an inbound queue is set up, so leaving it as draft is fine.
6. Do not publish anything named `mfcentral_fetch`; it is not part of this release.
Tell me when done; I check the database shows `published`.

## Step 3. Protect the secret copy on your laptop
**What `protect-secrets.ps1` is:** a small script I wrote. The VM's six new secrets are in a plain file on your laptop (`C:\Users\Ayush\unifolio-secrets\ls-redesign-mf-release-secrets-2026-12-04.env`). The most important one, `VAULT_MASTER_KEY`, is what unlocks every Vault document: if it is lost, every stored document and saved PDF password is gone for good; if it leaks together with a database copy, every document can be read. The script makes an **encrypted copy** (`.gpg`, AES-256) protected by a passphrase you choose. Nothing is printed and nothing is deleted.
1. Open PowerShell and run:
```powershell
powershell -ExecutionPolicy Bypass -File C:\Users\Ayush\unifolio-secrets\protect-secrets.ps1
```
2. It asks for a passphrase twice. Choose a long one (a four to five word phrase). **Put the passphrase in your password manager.**
3. Test the copy opens (prints names only, not values):
```powershell
wsl -e bash -c "gpg --decrypt '/mnt/c/Users/Ayush/unifolio-secrets/ls-redesign-mf-release-secrets-2026-12-04.env.gpg' | cut -d= -f1"
```
4. Store the `.gpg` file **somewhere different from the passphrase**: for example the password manager's attachment area, and a second copy on a USB stick kept offline. Keep it so a second named person can also recover it.
5. Turn on **BitLocker**: Start > "Manage BitLocker" > Turn on for C:. Save the recovery key in the password manager, not on the laptop.
6. Only after steps 3 to 5 work: you may delete the plain `.env` copy on the laptop. (You said keep it for now; that is fine, but until then it is the weakest point.)

## Step 4. Decisions only you can make (cyber-security)
Tell me your choice on each and I will build or set it.
1. **Head-of-family hand-over (HIGH).** Today, changing the head of family gives the new head the old head's Vault consent, forwarding inbox, saved PDF passwords, documents, Journal and Contacts. Choose: (a) move everything to the new head and show a clear warning on the confirm screen; (b) hold the old head's Vault/Journal/Contacts until the undo window ends, then move; (c) shred the old head's Vault items and start fresh; plus: must the new head give consent again? My recommendation: (b) plus a fresh consent.
2. **Consent withdrawal and consent-before-reading (MEDIUM).** Users cannot withdraw Vault consent, and a statement's text is read before consent. Recommended: a "withdraw" button that pauses forwarding and offers deletion, and no reading before consent.
3. **Admin IP allowlist (HIGH on staging).** Admin sign-in is email-code only. If I set an allowlist of your office/home addresses, only those can reach the admin API. Give me the addresses (check "what is my IP"); a wrong list locks you out, so I will add a fallback way back in via the VM. Second factor (authenticator app or passkey) is needed before production.
4. **Content-Security-Policy.** Browser rule that limits what scripts can run. The proposal is documented; I will test it on staging in report-only mode first so nothing breaks. Say go.
5. **Smaller items:** 423 "locked" message reveals that an admin address exists (accept or change); held-for-digest emails; "Members:/Dates:" wording in the monthly reminder; whether to stop emailing `FUND_MANAGER_ALERT`/`BENCHMARK_ALERT` on success.

## Step 5. Admin pages worth a look after signing in (tell me what you see)
- **Jobs / job executions:** each wrapped job should show `ok` (host-stats, vault-hourly, notification-outbox, watch-missed-runs).
- **Content > Consent texts:** the two rows.
- **Users:** the Owner (you) with status active.
- **Audit log:** your sign-in appears with your address.
Tell me anything that looks wrong or confusing.

## Step 6. Tomorrow morning (I check, you do nothing)
I confirm the 01:00 IST backup recorded in the admin job list and the bucket, and that no "did not start" emails arrived overnight.
