# MF Central call: questions to ask (24 Nov 2026, 12:30, Teams)

Rewritten after reading the full email thread. No secrets in this file.

## Where we stand (so we don't ask what is already settled)

| Item | Status |
|---|---|
| Eligibility | Done. Access runs through individual ARN 371400 (Khushbu Sancheti); Unifolio (Keystone Wealthtech) is the tech partner. MFC said this is fine if the agreement and the ARN are in the same name. |
| Commercials | In the LOI. Plan 2, billed yearly. Not a topic for this call. |
| LOI | Signed, stamped, on letterhead; forwarded to CAMS (Saraansh) on 18 Nov. |
| UAT credentials | Received 18 Nov, with IV, URL key, integration docs, and the static OTP rule. |
| Agreement | Not started on our side. Draft goes to Anupriya (CAMS) and Sumit (KFIN) in parallel with UAT, with Saniya in CC. Changes only as a redline (Track Changes, Word). |
| Production credentials | Need BOTH the executed agreement and UAT sign-off (a successful response payload). |
| Stated go-live | 20 Nov, already passed. Volume stated: 20 users. |
| Who attends | MFC (Saniya, Jaee probably) and possibly CAMS/KFIN. Saniya had to "schedule this call with the Team", so the data people may be there. |

Rule for this list: only questions this group can answer. Product, legal, and fee questions go elsewhere (see the last section).

## 1. First minutes: the named contact

1. Who is our named contact for **data questions** (MFC, CAMS or KFIN)? You asked for this three times and never got a name. Get it before the call ends.
2. Who answers UAT technical issues day to day? (The thread says Saniya is L1 for UAT/production issues.) Response time you commit to?
3. Can this go in writing after the call: they email the answers to the data questions below.

## 2. UAT sign-off (this gates production, so pin it down)

1. What exactly counts as a "successful response payload"? A detailed response for a UAT PAN? Both summary and detailed? One PAN or several? In what form do we send it (redacted JSON, screenshot, logs)?
2. Do you need to see our UI, flow, consent text, or screenshots for sign-off, or only the payload?
3. Who signs off, and how long does it take after we send it?
4. Are there test cases you require (error cases, expired OTP, wrong QR)?
5. Can UAT sign-off run in parallel with agreement review, and does anything in production differ from UAT that we can't test? (hosts, return-URL registration, keys, IV)
6. Do we need to register our return URL (the `redirectUrl` we send), and the origin that receives the completion message, for UAT? For production? How, and with whom?

## 3. Agreement and production path

1. Agreement is in the ARN holder's name (an individual). Is the signatory Khushbu personally? Does Keystone Wealthtech get named in it as technology partner, or only referenced?
2. Realistic timeline from our redline to executed agreement (CAMS/KFIN legal), and to production credentials after that?
3. Is the standard draft fixed in practice, or do people redline it successfully? Which clauses do others usually push on (data retention, liability, termination)?
4. The LOI said go-live 20 Nov. What do we say now? Is a date commitment needed from us?
5. Production: IP allowlist needed? Which host, which credentials hand-over method (secure channel), and who is L1 for credentials (Saraansh)?
6. Anything we must put on our site or app before go-live (privacy policy wording, consent screen, MFC logo or attribution)? Do you review it?

## 4. The ARN model (specific to our structure; MFC can answer)

1. Does the data returned depend on the ARN? Do we get **all folios of the investor's PAN**, or only those mapped to ARN 371400 as broker? This changes the product: users with other distributors and direct plans.
2. Do users need any relationship with the ARN holder (client onboarding, KYC) before we can request their CAS, or is the investor's own OTP consent enough?
3. Is there any cap on number of investors per ARN, per year, per day? (Plan is for 20 users now. What happens when we grow?)
4. Is the billing per request, per user, or flat by plan? Does a failed or abandoned request count? (Only the practical usage question; price itself is in the LOI.)

## 5. Data points (the main reason for the call)

Group by what we use them for. Ask in this order; stop when time runs out.

**A. Transactions and the ledger (biggest risk for us)**
1. Are `trxnAmount` and `trxnUnits` signed or unsigned? Redemptions and switch-outs negative?
2. `trxnDesc` is free text, `trxnTypeFlag` was blank in the sample. Is there a code or an enumerated list for: purchase, redemption, switch in/out, SIP, SWP, STP, IDCW payout/reinvest, bonus, merger, segregation? Please share the full list of values or the mapping.
3. Zero-amount rows (address update, IDCW option change): always returned? Is there a flag to tell non-financial rows apart?
4. Is there a stable transaction identifier, or a sequence we can use to avoid duplicates on re-import? (We have no running balance; `checkDigit` appears in the sample, what is it?)
5. `purchasePrice`: is it the transaction NAV? Is it present for every purchase and redemption, including switches?
6. `stampDuty`, `sttTax`, `tax`, `totalTax`, `trxnCharge`: when populated? Is stamp duty already inside `trxnAmount`?
7. SIPs: any field that tells us a transaction came from a SIP?
8. `postedDate` vs `trxnDate`: which to use for the ledger? How late can a transaction be posted?

