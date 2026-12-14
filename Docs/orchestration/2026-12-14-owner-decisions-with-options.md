# Owner decisions, with options (14 Dec 2026)

Answer each with a letter. My recommendation is marked. Nothing here is built until you answer.

## 1. Admin IP allowlist
**What it is.** Today anyone who controls your mailbox (or guesses your address and reads the code) can sign in to admin from anywhere. An allowlist says: the admin site only answers from these internet addresses.
**Risk of doing it.** Home and mobile connections change address. A wrong or outdated list locks you out of admin (not out of the server: I can always reach it by SSH and fix it).
- **A (recommended).** Allowlist your office and home addresses now, plus a "break-glass" step I can run over SSH to open it. Add an authenticator-app second step before production.
- **B.** No allowlist; add the authenticator-app second step first (about 2 days of work), allowlist later.
- **C.** Leave as is until production (not recommended while testers' real PAN and CAS data sits on staging).
**I need:** the public IPs of each place you work (search "what is my IP" there).

## 2. A login wall for staging
**What it is.** Phone sign-in on staging is a "stub": the app returns the six-digit code in the reply, so anyone who finds the site could create an account and read the code. A wall keeps strangers out until real SMS exists.
- **A (recommended).** Only known tester addresses can reach the staging app and API (an allowlist at the proxy). Testers on changing home addresses send me their address when it changes.
- **B.** A shared password page in front of the staging site only. Does not protect the API.
- **C.** Buy and connect a real SMS provider now (needs a provider account and weeks of paperwork in India).
- **D.** Accept the risk and add only a start-up guard that stops the stub reaching production.
**I need:** your pick, and the list of tester IPs for A.

## 3. How Vault consent withdrawal works
**What it is.** A user who accepted "keep my documents in your Vault" has no way to take that back. The law (DPDP Act) expects withdrawal to be as easy as giving consent. Also, a statement's text is read before the consent is given.
- **A (recommended).** A "Withdraw consent" button: email forwarding stops at once, stored documents stay for 30 days with an offer to delete now, then are removed. And no reading of a statement before consent.
- **B.** Withdrawal deletes everything immediately and for ever.
- **C.** Not now; build it before production. (Fine for staging, but needs a lawyer's view before real users.)

## 4. Where "See all" and "Manage" on the Worth noting bar go
**What it is.** The bar shows up to four suggested notes with two links that do nothing yet.
- **"See all"**: **A (recommended)** the Journal timeline view filtered to suggestions; **B** a new page listing every suggestion (more work); **C** hide the link until a destination exists.
- **"Manage"**: **A (recommended)** the existing Profile > Settings > Notifications row "Journal prompts" (switches the prompts on or off); **B** hide it for now.

## 5. Should the bar hide on a first visit
**What it is.** The built version hides the strip the first time you open the Journal.
- **A (recommended).** Show the bar whenever there is a suggestion, including on the first visit.
- **B.** Keep it hidden on the first visit (current).

## 6. Tax: go-ahead for two fixes that do not need the accountant
- **D4, "one bad fund blanks every total".** Today one fund with incomplete history blanks the whole estimate. Fix: block only that fund, keep other totals, label them "partial". **A (recommended) go; B wait.** I need the wording for the "partial" label if you want your own.
- **D3, make the admin Tax-rules page real.** Remove the made-up text, show active and retired versions, add draft and activate. **A (recommended) go; B wait for the accountant.**
Everything else in the tax review waits for the accountant meeting (`2026-12-14-ca-questions-consolidated.md`).

## 7. Other open security questions (full list in `2026-12-14-security-status-and-plan.md`)
- **Login token storage (Q14).** Today the login token sits in browser storage (an XSS bug would steal it). **A (recommended)** move to a cookie with CSRF protection (about 3 days); **B** keep and add the Content-Security-Policy only.
- **Encrypt backups (Q7).** **A (recommended) yes**, with an `age` key you also keep offline.
- **Content-Security-Policy.** **A (recommended)** report-only first, then enforce.
- **Outside penetration test (Q18).** **A** before production; **B** never.
- **Is AWS staging or production still live (decides three of the intern's items)?**
- **Who checks SPF/DKIM/DMARC?** (SES is signing correctly; I checked. Your SPF record does not list Amazon SES, which is fine while DKIM carries DMARC, but the owner of the domain should confirm.)

---

# DECIDED by the owner, 14 Dec 2026 (in chat)

1. **Admin access (decision 1):** stays as is for now (anyone who can read the owner's mailbox, or someone the owner gives access, signs in). Before production: IP allowlist plus break-glass plus authenticator app, all together.
2. **Staging login wall (decision 2):** risk accepted during testing (few testers). Before production a real SMS provider replaces the stub. A tester allowlist can be added later if needed.
3. **Vault consent withdrawal (decision 3):** the owner asked for the best option under the DPDP Act = option A (Withdraw button: forwarding stops at once, documents kept 30 days with an offer to delete now, then removed; no reading of a statement before consent). To be built; a counsel question list is in `2026-12-14-legal-counsel-questions-consolidated.md`.
4. **Tax D4 and D3 (decision 6):** go on both, as a separate small release after the three staging lines. Everything else in the tax review waits for the accountant.
5. **Orchestrator defaults for the minor items (the owner may overrule any):** "See all" opens the Journal timeline filtered to suggestions; "Manage" opens Profile > Settings > Notifications > Journal prompts; the Worth noting bar shows on a first visit too; login token moves to a cookie with CSRF protection before production; Content-Security-Policy report-only first, then enforce; backups encrypted with an `age` key kept offline too; outside penetration test before production.
6. **Scorer V1 retirement:** to be done, last in the order (Explore, Scorer V2, Gold and Real Estate, then retire V1), renumbered after the Gold and Real Estate migrations, with a fresh backup first and the owner's yes at that step.
7. **Disclosure archive bucket:** the orchestrator creates the private bucket `unifolio-staging-disclosures` the same way as the Vault bucket (VM storage profile) and sets `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`, at the Explore deploy. The code uses the generic S3-style settings, so the same code works on AWS S3 at production.
8. **Scorer V2 data:** run the monthly valuation fill for Aug to Nov 2026 (public downloads approved), then score.
