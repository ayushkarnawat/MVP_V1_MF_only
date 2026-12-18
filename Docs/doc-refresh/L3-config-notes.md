# L3 config notes (for the lane report)

File written: `Docs/Configuration-Reference.md`.

Conflicts / unverified:
1. `backend/app/config.py` comments and `main.py::_warn_if_local_file_storage_in_non_dev` still say the S3 file storage is "not yet built"; `S3FileStorage` exists. AWS-era comments (Secrets Manager, Fargate) are stale.
2. Admin flags `tutorial_links`, `monthly_reminder_email`, `news`, `nse_symbol_fill` have no backend reader; news and NSE fill are gated by env `NEWS_ENABLED` / `NSE_SYMBOL_FILL_ENABLED`.
3. `KNOWN_SETTING_KEYS` (gold.*, re.*, metal.rate_chain, assets.*, reminders.family_weekly_cap/sgb_maturity_days/loan_balance_months) and `facts.stale_months` are read with defaults but have no Admin `SettingSpec`, so the Settings page rejects them as `unknown_setting`.
4. `infra/modules/backend` task def lacks Vault/admin/export/unsubscribe/auth-guard env; AWS stack is stale vs. current start-up checks. Scheduler module has 23 `schedule_expression` lines (the crontab header comment still says "11 EventBridge entries").
5. `deploy/leapswitch/.env.example` omits several optional vars (SES_FEEDBACK_TOPIC_ARN, VAULT_INBOX_DOMAIN, VAULT_INBOUND_BUCKET, PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET, NSE_SYMBOL_FILL_ENABLED, SOURCE_CHECK_ENABLED, EXPORT_LOCK_DIR/JOB_DIR, AUTH_GUARD_ENABLED/limits).
6. `admin.unifolio.in` is hard-coded in the Caddyfile.
7. No production env template exists in the repo.
8. Vault key rewrap procedure inferred from `vault_rewrap_keys.py` (calls `rewrap_all` and `rewrap_secrets`); not verified end to end. No PAN key rotation tool found.
9. Not verified: exact Admin flag-approval flow detail for production (read from `settings_admin.py` partially).
