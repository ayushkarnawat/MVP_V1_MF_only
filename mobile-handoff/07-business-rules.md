# 07. Business rules the app must respect

1. **Money is decimal**, end to end.
2. **PAN** is never stored on the device and never shown unmasked; the server stores it encrypted. A PAN belongs to one person system-wide.
3. The **CAS PDF** is kept by the server for 30 days then deleted. The app must not keep a copy after upload, or the statement password at all.
4. One account, one household. Exactly one **Head of Family**. Changing it needs two codes, has a 24-hour undo window and a 7-day lock, and signs everyone out.
5. Members are **detected from the CAS**; relationship and PAN are completed later. Manual add exists.
6. Every account needs a verified **phone and e-mail**.
7. **Consent** is append-only and versioned; a changed text means asking again.
8. **Account deletion** has a 30-day grace period and can be reversed by reactivating.
9. Holdings use **FIFO**; redemption reduces units; tax rules come from the server and some are marked pending accountant sign-off.
10. **Fund Scorer:** seven parts, weights 20, 15, 25, 10, 15, 10, 5; bands Excellent (80+), Good (65+), Average (50+), Below Average (35+), Weak; fewer than 6 peers means no score. Show what the server sends; respect the visibility flag.
11. **Scenarios** that are hypothetical are always labelled so, with the disclaimer.
12. **No advice**: no buy or sell recommendations in copy.
13. Missing is not zero.

Details: the PRDs and `Docs/Calculation-Reference.md`.
