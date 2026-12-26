# casparser 1.5.0 next to 1.3.0, 26 Dec 2026

Code: `leapswitch-redesign` at `f5dac40b`. 81 synthetic statements from the repo and 2 made for this test, read through `parse_cas_pdf_bytes`.
Result: 75 the same (5 of them refused by both, with the same reason), 8 differ. **Do not switch the version alone.**

| Line | 1.3.0 today | 1.5.0, version changed only | Seen in |
|---|---|---|---|
| Bonus units | `BONUS` | new type `BONUS`, unknown to `CAS_TO_CANONICAL`: row skipped with a warning, or `MISC` | `p20_20yr`, `oldcams_p20_20yr`, `err_oversize` (43,713.123 units), both edge files |
| Transmission in | `PURCHASE` | `TRANSMISSION_IN` becomes `MISC`, units not added | `px_14yr` (13,976 units), both edge files |
| Transmission out | `REDEMPTION` | `TRANSMISSION_OUT` becomes `MISC`, units not removed | both edge files |
| "Units Extinguished-Reversed" (units come back) | `PURCHASE` | `REVERSAL`, which our lot rules treat as removing units | `kfin_pk_10yr` (76,316.961 units) |
| `***` notes | dropped by the reader | `MISC` without units: "Skipped transaction" warning | `14_note_0`, both edge files |
| Folio holder name | not in `raw_json` | `folios[].name` in `raw_json`, so in `imports.raw_parser_output` | all 78 readable files |

Import tests (`tests/services/import_`, import routes, SIP statements, TDS, segregation): 853 pass with 1.5.0. With 1.3.0 852 passed and one
stopped on a shared temp folder because both runs went at the same time; its file passes alone (5 of 5). So no test guards any line of the table.

`people.py` uses `extract_pages` and a copied folio pattern from 1.3.0; check both again before an upgrade.
