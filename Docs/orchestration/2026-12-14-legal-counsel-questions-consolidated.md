# Questions for legal counsel, consolidated 14 Dec 2026

For one meeting (or a short series) with a lawyer. This is not legal advice and does not state what the law says: every legal point below is a question, and "our reading" means an unverified reading by non-lawyers that counsel should confirm or correct. Tax-rule questions for the chartered accountant are in `2026-12-14-ca-questions-consolidated.md` and are not repeated here.

**Context for counsel.** Unifolio is a brand of Keystone Wealthtech LLP (LLPIN and registered office still placeholders). It is a free-core mutual fund portfolio tracker for Indian families: users upload their CAMS/KFintech Consolidated Account Statement (CAS); the app stores PANs (encrypted), the transaction ledger and analytics. Newer features: a document Vault with email forwarding of statements, a Journal, a Contacts directory, Explore (fund research pages with a 7-part score, ranks and a "fit with my portfolio" card), Gold and Real Estate tracking, an admin site for staff, and a planned MF Central integration through a partner's ARN. It is pre-production: a staging site (`ls-redesign.unifolio.in`, LeapSwitch/CloudPe VM in India, Vault storage on LeapSwitch, email through Amazon SES Mumbai) is used by a small group of real testers with their real PAN and CAS data.

**How each item reads.** Q = the question to ask. Why = where it comes from in the repo. Today = what the app does now (code at tags `mf-rc5`, `explore-rc2`, `sv2-rc2`, `gre-rc2`). Options. Default = the draft position we will keep until counsel answers. Urgency: **NOW** (staging testers already hold real data, so before more testers or before the feature reaches them), **PROD** (before production / commercial launch), **LATER**.

---

## Priority summary (one page)

**Top five, NOW**
1. **A1. Testers are giving real PAN and CAS data under placeholder legal texts.** The Privacy Policy, Terms and PAN disclaimer served in the app are one-line placeholders (`privacy-placeholder-2026-10-01` etc.), and consent records point at them. What is the minimum we must put in place for the existing testers (tester notice or agreement, interim privacy notice, re-consent)?
2. **F1/F2. Breach readiness while real data sits on staging.** No written breach procedure, no named owner, no CERT-In point of contact, logs not kept 180 days. The owner has accepted two known risks on staging (admin sign-in by email code only, no IP allowlist; phone OTP in "stub" mode returns the code). Which reporting duties (CERT-In 6 hours, DPDP Board and users) apply today, to whom, and what must exist before the next tester?
3. **I1/I2/D2. Vault consent text, withdrawal, reading before consent, and the head-of-family hand-over.** The Vault consent texts are drafts flagged "needs legal OK" in the admin workflow; there is no way to withdraw Vault consent; statement text (PAN, name) is read before consent; a head-of-family change hands the old head's Vault, Journal and Contacts to the new head. The owner chose designs (withdraw = option A; hold, move, re-consent) that need counsel's view.
4. **J1/J2/J3. The SEBI line for scores, ranks, "fit" and What-If.** Scorer V2 (band words Excellent to Weak), Explore ranks and "highest score in category" lists, the portfolio-fit card, and What-If scenarios. Ranks are switched off until counsel; scores are about to reach staging. Is any of this "investment advice" or "research" needing SEBI registration, and what wording and disclaimers keep it on the "information" side?
5. **J6. MF Central: the CAS agreement's "shall not store" clause and the partner ARN.** The agreement (with a partner's individual ARN 371400, Keystone as technology partner) says received data must not be stored after the deliverable; a portfolio tracker stores a ledger, and the owner also wants to keep bank, nominee and KYC fields. Our T&C draft says Unifolio is "not a mutual fund distributor". Redline and positioning needed before any production pilot.

**Next, also before production (PROD):** final T&C and Privacy Policy (A2 to A6); consent mechanics ("by continuing" vs tick box, B1); data-principal rights and the 30-day request clock (C1 to C5); retention schedule including consent records kept forever and backups (E1 to E5); processor agreements with LeapSwitch, AWS, Google and the future SMS provider (G1 to G4); staff access rules (H1 to H3); third-party data and scraping terms (K1 to K9, especially AMFI "non-commercial", Yahoo Finance, screener.in, NSE, niftyindices); children's data (D4); marketing consent under TRAI (M1, M2).

**LATER:** paid-feature and consumer-law terms (O1 to O3), GA4 analytics (M3), Mira AI assistant (J8), trademark filing (N1, can start now cheaply), open-source notices (N4), crowd-sourced property rates (L4).

---

## A. Entity, legal documents and the tester phase

**A1. What do we owe the current staging testers? (NOW)**
- Q: Testers sign up and upload real CAS files (PAN, holdings, family members) on staging. The served Privacy Policy and Terms are placeholders ("This document is being finalised with our lawyers..."). Is consent given against a placeholder valid for DPDP and IT Act (SPDI Rules) purposes? What is the minimum we need now: a short tester agreement, an interim privacy notice, written consent by email, or pausing new testers?
- Why: `backend/app/services/legal/registry.py` (versions `tos-placeholder-2026-10-01`, `privacy-placeholder-2026-10-01`, `pan-disclaimer-placeholder-2026-10-05`); `2026-10-16-security-and-dpdp-compliance-audit.md` section 10; `2026-12-14-security-status-and-plan.md` ("staging gets production-level care", Q2).
- Today: placeholders served; append-only consent records store the placeholder version and hash; replacing a text bumps the version and re-asks every user automatically.
- Options: (a) interim notice plus tester agreement now, full texts before production; (b) wire the existing drafts in now with counsel's quick edits; (c) pause new testers until final texts.
- Default: (a). We do not add testers beyond the current group until counsel answers.

