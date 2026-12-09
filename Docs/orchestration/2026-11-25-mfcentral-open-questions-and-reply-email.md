# MF Central: where the questions stand after the 24 Nov call (v6, 25 Nov 2026)

Sources: the call (your account), the two emails of 24 Nov, the CAMS and KFin transaction-type sheets, the Node.js and Java signature snippets, `EncDec`, the LOI template, the original CAS PDF and Postman file. No credentials are copied here.

## 1. Scoreboard

| Group | Asked | Answered | Still open |
|---|---|---|---|
| Contact and process | 3 | 3 | 0 |
| UAT sign-off | 6 | 4 | 2 (held back on purpose: ask after we have our payload) |
| Agreement, production, ARN | 10 | 0 | 10 (your founders and legal; not in the email) |
| Data points | 21 | 14 | 7 (in the email; 3 dropped, see section 3) |
| Flow behaviour | 10 | 8 | 2 (in the email) |
| Technical gaps | 5 | 4 | 1 (schemas and error list, in the email) |

## 2. Answered, and what it means for us

| # | Question | Answer |
|---|---|---|
| 1 | Contact | Jaee (product manager) and Saniya. Data questions: 2 to 3 working days. UAT issues: same two. |
| 2 | UAT sign-off content | A normal successful response payload. No screenshots, UI, consent text or test cases. Our choice of PAN and type. |
| 3 | Sign-off in parallel with the agreement | Yes. |
| 4 | Return URL and message origin registration | Possible, same for UAT and production. |
| 5 | Transaction type codes | CAMS and KFin sheets received; both map to P, R, SI, SO, DP, DR. |
| 6 | `purchasePrice` | Transaction NAV. |
| 7 | Stamp duty, STT, tax | Populated, shown in the description. |
| 8 | SIP marker | Systematic type flags (CAMS `APS`, `FPS`, `NFOAS`, `NFOFS`; KFin `SIN`, `STPN`, `SWD`, `ZSIP`). |
| 9 | Which holdings come back | Closed and zero-balance folios, folios with no transactions in range, demat holdings. |
| 10 | ISIN | Very reliable when present. Detailed rows carry `amc`, `folio`, `isin`. |
| 11 | AMFI code | Not returned. We match on ISIN. |
| 12 | Plan, option, broker code | Returned (verify `planMode`/`schemeOption` on the first UAT payload; the detailed sample in the PDF lacks them). |
| 13 | Bank, nominee, KYC fields | Your decision: do not opt out, store for later use. |
| 14 | OTP destination | The email or mobile we send, or the contact tied to the PAN. |
| 15 | Same QR twice / retry after timeout | Same data comes back; retry with the same QR is fine. |
| 16 | `clientRefNo` | Up to 30 characters. |
| 17 | Email and mobile together | Error. Send exactly one. |
| 18 | Popup and redirect | Both supported. |
| 19 | Skip the QR upload | No. The QR is the consent step. |
| 20 | JWS format | Settled by the code snippets (section 4). |
| 21 | Token rules | New token invalidates the old; several servers can share one; refresh token usable. |
| 22 | `Origin` header | `origin` or `Otigin`, `origin` preferred. |
| 23 | Spec version | The new one they sent. |
| 24 | IV | A 16-character text, given in the 18 Nov email (not written here, it is a secret). |
| 25 | Billing unit | One QR generated is one hit (your note from the call). No need to ask. |

## 3. Decisions on what goes in the email

See the audit under the email (section 5). The email has 12 questions: data (6), flow (4), testing and documents (2).

## 4. What the new files change in our plan (corrections, not questions)

