# P1-c3 Task 0 capture (keys only, no values)

AMFI distributor record (`GET https://www.amfiindia.com/api/distributor-agent?strOpt=ALL&search=<bare ARN>&page=1&pageSize=1`, Referer `https://www.amfiindia.com/locate-distributor`), read 1 Dec 2026. Top level: `data`, `meta`. Record keys (all strings unless noted): `ARN`, `ARNHolderName`, `Address`, `ARNValidFrom`, `ARNValidTill`, `Pin`, `City`, `KYDCompliant`, `EUIN`, `SIF_Validity_From` (null), `SIF_Validity_to` (null), `TelephoneNumber_O`, `TelephoneNumber_R`, `Email`.

Mapping for Task 3: address `Address`, city `City`, pin `Pin`, phone `TelephoneNumber_O` (fall back to `TelephoneNumber_R` when empty), email `Email`, EUIN `EUIN`, valid till `ARNValidTill` (existing parser). SEBI, AMFI members and IRDAI lists (Tasks 6, 7) are captured before those tasks.
