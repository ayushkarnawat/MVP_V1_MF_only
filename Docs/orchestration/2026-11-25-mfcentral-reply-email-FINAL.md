# MF Central reply email: FINAL (send as Reply All on the 24 Nov thread)

Frozen 25 Nov 2026. This is the version to send. The working file
`2026-11-25-mfcentral-open-questions-and-reply-email.md` keeps the history and the audit; if the
two differ, this file wins. Placeholders filled: return URL from the integration plan, server IP
checked live on the staging VM on 25 Nov (45.64.107.180).

---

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

7. During the call you shared the time limits for each step. As we could not record them, could you please write them down for us: (a) how long the QR stays valid after the investor downloads it, (b) how long the request ID stays valid, (c) when your system answers "202 accepted", do we call validateQRCode again with the same details, how long should we wait, and how many times may we try?
8. In your Postman collection, the note on fromDate and toDate says they are required for transaction data and should be left blank for summary data (the integration guide lists them as required). If we always send both dates, will the investor go straight to the Detailed statement, or will they still see both Summary and Detailed on your screen?
9. For the message that comes back when the investor finishes, your two guides show different values for "type" (summary or transactions in one, full in the other) and different website addresses (cas-oauth.mfcentral.com and cas.mfcentral.com; the integration guide gives mfc-cas-uat.mfcentral.com for UAT). Could you please confirm the exact values of "type" and the exact address the message comes from, in UAT and in production?
10. For UAT, our return URL is https://ls-redesign.unifolio.in/import/mfc/return, the page that opens it is on https://ls-redesign.unifolio.in, and our server calls will come from the IP address 45.64.107.180. Could you please register or whitelist these, and tell us if anything else is needed from our side?

**C. Testing and documents**

11. Of the eight UAT test PANs (AQQPS7576R appears twice in the list), which ones have KFin folios and which have CAMS folios? And which have each type of transaction (purchase, SIP, redemption, switch, dividend, bonus) and joint holders? We would like to test each case.
12. Could you please share the JSON structure (schema) for both responses, summary and detailed, and the full list of error codes with their meanings? Are error responses plain JSON, or encrypted and signed like the normal responses?

Thank you again for the support. These answers will let us finish our UAT testing quickly.

Best regards,
Ayush Karnawat
Unifolio Team
Keystone Wealthtech Private Limited