1. **Encryption key.** The snippets use the hex text of the SHA-256, first 32 characters, as the key (UTF-8). The PDF sample and the plan used the first 32 bytes of the raw digest. Output is Base64 with `+` to `-` and `/` to `_`. IV is the 16-character text from the 18 Nov email (not written here).
2. **Signature.** A detached JWS: RS256, compact, header with `alg`, `kid`, `b64:false`, signing the encrypted string itself (no `{"data":…}`, no `iat`). Sent as `header..signature`. The plan's `jws.py` is wrong; build it with `cryptography` (sign `header_b64 + "." + payload_bytes`).
3. **Token store.** A new token kills the old one, and all servers may share one. One place mints tokens, behind a lock. Nobody mints from Postman against the same credentials while staging runs.
4. **Type mapping** is now a table for CAMS and KFin. The RTA comes from `rtaCode` in `dtSummary`, joined by folio and scheme, since a transaction row has no RTA name.
5. **Bank, nominee and KYC** are stored (your decision): encrypted, outside `raw_parser_output`, covered by the consent text, with an ADR-004 follow-up. Flagged for you, not decided by me.
6. **Billing.** One QR generated is one hit, so Plan 2 (Rs 50,000 a year, 12,500 hits) covers about 12,500 imports a year, not 6,000 as I wrote earlier. A per-user daily cap in `service.py` still helps protect that budget.
7. **Not in the folder:** the JSON schemas and the error list. `Unifolio.pdf` is a scanned image I cannot render (likely the signed LOI).

## 5. Draft reply (reply-all on the existing thread)

**Subject:** keep the existing one (Re: Inquiry Regarding MF Central CAS API Integration for Unifolio)

Hi Saniya and Jaee,

Thank you for the call yesterday and for the files. We have gone through all of them. Below are a few points we would like to confirm in writing, so that our team has them on record while we build. A short line for each is perfect, and a small UAT example wherever it is easier to show than to explain.

**A. The data in the response**

1. Opening balance. When we request data from a start date, can you confirm that "openingBal" is the number of units the investor held on that date? If it is more than zero, how do we get the cost of those units? And is "costValue" the average cost of the units still held, or the total amount invested?
2. Transaction ID. We could not find a field that is unique for each transaction, so that fetching the same period twice does not count anything twice. Is there one (or a combination of fields you recommend)?
3. Example rows. Could you share one example transaction row each for a purchase (with stamp duty), a redemption, a switch-out and a rejected transaction (for KFin types such as NEWR or FULR)? We would like to see: whether "trxnAmount" and "trxnUnits" are negative or positive for money going out, whether "trxnAmount" includes stamp duty or has it separately, and whether rejected rows appear at all.
4. Dates. What is the difference between "trxnDate" and "postedDate"? Which one is the date the transaction took effect (the date of the NAV used)?
5. Joint holders. For a folio with more than one holder, how are the holders and the holding mode (single, joint, anyone or survivor) shown in the response? If our investor is the second or third holder, will that folio still come back when we request by their PAN?
6. The "scheme" field looks like an RTA code (for example "02" or "54"). Is there a list that maps it to the AMFI scheme code or the ISIN? In which cases can the ISIN be empty?

**B. How the flow behaves**

7. During the call you shared the time limits for each step. As we could not record them, could you please write them down for us: (a) how long the QR stays valid after the investor downloads it, (b) how long the request ID stays valid, (c) when your system answers "202 accepted", do we call validateQRCode again with the same details, how long should we wait, how many times may we try, and does each try count as a hit?
8. In your Postman collection, the note on fromDate and toDate says they are required for transaction data and should be left blank for summary data (the integration guide lists them as required). If we always send both dates, will the investor go straight to the Detailed statement, or will they still see both Summary and Detailed on your screen?
9. For the message that comes back when the investor finishes, your two guides show different values for "type" (summary or transactions in one, full in the other) and different website addresses (cas-oauth.mfcentral.com and cas.mfcentral.com; the integration guide gives mfc-cas-uat.mfcentral.com for UAT). Could you please confirm the exact values of "type" and the exact address the message comes from, in UAT and in production?
10. For UAT, our return URL is [UAT RETURN URL], the page that opens it is on [OUR UAT DOMAIN], and our server calls will come from [SERVER IP]. Could you please register or whitelist these, and tell us if anything else is needed from our side?

**C. Testing and documents**

11. Of the eight UAT test PANs (AQQPS7576R appears twice in the list), which ones have KFin folios and which have CAMS folios? And which have each type of transaction (purchase, SIP, redemption, switch, dividend, bonus) and joint holders? We would like to test each case.
12. Could you please share the JSON structure (schema) for both responses, summary and detailed, and the full list of error codes with their meanings? Are error responses plain JSON, or encrypted and signed like the normal responses?

Thank you again for the support. These answers will let us finish our UAT testing quickly.

Best regards,
Ayush Karnawat
Unifolio Team
Keystone Wealthtech Private Limited

