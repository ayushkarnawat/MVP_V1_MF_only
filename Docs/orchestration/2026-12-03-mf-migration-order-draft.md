# DRAFT: migration numbers for the MF merge

Head today: 0054. 14 new files across the lanes (the earlier count of 13 missed the Folio health one). Numbers are provisional until merge; other programs share this list (mf-migration-ledger.md).

| No. | File | Why here |
|---|---|---|
| 0055 | p1_0a_settings_flags | no dependencies |
| 0056 | p1_0a_source_checks | no dependencies |
| 0057 | p1_0a_notifications | users, members |
| 0058 | p1_0a_stored_objects | users, members; Journal and Vault need it |
| 0059 | p1_0b_source_layer | alters folios, transactions |
| 0060 | p1ad1_admin_core | admin tables |
| 0061 | p1ad1_security_fixes | after 0060 |
| 0062 | p1_c3_contacts | alters arn_directory, users |
| 0063 | p1b_folio_health_and_reminder_columns | alters folios, household_members; no column overlaps 0059 |
| 0064 | p1ad2_admin_modules | needs admin tables and notification_deliveries |
| 0065 | p1c2_journal | needs stored_objects |
| 0066 | p2a_tax_tables | needs admin_users |
| 0067 | p2a_tax_rules_seed_2026_27 | after 0066 |
| 0068 | p2_b2_vault | needs stored_objects, folios |

Added 3 Dec: p2_b2_vault_consent_wording (0069, after 0068), 15 files in all.

At each step: set down_revision to the previous number, then set the head value in tests/test_migrations.py once at the end. Use the version of each file from the merged tree (Vault also changed p1_0a_stored_objects).
