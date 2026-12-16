# Maharashtra (Pune) stamp duty: what is verified and what is not (16 Dec 2026)

Purpose: the input for C2-7 (stamp-duty rule source, migration 0099). Rule from the owner: no rate is ever guessed; Delhi stays "no_rules". The owner pasted a chat-bot table with no source; it was rejected. These findings come from government documents read on 16 Dec 2026.

## VERIFIED from official documents
1. **Base duty, Article 25(b), Schedule I, Maharashtra Stamp Act 1958 (text as on 8 Apr 2025, from the state's published Act PDF, `cdnbbsr.s3waas.gov.in/.../20251113533056908.pdf`; an older IGR copy is at `igrmaharashtra.gov.in/SB_PUBLICATION/DATA/Schedule/_STAMP_ACT amended 03.6.2022.pdf`, sections only):**
   - (i) within a Municipal Corporation (Pune is one) or an urban area not in (ii): **5%** of market value.
   - (ii) Municipal Council, Nagar Panchayat, rural area inside the MMRDA region or Influence Areas: **5%**.
   - (iii) Gram Panchayat or other area: **4%**.
   - Amended from 4% / 4% / 3% by Mah. 59 of 2017. The Act text does not give the date it took effect; Article 25(b) is not in the "Pune, Thane, Nagpur, Navi Mumbai" special sub-clause (that one concerns another article).
2. **Women's concession, Revenue and Forest Department Order No. Mudrank-2021/UOR.12/CR.1071M-1 dated 31 Mar 2021 (copy at `cdn.taxguru.in/wp-content/uploads/2021/04/Stamp-Duty-Concession-for-Womens-31-03-2021.pdf`):** reduces the Article 25(b) duty by **1 percentage point from 1 Apr 2021** on a conveyance or agreement to sell of a residential unit where **the woman or women are the ONLY purchasers**. A joint purchase with a man does not qualify. The order's 15-year no-sale-to-a-male condition was later removed (reported May 2023; secondary sources only).

## NOT verified from an official document (secondary sources only)
3. **Metro cess, 1% surcharge** on sale, gift and usufructuary-mortgage instruments in the Mumbai Metropolitan Region and the Pune, Pimpri-Chinchwad and Nagpur municipal corporations. Law-firm note (AZB, 21 Apr 2022) cites notifications of 21 Aug 2015 and 17 Dec 2018; in abeyance 1 Apr 2020 to 31 Mar 2022; applies again from **1 Apr 2022**. Search results point to section 149B of the Maharashtra Municipal Corporations Act; the operative text was not read.
4. **A further 1% "local body tax" for Pune** is claimed by some sources (giving 7% for men, 6% for women) and described as the same 1% as the metro cess by others (giving 6% and 5%). **Open question, one percentage point either way.**
5. Registration fee: 1%, capped at 30,000 rupees above 30 lakh (not stamp duty; not needed for the app's stamp-duty line).

## Recommendation for C2-7 (owner to approve)
- Support **Pune purchases dated on or after 1 Apr 2022 only** (every component dated); earlier dates return "not loaded; enter yours".
- Components: base 5% (official) plus metro cess 1% (government notification, via secondary source) plus the 4. item only after confirmation; women's sole-purchaser concession minus 1 point (official) for residential units only.
- **Do not ship the Pune total until item 4 is confirmed.** Cheapest confirmation: a real registered Pune sale deed or the e-SARITA/GRAS payment receipt (it lists each component), or the IGR Maharashtra stamp-duty calculator, or one line from the CA. Until then Pune stays "not loaded; enter yours".
- Mark every stored rule with its source and effective date; the "needs sign-off" rows stay disabled.