---

## Audit (v6): third read (Opus), checked by me against the files

An independent Opus read of every file, then a comparison with the 19-question draft. I verified its biggest claim (the storage clause) in the agreement text myself.

### Biggest finding: not an email question, a legal one

The CAS Agreement says the MFD/RIA "shall not store the data received from MF-RTAs in their system (including in the local cache beyond the purpose of servicing the current request) after the deliverable to investor is completed", and "shall not use investor related data for any other purposes". A portfolio tracker stores a ledger. Storing bank, nominee and KYC "for later use" cuts against this even harder. This must go to your founders and legal in the agreement redline (a clause allowing storage with the investor's consent, for the investor's own portfolio view), before production. It does not belong in this technical email.

### Question changes (19 down to 12)

| Change | Why |
|---|---|
| Opening balance and cost value merged | Cost matters only if `openingBal` is above zero; we will request full history. |
| Transaction ID: removed my "is it checkDigit" guess | `checkDigit` is the same on both sample rows of one folio, so it is a folio check digit. The guess showed a misreading. |
| Signs, stamp duty and rejected rows merged into one "example rows" request | One easy ask covers three questions; UAT fake data may not contain such rows. |
| `trxnDate` vs `postedDate` kept | UAT test funds are fake, so we cannot test it against real NAVs. |
| History range dropped | UAT-testable: send the 1980 date and today. |
| `clientRefNo` characters dropped | We use letters, digits and underscore, as in their sample, and never reuse a reference. |
| `origin` header dropped | UAT-testable; try without it first. The `Otigin` typo suggests it is not enforced. |
| Return URL question became a request with IPs | The agreement requires us to give MFC our server IPs for whitelisting. Fill the three placeholders before sending. |
| 202 retry and "does a retry count as a hit" added | No document defines 202 handling. |
| Test PANs: "eight" | The PDF lists nine but one is repeated. |
| Schemas and error list merged, plus "are error bodies encrypted?" | One request, plus an unknown that blocks error handling. |
| Scheme code to AMFI kept | Your instruction; reworded to ask when ISIN can be empty. |

### Corrections to the plan (section 4), from this read

- **Node vs Java signature conflict.** The Java snippet and the Postman sample use `b64:false`. The Node snippet does not set it, so it would sign differently. We follow Java and Postman. The PDF's own signature code (a full JWT with an `iat` claim) is different again and will be rejected.
- **UAT can settle the crypto without asking MFC.** Their `/api/test/encrypt` and `/api/test/generateSignature` endpoints give exact answers (fixed IV and RS256 are deterministic), so we compare our code's output with theirs. Send nothing real: only fake test data.
- **The "PublicKey" in our credentials file is the public half of our own key pair** (same key id as our private key), not an MFC key. Whether MFC signs replies with it is undocumented; we test it on the first UAT reply and only then ask.
- **The PDF has traps:** the URL key has a leading space inside its quotes (33 bytes, "invalid key length"); the redirect function uses an undefined `token` variable and would build a URL starting with `undefined`; the PDF base64 is standard but the snippets use the URL-safe form.
- **Postman samples cannot be test vectors:** their ciphertexts do not match their plaintexts, and the request body has comments.
- **KFin and CAMS tables disagree on switches** (KFin: P and R; CAMS: SI and SO) and KFin rejection rows are inconsistent. We map by type name and skip rejection types.
- **A request is signed by us, but the redirect status in the browser is unsigned.** It stays a hint; the truth is the `validateQRCode` result.
- **Parsing:** read dates case-insensitively (`24-SEP-2020`), trim names and scheme names, treat numbers as strings or numbers, and loop over the whole `data` array.
- The Java signature docx contains a sample private key that is not ours. Never use it.

## 6. Order of work after you send it

1. Send the email (reply-all, same thread).
2. Update `2026-11-23-mfcentral-integration-plan.updated.html`: how MFC works (corrected crypto and detached JWS), token store and billing, type tables, UAT matrix and the sign-off payload, and section 11 (answered items become decisions; the MFC list becomes the 12 above).
3. Start P1 of the plan: migration, settings, crypto and JWS with known-answer tests, mock MFC server.
4. You run the first live UAT call from staging. Anything the payload raises goes in a second email.