**A2. Review and finalise the Terms and the Privacy Policy (PROD)**
- Q: Please review `terms-and-conditions-draft.md` and `privacy-policy-draft.md` (and the longer `*-website.md` versions). Are the layered "short version" plus full text, the arbitration clause (sole arbitrator, seat `[CITY]`, consumer and DPDP rights carved out), the liability cap (suggested ₹1,000), force majeure, survival, feedback licence and beta-features clauses acceptable?
- Why: `Docs/orchestration/legal-scripts-review-notes.md` (written 1 Oct for the lawyer).
- Today: drafts only, written 1 Oct 2026. **They are out of date**: they say hosting is AWS Mumbai with KMS keys (staging now runs on LeapSwitch/CloudPe with keys in an environment file), they quote the old 45/30/25 score weighting (Scorer V2 uses seven weights), and they do not cover the Vault, email forwarding, Journal, Contacts, Explore fit, Gold and Real Estate, MF Central, admin staff access or the 30-day deletion grace (the notes say 5 days; the code says 30).
- Default: we update the facts in both drafts before the meeting (list in "Documents to take"), counsel reviews the legal frame.

**A3. Entity details and who signs (PROD)**
- Q: The documents name Keystone Wealthtech LLP as the data fiduciary and service provider. Is the LLP the right contracting party for users, for MF Central (whose agreement is in an individual ARN holder's name) and for vendors? What has to be on the documents (LLPIN, registered office, designated partner)?
- Why: `legal-scripts-review-notes.md` "Business decisions"; `2026-11-24-mfcentral-meeting-questions.md`.
- Default: LLP is the party everywhere; placeholders filled before production.

**A4. Grievance Officer and contact commitments (PROD)**
- Q: Who must be named as Grievance Officer (and is a separate DPDP contact person needed)? Are 48-hour acknowledgement and 30-day resolution right? Does the IT Act Intermediary Rules grievance regime apply to us at all?
- Why: placeholders in both drafts; admin site has a `privacy_requests` register with a configurable due period (`privacy.due_days`, default 30) in `backend/app/services/admin/privacy.py`.
- Default: a named partner as Grievance Officer, `privacy@` address, 48 h / 30 days.

**A5. Language of the notice (PROD)**
- Q: Is "English, other Eighth Schedule languages on request" acceptable at launch?
- Why: `legal-scripts-review-notes.md` gap 6; privacy draft line 200.
- Default: on request.

**A6. Re-consent when a document changes (PROD)**
- Q: Today a new Terms version is enforced by the front end only; the server enforces re-consent only after a head-of-family change. Is front-end enforcement enough, or must data routes refuse service until the user accepts the new version?
- Why: `decisions.md` (Head change "D. Consent on data routes after a head change only"); `DEFERRED_FEATURES.md` "Server-side consent for an ordinary new Terms version".
- Default: front-end gate plus server gate for material changes only.

---

## B. Consent and notice under the DPDP Act and Rules

**B1. Is "By continuing, you agree" valid consent? (PROD)**
- Q: On 1 Oct the owner chose an unticked checkbox; on 7 Oct this was replaced by "By continuing / Get OTP, you agree to our Terms & Conditions and Privacy Policy" (clicking the button is the consent). The upload screen's "privacy policy" link opens the PAN disclaimer. Is that a "clear affirmative action" and a notice that is itemised and separate enough? Should the Privacy Policy be presented as a notice rather than something "agreed to"?
- Why: `decisions.md` 2026-10-01 Q2 and 2026-10-07 "Consent by continuing"; `legal-scripts-review-notes.md` gap 2.
- Options: keep "by continuing"; unticked checkbox; separate notice screen.
- Default: keep "by continuing" for staging; follow counsel for production.

**B2. How many purposes, and which need their own consent? (PROD)**
- Q: The consent system has these purposes: service agreement; account and authentication; portfolio tracking and analytics; CAS and PAN processing; Vault storing; Vault forwarding; Explore portfolio fit; asset tracking (gold and property). Is this split right? Does the Explore fit card (which compares a fund with the user's own stored holdings and shares nothing) need a separate consent at all, or is it within "portfolio tracking and analytics"? The owner chose "both" (separate feature consent plus Privacy Policy wording) for gold and property.
- Why: `backend/app/models/enums.py` `ConsentPurpose`; `backend/app/services/explore/fit.py` `CONSENT_TEXT`; `backend/app/services/assets/consent.py`; `decisions.md` 10 Dec Q15.
- Default: keep separate consents; they are cheap and withdrawable.

**B3. The PAN disclaimer and family members' data (NOW)**
- Q: Every upload shows "I confirm I'm authorised to share this statement, including family members' PANs. Unifolio stores PANs encrypted and only reads your data." Is a user's self-declaration enough for processing other adults' PANs and holdings? Do we need to notify those adults, or obtain their own consent? (See D1.)
- Why: `backend/app/services/legal/documents/pan_disclaimer.md`; `decisions.md` 1 Oct Q3/Q4.
- Default: keep the declaration; add a line in the Privacy Policy on family data; follow counsel on notice.

**B4. Statement reading before consent (NOW)**
- Q: For an uploaded or forwarded statement, the app parses the PDF and extracts PAN and names before the user has given the relevant consent (to match people and show a preview). Is that permissible as part of responding to the user's own request, or must consent come first?
- Why: `2026-12-04-secrets-and-security-recommendations.md` finding 5; owner decision 3 (14 Dec) "no reading of a statement before consent".
- Default: owner's decision stands: no reading before consent (to be built).

**B5. Consent records kept forever, including after account deletion (PROD)**
- Q: Consent records are append-only (database triggers block update and delete) and are never deleted, even after account hard-delete; they hold truncated IP plus a keyed hash, user agent and device id. How long may or must we keep proof of consent after the account is gone, and is keeping it forever acceptable?
- Why: `decisions.md` 1 Oct Q6 ("retention to be set with the lawyer"); `DEFERRED_FEATURES.md` "Consent retention job (awaiting lawyer, Q6)".
- Options: forever; limitation period (please advise which); fixed years then purge.
- Default: keep until counsel gives a period, then build the purge.

**B6. Optional profile fields with a one-line notice (LATER)**
- Q: Planned optional fields (income range, net worth range, occupation, self-declared risk profile) with the notice "Optional. Not used anywhere yet. You can clear it at any time." and no consent record. Is collecting data with no current purpose acceptable under purpose limitation?
- Why: `DEFERRED_FEATURES.md` Profile section, answer F6 A ("The lawyer confirms before launch").
- Default: do not build until there is a purpose.

---

## C. Data-principal rights

**C1. Right of access and the data export (PROD)**
- Q: Access requests are logged in the admin site; an Owner-approved export of the account's data is produced by staff (`user_data.export_bytes`). Is a staff-run export within 30 days enough, or must users have self-service download? What must the export contain (derived analytics, consent trail, audit entries, Vault files)?
- Why: `backend/app/services/admin/privacy.py`; 16 Oct audit "no data-export feature"; `legal-scripts-review-notes.md` gap 4.
- Default: staff-run export on request; no self-service until production feedback.

**C2. Correction (PROD)**
- Q: PAN and name come from the statement and are never editable by the user (decided 1 Oct, Q10), except where the statement has no PAN. Does the right to correction require an edit path, or is "re-upload a correct statement / ask support" enough?
- Why: `decisions.md` 1 Oct Q10, QC.
- Default: correction through support and re-upload.

**C3. Erasure, the 30-day grace and what survives (PROD)**
- Q: Account deletion has a 30-day grace (reactivation possible), then a hard delete across user tables. Survivors: consent records (B5), an anonymous deletion survey, database backups until they expire, and statement-dated NAV rows for CAS-only funds (no user id, but the dates are one user's transaction dates). Are the grace period and these survivors acceptable, and what must the notice say?
- Why: `backend/app/services/auth/account_deletion.py` (`DELETION_GRACE_PERIOD = 30 days`); `decisions.md` 1 Oct "Privacy note on statement prices (review L4)"; Vault ADR "copies in system backups expire with the backups".
- Default: keep; disclose backups and the anonymous survey.

**C4. Withdrawal of consent short of deleting the account (NOW for Vault, PROD otherwise)**
- Q: Today consent can be withdrawn only by deleting the account, except gold/property (withdrawal erases asset data) and the Explore fit card (withdrawal locks the card). The owner chose for the Vault: a Withdraw button; forwarding stops at once; documents kept 30 days with an offer to delete now, then removed. Is keeping documents 30 days after withdrawal permissible? Must the core portfolio consent also be withdrawable without account deletion, and what is the consequence (service cannot run without it)?
- Why: `2026-12-14-owner-decisions-with-options.md` decision 3; `DEFERRED_FEATURES.md` "Withdraw-consent control (awaiting lawyer, Q11)"; 4 Dec finding 5.
- Default: owner's option A for Vault; for core consent, withdrawal = account deletion, explained in the notice.

**C5. Nomination right (PROD)**
- Q: The draft policy promises the DPDP right to nominate someone to act on death or incapacity, but no process exists. Is a manual email process enough? What proof should we ask for?
- Why: `legal-scripts-review-notes.md` gap 5.
- Default: manual, by email, with documentary proof.

---

## D. Family data, head of family, children, third parties

**D1. One adult tracks the whole family (NOW)**
- Q: The account holder ("head of family") imports family members' statements; members' phone and email are stored as unverified contact info; members do not have their own logins. Who is the data principal and who gives consent for an adult family member's data? Does the user's personal/domestic purpose help Unifolio, or only the user? Should members be notified (for example when their PAN first appears), or be able to object?
- Why: `decisions.md` 1 Oct Q8; CAS member detection decisions I1 to I16; PAN disclaimer.
- Default: account holder's declaration plus a Privacy Policy section; no direct contact with members.

**D2. Head-of-family change: handing one person's data to another (NOW)**
- Q: When the head changes, the old head's Vault documents, saved PDF passwords, forwarding inbox, Journal and Contacts currently pass to the new head; only sign-up consents are withdrawn. The owner decided: hold the old head's data until the undo window ends, then move it, then ask the new head to consent again. Is moving the old head's personal documents and notes to another adult a disclosure that needs the old head's consent? Should the default instead be to give the old head a copy or delete?
- Why: 4 Dec finding 1 (HIGH, `services/auth/head_change.py`); `2026-12-14-security-status-and-plan.md` item 1.
- Default: owner's decision, plus the confirmation screen says exactly what moves; nothing built until counsel answers.

**D3. "This PAN is already tracked by another account" (PROD)**
- Q: One PAN may be tracked by only one account system-wide. When a second account uploads the same PAN, the app shows a conflict popup. Does telling user B that someone else tracks this PAN disclose personal data of user A? Is the wording acceptable?
- Why: ADR-004 (reopened 18 Sep); `decisions.md` 2026-09-18, I7, I13.
- Default: keep the check; neutral wording that names no one.

**D4. Children (PROD)**
- Q: Minors appear in three ways: (1) a minor's folio inside a guardian's CAS is shown under the guardian today; (2) planned minor members for gold (switched off by `assets.minors_enabled`); (3) Journal notes or goals about children. Our T&C requires users to be 18+. What does "verifiable parental consent" require when the parent is the account holder? Does showing a minor's folio under the guardian count as processing a child's data? Any bar on tracking or "behavioural monitoring" that our analytics could trigger?
- Why: `DEFERRED_FEATURES.md` "A minor's folio imports under the guardian" and PRD-01 minors row; `backend/app/services/assets/consent.py` `require_gold_member`; Opus review C (gold and property) "Minors".
- Default: keep minors under the guardian; gold for minors stays off until counsel.

**D5. Other people inside user content (PROD)**
- Q: Users type data about third parties: co-owners and tenants of property, contacts (relationship managers, distributors, with phone and email), people mentioned in Journal notes. Joint holders appear in statements. What notice or limits are needed? Is guidance "use a relation, not a full name" enough?
- Why: Opus review C "Outside co-owners and tenants are third-party data principals"; Contacts module (`backend/app/models/contacts.py`).
- Default: relation labels, no tenant names prompted, Privacy Policy mention.

---

## E. Retention, logs, backups

**E1. A retention schedule (PROD)**
- Q: Please confirm or set periods for: raw CAS PDF (30 days, "for dispute resolution"); Vault documents (until the user deletes); held forwarded files (24 hours, about 25 in practice); consent records (forever, B5); audit and admin logs; notifications; deleted Vault rows that keep title, issuer and period; privacy-request records; portfolio disclosures (6 months of public fund data, no personal data). Is "30 days for dispute resolution" a sufficient stated purpose for keeping the raw CAS?
- Why: ADR-004 (`Docs/PRDs/ADR-Technical-Stack-Decisions.md`); `backend/app/services/import_/file_storage.py` (`CAS_FILE_RETENTION_DAYS = 30`); Vault ADR draft; 4 Dec finding 10.
- Default: these periods, written into the policy.

**E2. Processing logs: one year (DPDP Rules) and 180 days (CERT-In) (PROD; NOW for a decision)**
- Q: Our reading (to confirm) is that the DPDP Rules expect processing logs for at least one year and the CERT-In directions of April 2022 expect ICT logs for 180 days, kept in India. Today Docker logs on the VM have no size limit and are not shipped anywhere; the old AWS setup kept 7 days. Which logs count, how long, where, and do the CERT-In log duties apply to a staging system run by an LLP?
- Why: intern plan F34 and F23; 16 Oct audit section 10; privacy draft placeholders `[up to 1 year]`.
- Default: 180 days of security and access logs in India from production; size limits now.

**E3. Backups and deletion (PROD)**
- Q: A deleted Vault file can be opened from an older backup until that backup expires (with the current master key). Is "copies in system backups expire with the backups" an acceptable statement of erasure, and is there a maximum backup period we should commit to?
- Why: Vault ADR draft "Limits to accept"; `vault_storing` consent text.
- Default: 7 to 30 days of encrypted backups, disclosed.

**E4. Public reference data derived from one user (LATER)**
- Q: See C3: NAV rows for unlisted, CAS-only funds carry dates taken from one user's statement and are not deleted with the account. Is this personal data?
- Why: `decisions.md` review L4.
- Default: keep, revisit with the retention review.

**E5. Real customer statements used for testing (NOW)**
- Q: A real tester's CAS PDF is kept on the owner's laptop (git-ignored) and used for gate runs and debugging; AI coding tools work in the same repository. What consent and safeguards do we need to use real statements for testing, and should they be anonymised or deleted?
- Why: `Docs/CAS Files/` (one real file beside the synthetic set; ignored by `.gitignore`); `CLAUDE.md` 20 Oct note on the real-file gate run.
- Default: get the tester's written OK or delete the file; synthetic files for routine tests.

---

## F. Security incidents and breach notification

**F1. What to report, to whom, how fast (NOW)**
- Q: Our reading (to confirm): CERT-In expects certain incidents reported within 6 hours; the DPDP Act requires intimation to the Data Protection Board and each affected user, with a fuller report later (sources say 72 hours). Which incident types trigger which duty? Does a suspected leak of the Vault master key or a database copy count before misuse is proven? What should the user notice say?
- Why: 4 Dec brief sections 3 and 5; intern plan F22 ("counsel to confirm").
- Default: one-page runbook (who, the 6-hour clock, the DPDP assessment) with a named owner, written after counsel answers.

**F2. Known accepted risks on staging (NOW)**
- Q: The owner accepted, for the tester phase: admin sign-in by email code only with no IP allowlist (anyone who controls an admin mailbox gets account search, user data export and guard unlock); phone OTP "stub" that returns the code in the reply (anyone finding the site can create an account by phone). Staging is already probed by internet scanners. Does accepting these knowingly, with real tester data present, change our position under the IT Act section 43A "reasonable security practices" or DPDP duties? Is ISO 27001 or a documented security policy needed to show "reasonable" practices?
- Why: `2026-12-14-owner-decisions-with-options.md` decisions 1 and 2; `2026-12-14-security-status-and-plan.md` sections 3 and 4.
- Default: risks recorded; fixed before production; counsel's view decides whether sooner.

**F3. CERT-In point of contact and clock sync (PROD)**
- Q: Do we need to designate a CERT-In point of contact and synchronise clocks to the NTP sources the directions name?
- Why: CERT-In directions (our reading); no record in the repo.
- Default: designate the same person as the breach-runbook owner.

**F4. Penetration test and disclosure (LATER)**
- Q: Any legal terms needed for an outside penetration test of a system holding real data, and for a public "report a vulnerability" page?
- Why: intern plan Q18; owner default "outside penetration test before production".

---

## G. Hosting, processors, cross-border transfer, vendor contracts

**G1. Processor agreements (PROD)**
- Q: Which vendors are data processors and what must the contract contain? LeapSwitch/CloudPe (VM, database, Vault object storage), Amazon Web Services (SES email sending, SES receiving and SQS planned for forwarding, possibly old AWS staging/production), Google (Sign-In), the future SMS provider, GitHub (code only). Do click-through terms suffice?
- Why: privacy draft section on service providers (still lists AWS hosting only); `deploy/leapswitch/.env.example`; 4 Dec brief; owner open question "is AWS staging or production still live?".
- Default: collect each vendor's DPA or terms; list them in the policy.

**G2. Data leaving India (PROD)**
- Q: All hosting is in India today. Possible exits: Amazon SES receiving for the forwarding inbox (not yet built; region to confirm, it may not be offered in Mumbai), Google Sign-In, a future CDN or web firewall (intern option B, Cloudflare), Google Analytics 4 (deferred), AI tools. Are there any DPDP restrictions or contract terms (MF Central) on processing outside India? Does any sector rule (SEBI cloud framework) reach us through the MF Central agreement or the ARN partner?
- Why: privacy draft "stored and processed in India"; `DEFERRED_FEATURES.md` GA4 risks; MF Central plan (IP whitelisting).
- Default: keep everything in India; ask counsel before any vendor outside India.

**G3. Where secrets and keys live (PROD)**
- Q: The Vault master key is in an environment file on the VM and in a plain file on the owner's laptop (an encrypted two-person copy is planned, not done). Is there any legal or contractual requirement on key custody (for example under the MF Central agreement), or only "reasonable security"?
- Why: 4 Dec brief sections 1 and 2; security status "encrypted key copy not done".

**G4. Vendor and service contracts to review (PROD)**
- Q: Please review: the MF Central LOI and CAS agreement (J6); the LeapSwitch hosting terms; the CA's engagement (he supplies tax rules: liability if a rule is wrong?); intern and manager agreements (N2); any data-vendor quotes if we license holdings data (K3).
- Why: `2026-11-26-mf-new-features-plan.html` (MF Central Plan 2, ₹50,000 a year, 12,500 hits); `2026-11-27-amc-data-pipelines-plan.html` A7.

---

## H. Staff and admin access

**H1. Staff access to user data (PROD)**
- Q: The admin site gives staff roles account search, a per-account page (members, imports, consents, emails, sign-in history), user data export (Owner approval), guard unlock and internal notes; every action is audited with a reason. Vault files cannot be opened by staff. What written controls are needed: confidentiality undertakings, access policy, least privilege, periodic review? Can interns or outside contractors hold admin roles?
- Why: `backend/app/services/admin/` (roles, audit, user_data, privacy); Vault ADR "Staff access: no admin screen or route opens Vault files".
- Default: owner plus named staff only, signed confidentiality, quarterly access review.

**H2. "Needs legal OK" in the admin content workflow (NOW)**
- Q: Consent texts in the admin site carry `needs_legal_ok`; publishing requires an approval. Who may give that approval: counsel in writing, or a designated partner relying on counsel? The Vault consent texts are waiting at this step.
- Why: `backend/app/services/admin/content.py` (`publish`, "Legal approval required"; `seed_consents` reason "Seed consent for legal review").
- Default: a partner approves only after counsel's written OK.

**H3. Admin audit log (LATER)**
- Q: How long must admin audit entries be kept, and may they be deleted with the user's account (they reference the account)?
- Why: `backend/app/services/admin/audit.py`.

---

## I. Vault, email forwarding, Journal, Contacts

**I1. The two Vault consent texts (NOW)**
- Q: Please review `vault_storing` and `vault_forwarding` (full text in `backend/app/services/admin/content.py`, `VAULT_CONSENT_TEXT`). Points: "Unifolio support staff cannot open them"; "Copies in system backups expire with the backups"; the 24-hour hold of unmatched forwarded documents; "it does not connect to your mailbox". Are these accurate and sufficient notices?
- Why: Vault ADR draft (approved by the owner 3 Dec, "Not legally reviewed"); owner open item "publish the Vault consent text".
- Default: owner publishes after counsel's edits.

**I2. Forwarded statements that are not the user's (NOW)**
- Q: A forwarded statement that matches nobody in the family is held up to 24 hours for the user to assign, then removed; a forwarded CAS is held 24 hours. A user could forward a stranger's statement. Is a 24-hour hold of a non-matching person's document acceptable, or should it be rejected unread?
- Why: Vault ADR decision 5; `2026-12-03-vault-forwarding-review.md` finding 5.
- Default: 24-hour hold, no reading beyond matching, then delete.

**I3. Saved PDF passwords and Gmail forwarding codes (PROD)**
- Q: With opt-in, the app stores statement PDF passwords (often derived from PAN and date of birth) and the Gmail forwarding confirmation code, encrypted. Any specific legal constraint on storing these "passwords" under the SPDI Rules?
- Why: Vault ADR decision 7; `decisions.md` 1 Dec Q45.
- Default: opt-in only, encrypted, never shown again.

**I4. Inbound email processing and spoofing (PROD)**
- Q: Mail to the private forwarding address is accepted only from recognised registrar senders with DMARC pass. If a spoofed mail slips through and files a document, who bears liability? Any terms-of-use clause needed?
- Why: `2026-12-03-vault-forwarding-review.md` finding 4.

**I5. Journal and Contacts (PROD)**
- Q: Journal notes (with attachments) and Contacts may hold sensitive or third-party data. Do they need their own consent or only Privacy Policy coverage? See D5 for third parties.
- Why: `decisions.md` 1 Dec ("journal attachments yes, through the shared encrypted document store"); Contacts module.
- Default: Privacy Policy coverage, no separate consent.

---

## J. SEBI, AMFI and the "information, not advice" line

**J1. Scores and band words (NOW for staging exposure, PROD for launch)**
- Q: Scorer V2 gives each fund a score from seven weighted components with band words Excellent, Good, Average, Below Average, Weak, shown on Explore, the fund page, the PDF export, a Home "band dropped" card and an Insight. Is publishing such scores "research" under the SEBI (Research Analysts) Regulations 2014 or "investment advice" under the SEBI (Investment Advisers) Regulations 2013, especially for a free-core product with paid features? Do the band words, especially "Weak" or "Excellent", turn data into a recommendation? Does showing them to a closed group of testers matter?
- Why: `Docs/Scorer-V2/2026-12-03-scorer-v2-decisions-and-resolutions.md` (O6 "Pratik's words plus a counsel check", legal gate "counsel before the commercial launch"); `decisions.md` 1 to 3 Dec; switch `explore.score_visible`; `legal-scripts-review-notes.md` gap 7.
- Options: show as is with methodology and disclaimer; neutral wording (percentile, quartile); hide band words; hide scores until registration or counsel.
- Default: owner signs off for staging; counsel before commercial launch; the admin switch can hide scores within a minute.

**J2. Ranks, "Top 5" and "highest score in category" (PROD)**
- Q: Explore can rank funds within a category and show "Top 5" and "highest score in category" lists. The repo's research found no SEBI text saying whether a formula-based ranked list is advice, and none saying it is not. What is safe: ranks hidden, ranks by a single plain metric (cost, size, return), or ranks by score?
- Why: `2026-12-07-explore-feature-decisions-v4.html` (Q4 answered C: rank column hidden until counsel signs off); `2026-11-09-mira-ai-planning.html`.
- Default: ranks by score stay hidden until counsel; neutral lists (largest, lowest cost, new) stay on.

**J3. The "fit with my portfolio" card and suitability language (PROD)**
- Q: The card shows the overlap between a fund and the user's holdings, with caveats ("overlap is not good or bad"). A source brief had "suited to investors who can stay invested for 5+ years". Is any of this personalised advice? Which phrases must never appear (suits you, consider, switch)?
- Why: `backend/app/services/explore/fit.py`; `2026-12-07-explore-od4-od6-drafts-for-owner.md` OD-6; Explore v4 decisions (suitability statement "goes to counsel").
- Default: facts only, the caveats, no suitability wording.

**J4. What-If scenarios and the scenario disclaimer (PROD)**
- Q: What-If shows how a portfolio might have moved in five hypothetical scenarios; rules are "the user picks funds and returns; no suggesting or ranking; no switch now". Its disclaimer is a recorded release gate needing "a SEBI/compliance consultant". Please review the disclaimer and the rules.
- Why: `DEFERRED_FEATURES.md` release-gate row; `decisions.md` attribute 11 entry; `2026-11-26-mf-new-features-plan.html` (What-If rules); flag `scenario_hypotheticals`.
- Default: flag off for real users until reviewed.

**J5. Disclaimers in general (PROD)**
- Q: Every Explore page and calculator result carries "Mutual fund investments are subject to market risks, read all scheme related documents carefully." That line is prescribed for fund houses and distributors. Is it appropriate, required or misleading for a non-distributor? What disclaimer text should go on scores, the PDF export, tax estimates, news, gold and property estimates?
- Why: Explore v4 decisions D7 and B120; Opus review C ("Not a valuation; not for tax, loan, legal or sale purposes").
- Default: one reviewed disclaimer set, shown everywhere the item appears.

**J6. MF Central: storage clause, ARN, and how we describe ourselves (PROD, before any pilot)**
- Q: (a) The CAS agreement says the MFD/RIA "shall not store the data received ... after the deliverable to investor is completed" and "shall not use investor related data for any other purposes". Our product stores a ledger, and the owner wants to keep bank, nominee and KYC fields "for later use". What redline do we need (storage with the investor's consent, for the investor's own portfolio view)? (b) Access runs through an individual's ARN with Keystone as technology partner, and the agreement is in the ARN holder's name. Does this make Unifolio part of a distribution business, and is the T&C statement "Unifolio is not a mutual fund distributor" still accurate? (c) Who is responsible to MF Central and AMFI for our use of the data? (d) AMFI told MF Central in Sept 2025 to stop sharing data with third-party apps: does the QR consent route resolve that for us?
- Why: `2026-11-25-mfcentral-open-questions-and-reply-email.md` ("Biggest finding: not an email question, a legal one"); `2026-11-23-mfcentral-integration-plan.updated.html` (P7 "agreement and terms ... legal text"); `terms-and-conditions-draft.md` section 2.
- Default: extra fields parsed but dropped until counsel answers; no production pilot before the redline.

**J7. Registrar feeds, Account Aggregator, robots (LATER)**
- Q: Ideas recorded and parked: registrar mailback feeds for folios tagged to the partner ARN; becoming or partnering with an RBI Account Aggregator (the receiver must be a regulated entity; we are not); a robot that fills registrar statement-request forms for users (ruled out for terms-of-use and legal risk). Any of these worth pursuing legally?
- Why: `2026-11-26-mf-new-features-plan.html` routes R6 to R10. The removed onboarding screen claimed Unifolio "operates under the Account Aggregator framework", which was untrue (`legal-scripts-review-notes.md`); confirm nothing else says so.

**J8. AI assistant "Mira" (LATER)**
- Q: A planned AI assistant must never give advice; its no-advice wording and refusal line ("Unifolio can't give investment advice, so the decision is yours or your advisor's") need approval. Is an AI that explains a user's own portfolio "advice"? What sending user data to an AI vendor requires (consent, cross-border, processor terms)?
- Why: `2026-11-09-mira-ai-planning.html` (O6 "A lawyer must set the line"). Not built.

**J9. Tax estimates and the Capital Gains report (PROD)**
- Q: Not the tax rules (that is the CA), but liability: the app shows tax estimates and builds a Capital Gains report "laid out for the ITR". What disclaimer and liability limit protect us if a user files on it and a rule is wrong? Does the CA's role need a written engagement covering this?
- Why: `2026-11-26-mf-new-features-plan.html` (Capital Gains & Tax Report); `2026-12-14-tax-engine-review.md`.
- Default: "estimate, not tax advice; check with your tax adviser" on screen and in the PDF.

**J10. Direct vs regular plan comparison (PROD)**
- Q: The app compares regular plans with direct plans (commission cost). Is pointing out that a regular plan costs more, without saying "switch", within the information line?
- Why: `Docs/superpowers/specs/2026-08-20-distributor-comparison-portfolio-level-design.md`.
- Default: show the cost difference as a fact, no call to action.

---

## K. Third-party data, scraping and licences

**K1. AMFI data and AMFI's "personal and non-commercial use only" terms (PROD)**
- Q: The product depends on AMFI files (NAVs, TER, AAUM, market-cap lists, ARN lookup, factsheet directory). AMFI's site terms restrict use to "personal and non-commercial use only"; the team recorded the caveat and proceeded. Is displaying AMFI-derived data in a commercial app permitted, and do we need AMFI's written permission? Attribution wording?
- Why: `decisions.md` (attribute 02 entry, "Decision: proceed anyway, caveat recorded"); `backend/app/services/source_watch/registry.py`.
- Default: proceed with attribution; send the AMFI permission email; counsel to say if it is required before launch.

**K2. NSE, Nifty Indices and BSE (PROD)**
- Q: We download NSE files (equity list, P/E files, security master, corporate filings XBRL for book value), niftyindices.com back-end endpoints (index levels, total return, P/E and P/B history) and BSE data. Exchange and index data are usually licensed for redistribution. Is our use (derived metrics, benchmark comparison, showing index values) permitted without a licence?
- Why: `decisions.md` attribute 15 entry; source registry entries `nse_*`, `index_valuations`, `nse_tri`, `bse_bhavcopy`; Opus review C (NSE needs written permission for automated harvesting).
- Default: derived figures only, attribution, write to NSE; licence if counsel says so.

**K3. Fund-house factsheets and portfolio disclosures (PROD)**
- Q: We fetch about 50 fund houses' monthly portfolio disclosures and factsheets (some hand-imported each month because sites block servers; HDFC returns 403). Portfolios are disclosed under SEBI rules. May we store and display holdings, fund-manager names and derived metrics? Is automated fetching against a site's terms a risk? A "home or office line agent" to get round blocking was ruled out "unless a lawyer's opinion and each house's terms say it is acceptable".
- Why: `Docs/orchestration/2026-11-27-amc-data-pipelines-plan.html`; `decisions.md` attribute 04 entry; CLAUDE.md Priority 1 (factsheet access gaps).
- Options: continue public fetching with robots.txt respected; ask each AMC; license a vendor (licences may forbid showing raw holdings).
- Default: continue as is, robots respected, one request every few seconds; counsel to rank the options.

**K4. Yahoo Finance and screener.in (PROD; a real risk)**
- Q: Per-stock P/B uses Yahoo Finance's unofficial `quoteSummary` API (cookie and crumb handshake) as primary and screener.in pages as fallback; screener.in has an explicit "materials licence" commercial-use restriction. Is this defensible for a commercial product, or must we drop or license it before launch?
- Why: `decisions.md` attribute 15 "ToS-sourcing-preference call"; source registry `yahoo_*`, `screener`.
- Default: counsel's answer decides; fallback is "P/B not shown" with a footnote.

**K5. SEBI and IRDAI registers in the Contacts directory (PROD)**
- Q: A weekly job copies SEBI's intermediary registers (for example 1,104 investment advisers with name, firm, email, phone, address) and the IRDAI grievance officers list into a directory users can search. Is republishing these public registers permitted (copyright and DPDP treatment of publicly available personal data)?
- Why: `2026-11-26-mf-new-features-plan.html` (directory, jobs `sebi-register-weekly`, `directory-builder-monthly`); source registry `sebi_intermediary_register*`, `irdai_gro_list`.
- Default: show only business contact fields, link to the source, refresh weekly.

**K6. RBI and Sovereign Gold Bond data (PROD)**
- Q: RBI's policy allows reproduction "accurately and without modification", excluding third-party material; SGB prices are derived from IBJA. We use RBI SGB notices and T-bill auction results and compute derived gold rates. Is that permitted, and should we ask RBI?
- Why: Opus review C licensing table; `Docs/orchestration/debt-p3-tbill-source.md`; source registry `rbi_*`.
- Default: send the RBI emails; never name IBJA in product copy.

**K7. NHB RESIDEX, IGR Maharashtra, state circle rates, India Post (PROD for gold and property launch)**
- Q: (a) NHB RESIDEX: our "primary index estimate" reads undocumented portal endpoints; the terms page returns 404; the plan says NHB's written yes is needed before production. (b) IGR Maharashtra's copyright policy requires permission for reproduction; we only deep-link and let users type rates. (c) Delhi circle rates hand-keyed from a published table: permitted under Copyright Act section 52(1)(q) if Gazette-published? (d) India Post PIN directory on data.gov.in under GODL-India: attribution wording.
- Why: Opus review C; `decisions.md` 10 Dec ("NHB estimate needs NHB's written yes before production"; IGR contacts).
- Default: as the review says; no NHB estimate in production without written permission.

**K8. News from GDELT (PROD)**
- Q: Home shows news headlines matched to holdings, from GDELT, credited on the About/legal page, link-out only, no sentiment. Is crediting on the About page enough? Any copyright exposure in showing publishers' headlines? The owner made counsel review "not a gate" and kept a kill switch.
- Why: `decisions.md` BD10, BD15; `Docs/superpowers/plans/2026-10-23-news-plan.md` T8.
- Default: live with the switch; counsel's view before production.

**K9. CAMS and KFintech pages, and the Wayback Machine (LATER)**
- Q: We link to and monitor CAMS and KFintech statement-request pages, and a check uses the Internet Archive. The tutorial video shows CAMS's public page with its name, logo and a promotional banner with a person's photo. Is that acceptable?
- Why: `decisions.md` tutorial video entry ("the plan asks the manager to confirm that is acceptable (not legal advice)"); source registry.
- Default: blur the photo and banner if counsel has any doubt.

**K10. Data-licence review before commercial launch (PROD)**
- Q: The owner owns "the data licence review before the commercial launch" (Explore brief B119, D6). Can counsel run it from the source registry (about 95 sources with URL, use and cadence) and tell us which need permission, attribution or a licence?
- Why: `backend/app/services/source_watch/registry.py`; Explore v4 decisions.

---

## L. Gold and Real Estate

**L1. Estimates that look like valuations (PROD for this feature)**
- Q: Property values follow a city index from the user's typed value; gold is valued from derived rates. Users may show the PDF export or net-worth screen to banks, family or tax preparers. Is "Not a valuation; not for tax, loan, legal or sale purposes" sufficient? Any rule against an unregistered person presenting property values?
- Why: Opus review C "Estimates read as valuations"; `decisions.md` 10 Dec H2.
- Default: the label and disclaimer on every estimate and in the export.

**L2. Locker contents and theft-sensitive data (PROD)**
- Q: The gold list can record item, weight and "bank locker or home". Any heightened duty? We plan to keep it out of notifications, digests and the PDF export by default.
- Why: Opus review C.

**L3. Asset consent withdrawal erases asset data (PROD)**
- Q: Withdrawing the asset-tracking consent deletes all gold and property data immediately while the account and mutual fund data stay. Is immediate erasure right, or should there be a grace period (as for account deletion)?
- Why: `backend/app/services/assets/consent.py` `change()`.

**L4. Crowd-sourced area rates (LATER)**
- Q: A later idea uses users' property values to build area rates (10 or more properties per PIN). New purpose: separate consent, anonymisation standard?
- Why: `decisions.md` 1 Dec N5; Opus review C.

---

## M. Messages, marketing, analytics

**M1. Marketing without separate opt-in (PROD)**
- Q: The owner decided: product updates and offers by email, SMS and WhatsApp, opt-out at any time, no separate opt-in, plus a Terms clause overriding the Do Not Disturb register. Is bundled marketing consent valid under DPDP purpose-specific consent? Is the DND override clause effective under TRAI's TCCCPR 2018 (DLT registration, DND)? WhatsApp requires opt-in for marketing.
- Why: `legal-scripts-review-notes.md` "Marketing" and pass 3 item 8; `terms-and-conditions-draft.md` section 11.
- Options: keep; a default-on settings toggle; true opt-in.
- Default: email only, with one-click unsubscribe (built), until counsel answers; no SMS or WhatsApp marketing.

**M2. Service email and unsubscribe (LATER)**
- Q: Required messages (sign-in codes, security, deletion, consent changes) cannot be unsubscribed; optional ones have one-click unsubscribe links that never expire. Anything else needed under Indian law for commercial email?
- Why: `backend/app/services/notifications/outbox.py`; 4 Dec finding 9.

**M3. Google Analytics 4 (LATER)**
- Q: Deferred plan: opt-in GA4 with seven events, no user id, no amounts or names. Behaviour data from a financial app goes to Google outside India. Consent purpose, wording and cross-border position?
- Why: `DEFERRED_FEATURES.md` PRIORITY 2 GA4 section ("privacy-policy and consent wording review (counsel)"; fallback "self-hosted or India-region tool").

---

## N. Brand, intellectual property, open source

**N1. Trademark (LATER, cheap to start now)**
- Q: Should Keystone Wealthtech LLP file for "Unifolio" (and "Mira" if used) and the logo? Any conflict search needed before production? No filing is recorded in the repo.
- Why: `Docs/brand/Unifolio Brand Identity.pdf`; no trademark mention anywhere in `Docs/`.

**N2. Who owns the code and documents (PROD)**
- Q: Code and documents come from the owner, a manager, an intern, and AI coding tools (Claude, Codex, Gemini). Do we have IP assignment and confidentiality terms with the manager and intern? Any issue with the ownership of AI-generated code, or with the AI vendors' terms (data shared with them while coding)?
- Why: `CLAUDE.md` model-orchestration section; `Docs/Intern/`; `2026-12-14-security-hardening-research-plan.html` (intern's work).
- Default: sign IP assignment and NDA with everyone who contributes.

**N3. Third-party names and marks (PROD)**
- Q: We show fund-house names (and possibly logos), index names (Nifty, CRISIL names in benchmark labels), CAMS and KFintech names. Is nominative use fine? Do index providers object to naming their index as a benchmark?
- Why: Explore "Browse by fund house"; `Docs/data-resources-reference.md` (CRISIL "explicit no-redistribution terms").
- Default: names only, no logos, until counsel says otherwise.

**N4. Open-source licences (LATER)**
- Q: Do we need a licences page or notice file? A quick check found the PDF stack permissive (casparser and casparser-isin MIT; pypdfium2; pypdf); fonts are SIL OFL; TipTap open-source packages are used (paid "Pro" extensions are not). The Docker image bundles Chromium (Playwright) for PDF export. No full inventory exists yet.
- Why: `backend/requirements.txt`, `frontend/package.json` at `gre-rc2`; `decisions.md` (fonts).
- Default: generate an inventory with a licence scanner before production; counsel says what notice is needed.

---

## O. Commercial terms and consumer law (LATER)

**O1. Paid features**
- Q: What will be paid is undecided. What terms are needed for subscriptions, renewal, refunds, and notice before a free feature becomes paid? Do the Consumer Protection (E-Commerce) Rules 2020 apply once we sell digital services?
- Why: `legal-scripts-review-notes.md` "Paid features"; T&C section 8 placeholder.

**O2. Dark patterns**
- Q: Do any flows risk the 2023 dark-pattern guidelines (for example "By continuing, you agree", the "Why choose? All of it." goal shortcut, consent prompts with "Show me / Not now")?
- Why: `decisions.md` 1 Oct Q7b, 7 Oct; `fit.py` consent text.

**O3. Liability for data errors**
- Q: Numbers can be wrong (late NAVs, stale disclosures, parsing errors). Is the liability cap plus "as of" dates and "Data unavailable" labels enough?
- Why: Explore data rules D1 to D7; T&C draft liability clause.

---

## Documents to take to the meeting
1. This list, and the CA list for context only (`2026-12-14-ca-questions-consolidated.md`).
2. `terms-and-conditions-draft.md`, `privacy-policy-draft.md` and `legal-scripts-review-notes.md`, **with the facts updated first** (hosting on LeapSwitch, Vault, forwarding, Journal, Contacts, Explore fit, Gold and Real Estate, MF Central, admin access, 30-day deletion grace, Scorer V2 weights).
3. The current in-app consent texts: `pan_disclaimer.md`, `VAULT_CONSENT_TEXT` (`backend/app/services/admin/content.py`), the fit-card text (`backend/app/services/explore/fit.py`), the asset-tracking text (draft in the admin site).
4. ADR-004 (`Docs/PRDs/ADR-Technical-Stack-Decisions.md`) and the Vault ADR draft (`2026-12-03-vault-adr-draft.md`).
5. `2026-12-04-secrets-and-security-recommendations.md`, `2026-12-14-security-status-and-plan.md`, `2026-12-14-owner-decisions-with-options.md` (owner's accepted risks and decisions).
6. The MF Central LOI, CAS agreement and our notes (`2026-11-25-mfcentral-open-questions-and-reply-email.md`).
7. The Scorer V2 methodology (`Docs/Scorer-V2/Updated_and_Approved_Unifolio_Fund_Scoring_Methodology.md`) with the band words, and screenshots of a fund page, the fit card, What-If and a ranked list.
8. The data-source list: a printout of `backend/app/services/source_watch/registry.py` (source, URL, use, cadence) and the Gold and Real Estate licensing table (`Docs/gold-real-estate/review/2026-12-10-opus-review-C-adversarial-product-maths-legal.md`).
9. Entity papers: LLP agreement, LLPIN, registered office, partners' names (for the Grievance Officer and signatory questions).
10. A list of vendors and their terms or DPAs: LeapSwitch/CloudPe, AWS (SES), Google, GitHub, the intended SMS provider, and the contributors' agreements (manager, intern).