**B. Opening balance, cost, and reconciliation**
9. For an all-time request, is `openingBal` always zero? For a partial range, is `openingBal` correct and is there a matching opening cost?
10. `costValue`: average cost of units still held, or total invested? Which method?
11. Are `closingBalance` and `marketValue` as of `lastNavDate`? Is closing balance consistent with opening plus the sum of transactions in the response?
12. What `fromDate` should we send for "everything"? The sample shows 01-Apr-1980. Is there a maximum range?

**C. Which holdings come back**
13. Does the response include closed or zero-balance folios, folios without transactions in range, demat holdings (`isDemat`), and all AMCs on both RTAs (CAMS and KFin)? Anything not covered?
14. Joint holdings: how are first, second, third holder and mode of holding returned? Do we get joint folios where the PAN is not first holder?
15. Renamed, merged or wound-up schemes: is the ISIN stable? Which name is returned (current or at-the-time)?
16. Data freshness: how soon after a purchase or redemption does it appear (T+1, T+2)?

**D. Identification fields we match on**
17. Is the AMFI scheme code returned? (We see `scheme`, `schemeCode`, `isin`; we want to match our scheme master.) How reliable is `isin` for every scheme and for IDCW options?
18. Plan type: `planMode`, `schemeOption`, `brokerCode`. Is Direct vs Regular always reliable, and is `brokerCode` blank for Direct?
19. Name fields: which is authoritative for the investor (`investorName` per scheme vs `investorFirstName` at the top)? Are the fields masked or uppercase?
20. `reqId` is numeric in `newCasRequest` but looks like `2638435-590807058` in the detailed sample. What is the suffix? Which do we send to `validateQRCode`?

**E. Fields we would rather not receive**
21. Bank account, nominee status, KYC status, address, email, mobile are all in the response. Can we opt out of fields? If not, what are we expected to do with them (store, discard)?

## 6. Flow behaviour (things UAT will hit in the first hour)

1. Where does the OTP go: the email or mobile we send, or the contact registered on the folios? If a PAN has several folios with different contacts?
2. Is a QR single-use? Validity period? Does `reqId` expire? What happens on a second upload of the same QR?
3. What does `202` mean in practice for `validateQRCode` and how long should we wait or retry?
4. If our call to `validateQRCode` times out, can we retry with the same QR?
5. Is `newCasRequest` safe to retry with the same `clientRefNo`? Is `clientRefNo` length or character limited?
6. Email or mobile: PDF says "not both", the field table says "email required if mobile missing". What happens if we send both? Mobile format: `+91` or 10 digits?
7. Can we preselect Detailed so users cannot pick Summary? Does Summary ever include transactions?
8. Completion message: which `type` values come back (`summary | transactions` vs `full`) and which origin sends the message in UAT and production (three different hosts across your files)?
9. Is a popup supported as well as a redirect (our default: popup on desktop, redirect on mobile)? Is iframe embedding allowed for our origin?
10. Is there a way to avoid the QR download-and-upload step, a callback or fetch by `reqId`? If not, it stays.

## 7. Technical gaps the docs leave open (quick, answerable by tech contact)

1. JWS: the sample signature header has `kid` and `b64:false` and a detached payload. Does your verifier require that exact format? Is the `iat` claim accepted?
2. Token: does a new token invalidate the old one? Can several of our servers use tokens at once? Is the refresh token usable?
3. `Origin` header: Postman has a typo `Otigin` on `newCasRequest` and different values per call. Is it needed on server-to-server calls?
4. Which spec is current: the new CAS Integration PDF or the older v2.2 document?
5. Please send the JSON schema for both responses, the full error-code list, and known-answer test vectors for the encryption and signature.

## 8. Do NOT ask on this call (not answerable by them, or already answered)

- Eligibility, ARN structure, pricing, plan choice: settled in the thread.
- UAT credentials, IV, URL key, static OTP: received.
- Legal terms of the agreement (liability, retention): that is CAMS/KFIN legal, via the redline. Ask only the logistics in section 3.
- Rate limits and SLA numbers: ask once in one line at the end; at 20 users they are not blocking.
- Account Aggregator, webhooks, new products: park for a later business call.
- Anything about IP allowlisting for UAT unless a call fails.

## 9. Things to do after the call (our side, not for them)

- Send the written list of unanswered data questions to the named data contact on the same thread (Reply All, Saniya in CC, as they asked).
- Start the Agreement redline now. It is the slower path. Production needs it and UAT sign-off together.
- Don't paste the integration PDF or credentials into any chat or repo. The IV and URL key are in the thread; treat the email as the secret store and move them to a password manager.
- Update the intern's plan (`2026-11-23-mfcentral-integration-plan.updated.html`): section 11's "questions for MFC" list is stale, the IV question is answered, and eligibility is no longer open.
