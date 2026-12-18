# Endpoint catalogue (mobile-relevant routes)

Generated from `openapi.json` in this folder, which was exported from the release code (`36a7d8f1`, Alembic 0099). Admin and development-only routes are left out here (they are still in `openapi.json`). **316 operations.**

**Read this before relying on it.** 63 of them have no typed response model in OpenAPI (shown as *untyped*). For those, the response shape is defined by the handler in `backend/app/api/` and by the TypeScript types the web app uses (`frontend/src/features/*/api.ts` and `types.ts`). Request bodies are almost all typed. Schema names below are keys under `components.schemas` in `openapi.json`.

## analytics

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/analytics/fund-scores` | scope |  | `FundScoresPayload` or `app__services__explore__score_card__Unavailable` |
| GET | `/analytics/{scope}` |  |  | `AnalyticsScopeResponse` |
| POST | `/analytics/{scope}/retry` |  |  | `AnalyticsRetryResponse` |
| POST | `/analytics/export/pdf` |  | `AnalyticsExportRequest` | untyped |
| GET | `/analytics/export/payload/{token}` |  |  | untyped |

## assets

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/assets/consent` |  |  | `app__services__assets__consent__ConsentOut` |
| POST | `/assets/consent` |  |  | no body |
| DELETE | `/assets/consent` |  |  | no body |
| GET | `/assets/data-sources` |  |  | list of `DataSourceOut` |
| POST | `/assets/quick-capture` |  | `app__api__real_estate__QuickCaptureIn` | `PropertyResponse` |
| GET | `/assets/reminder-settings` |  |  | `ReminderSettingsResponse` |
| PUT | `/assets/reminder-settings` |  | `ReminderSettingsIn` | `ReminderSettingsResponse` |

## auth

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/auth/signup/email` |  | `SignupEmailBody` | `EmailOtpRequiredResponse` |
| POST | `/auth/email-otp/request` |  | `EmailOtpRequestBody` | `OtpRequestResponse` |
| POST | `/auth/email-otp/verify` |  | `EmailOtpVerifyBody` | `OtpVerifyResponse` or `PhoneRequiredResponse` |
| POST | `/auth/otp/request` |  | `OtpRequestBody` | `OtpRequestResponse` |
| POST | `/auth/otp/verify` |  | `OtpVerifyBody` | `OtpVerifyResponse` or `LinkRequiredResponse` or `PhoneRequiredResponse` or `EmailRequiredResponse` |
| POST | `/auth/oauth/google` |  | `GoogleAuthBody` | `OtpVerifyResponse` or `LinkRequiredResponse` or `PhoneRequiredResponse` |
| POST | `/auth/session/refresh` |  |  | `SessionRefreshResponse` |
| GET | `/auth/me` |  |  | `MeResponse` |
| PATCH | `/auth/me` |  | `UpdateMeBody` | `MeResponse` |
| POST | `/auth/account-deletion` |  | `AccountDeletionBody` | `MeResponse` |
| POST | `/auth/reactivate` |  | `ReactivateBody` | `MeResponse` |
| POST | `/auth/contact-change/request` |  | `ContactChangeRequestBody` | `OtpRequestResponse` |
| POST | `/auth/contact-change/verify` |  | `ContactChangeVerifyBody` | `MeResponse` |
| POST | `/auth/contact-change/reverse` |  | `ContactChangeReverseBody` | untyped |
| POST | `/auth/head-change/start-code` |  | `HeadChangeStartCodeBody` | `OtpRequestResponse` |
| POST | `/auth/head-change/start` |  | `HeadChangeStartBody` | `HeadChangeStartResponse` |
| POST | `/auth/head-change/verify` |  | `HeadChangeVerifyBody` | `HeadChangeStatusResponse` |
| POST | `/auth/head-change/resend` |  | `HeadChangeResendBody` | `HeadChangeResendResponse` |
| POST | `/auth/head-change/complete` |  | `HeadChangeCompleteBody` | `HeadChangeCompleteResponse` |
| POST | `/auth/head-change/cancel` |  |  | `HeadChangeStatusResponse` |
| GET | `/auth/head-change/pending` |  |  | `PendingHeadChangeResponse` |
| GET | `/auth/head-change/preview` | request_id |  | `HeadChangePreviewResponse` |
| POST | `/auth/head-change/undo` |  | `HeadChangeUndoBody` | `HeadChangeUndoResponse` |
| GET | `/auth/head-change/eligibility` |  |  | `HeadChangeEligibilityResponse` |

## cas-imports

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/cas-imports` |  |  | no body |
| GET | `/cas-imports/pending` | member_id |  | `CASPendingResponse` |
| GET | `/cas-imports/cams-link` |  |  | `CASCamsLinkResponse` |
| GET | `/cas-imports/{import_id}` |  |  | `CASImportStatusResponse` |
| PATCH | `/cas-imports/{import_id}/password` |  | `PasswordRetryRequest` | `CASImportStatusResponse` |
| POST | `/cas-imports/request` |  | `CAMSInitiateRequest` | `CAMSInitiateResponse` |
| POST | `/cas-imports/{import_id}/cancel` |  |  | `CASImportStatusResponse` |

## contacts

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/contacts` | member_id |  | list of `ContactOut` |
| POST | `/contacts` |  | `ContactIn` | `ContactOut` |
| GET | `/contacts/suggestions` | member_id |  | untyped |
| GET | `/contacts/suggestions/grouped` | member_id |  | `ContractCContacts` |
| POST | `/contacts/suggestions/dismiss` |  | `DismissSuggestions` | no body |
| POST | `/contacts/from-arn/{arn}` |  |  | untyped |
| GET | `/contacts/lookup` | reg, q |  | `LookupResult` or list of `LookupResult` |
| GET | `/contacts/fund-houses` | member_id |  | list of `EscalationStep` |
| GET | `/contacts/link-targets` | q |  | list of `ContactLinkTarget` |
| GET | `/contacts/link-targets/{contact_id}` |  |  | `ContactLinkTarget` |
| GET | `/contacts/{contact_id}/email-draft` |  |  | untyped |
| PATCH | `/contacts/{contact_id}` |  | `ContactIn` | `ContactOut` |
| DELETE | `/contacts/{contact_id}` |  |  | no body |

## escalation-directory

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/escalation-directory` | kind |  | list of `EscalationDirectoryItem` |

## explore

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/explore/funds/{scheme_id}/scheme-details` |  |  | `SchemeDetails` |
| GET | `/explore/search` | q, limit |  | `SearchResult` |
| GET | `/explore/funds/{scheme_id}/portfolio-fit` | scope |  | `FitResult` or `app__services__explore__fit__Unavailable` |
| GET | `/explore/portfolio-fit/consent` |  |  | `FitConsentOut` |
| POST | `/explore/portfolio-fit/consent` |  | `FitConsentIn` | no body |
| GET | `/explore/funds/{scheme_id}/overview` |  |  | `OverviewResult` |
| GET | `/explore/funds/{scheme_id}/calc-series` |  |  | `CalcSeriesResult` |
| GET | `/explore/watchlist` | scope |  | `WatchlistResult` |
| PUT | `/explore/watchlist/{scheme_id}` |  | `WatchlistIn` | `WatchlistItem` |
| DELETE | `/explore/watchlist/{scheme_id}` |  |  | no body |
| GET | `/explore/home` |  |  | `HomeResult` |
| GET | `/explore/categories` | plan, measure, scope |  | `Categories` |
| GET | `/explore/categories/{key}/funds` | group, q, plan, sort, dir, page, size, scope |  | `CategoryFundList` |
| GET | `/explore/amcs` | plan |  | `Directory` |
| GET | `/explore/amcs/{key}/funds` | plan, sort, dir, page, size, scope |  | `FundList` |
| GET | `/explore/funds` | category, amc, plan, cost_max, size_min, ret3y_min, risk, history_min, sort, dir, page, size, scope |  | `ScreenResult` |
| GET | `/explore/compare` | ids, scope |  | `app__services__explore__compare__CompareResult` |
| GET | `/explore/stocks/{isin}/funds` | plan, scope, page, size |  | `StockFundsResult` |
| GET | `/explore/funds/{scheme_id}/scenarios` |  |  | `ScenarioResult` |
| GET | `/explore/home/portfolio` | scope |  | `HomePortfolioReady` or `HomePortfolioPending` |
| GET | `/explore/funds/{scheme_id}/expense-history` |  |  | `ExpenseHistory` or `app__services__explore__expenses__Unavailable` |
| GET | `/explore/funds/{scheme_id}/months` |  |  | `HoldingsMonths` or `app__services__explore__holdings_changes__Unavailable` |
| GET | `/explore/funds/{scheme_id}/holdings-changes` | month |  | `ChangesResult` or `app__services__explore__holdings_changes__Unavailable` |
| GET | `/explore/funds/{scheme_id}/rolling-stats` | window |  | `RollingStats` or `app__services__explore__rolling_stats__Unavailable` |
| GET | `/explore/funds/{scheme_id}/risk` |  |  | `RiskSection` or `app__services__explore__risk_section__Unavailable` |
| GET | `/explore/funds/{scheme_id}/aum-flows` |  |  | `AumFlows` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/explore/funds/{scheme_id}/manager` |  |  | `ManagerSection` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/explore/funds/{scheme_id}/updates` | kind |  | `FundUpdates` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/explore/funds/{scheme_id}/score` |  |  | `ScoreCard` or `app__services__explore__score_card__Unavailable` |
| GET | `/explore/score/methodology` |  |  | `MethodologyResult` or `MethodologyUnavailable` or `app__services__explore__score_card__Unavailable` |
| GET | `/explore/funds/{scheme_id}/sectors` | months |  | `SectorHistory` or `app__services__explore__sector_history__Unavailable` |
| GET | `/explore/funds/{scheme_id}/similar` | scope |  | `SimilarFundsResult` |
| GET | `/explore/funds/{scheme_id}/growth` | period |  | `GrowthReady` or `PerfUnavailable` |
| GET | `/explore/funds/{scheme_id}/returns` |  |  | `ReturnsTable` or `PerfUnavailable` |

## export

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/export/report` |  | `ExportOptions` | untyped |
| GET | `/export/report/{job_id}` |  |  | untyped |
| DELETE | `/export/report/{job_id}` |  |  | untyped |
| GET | `/export/report/{job_id}/file` |  |  | untyped |

## folio-health

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/folio-health` | member_id, view |  | `FolioHealthOut` |
| POST | `/folio-health/{folio_id}/{check}/submitted` |  |  | no body |
| POST | `/folio-health/{folio_id}/missing/dismiss` |  |  | no body |

## folios

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/folios/{folio_id}/opening-balance` |  | `OpeningBalanceRequest` | `OpeningBalanceResponse` |

## freshness

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/freshness` |  |  | `FreshnessResponse` |

## fund-page

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/fund-page/{scheme_id}/summary` | scope |  | `SummaryResponse` |
| GET | `/fund-page/{scheme_id}/folios/{folio_id}/number` |  |  | `FolioNumberResponse` |
| GET | `/fund-page/{scheme_id}/performance` | period |  | `PerformanceResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/returns` | mode, scope |  | `ReturnsResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/risk` |  |  | `RiskResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/portfolio-composition` |  |  | `CompositionResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/holdings` |  |  | `HoldingsListResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/manager` |  |  | `ManagerResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/peers/series` | period |  | `CategorySeriesResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/peers/returns` |  |  | `CategoryReturnsResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/peers/rolling` | window |  | `RollingResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/peers/period-returns` | period |  | `PeerPeriodReturnsResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/peers/scatter` |  |  | `ScatterResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/overlap` | scope |  | `FundOverlapResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/overlap/{other_scheme_id}` | scope |  | `FundComparisonResponse` or `app__services__fund_page__schemas__Unavailable` |
| GET | `/fund-page/{scheme_id}/insights` | scope |  | `InsightsResponse` |

## funds

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/funds/{scheme_id}/notes` |  |  | untyped |
| GET | `/funds/{scheme_id}/nav-history` | period |  | `SchemeNavHistoryResponse` |

## gold

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/gold/dashboard` | scope |  | `app__api__gold__Dashboard` |
| GET | `/gold/holdings/{id}` |  |  | `HoldingResponse` |
| PATCH | `/gold/holdings/{id}` |  | `HoldingPatch` | `HoldingResponse` |
| POST | `/gold/holdings` |  | `HoldingIn` | `HoldingResponse` |
| POST | `/gold/holdings/{id}/price-override` |  | `PriceOverrideIn` | `HoldingResponse` |
| GET | `/gold/holdings/{id}/reminders` |  |  | `RemindersResponse` |
| POST | `/gold/holdings/{id}/reminders` |  | `ReminderIn` | `RemindersResponse` |
| GET | `/gold/past` | scope |  | `app__api__gold__PastResponse` |
| GET | `/gold/sgb-series` | q |  | `SeriesResponse` |
| POST | `/gold/holdings/{id}/payment-correction` |  | `PaymentCorrectionIn` | `HoldingResponse` |
| GET | `/gold/benchmark` | scope |  | `BenchmarkResponse` |
| POST | `/gold/quick-capture` |  | `app__api__gold__QuickCaptureIn` | `HoldingResponse` |
| GET | `/gold/rough-prompts` | member_id |  | `RoughPromptsResponse` |
| POST | `/gold/rough-refine` |  | `RoughRefineIn` | `RoughPromptsResponse` |
| POST | `/gold/locker` |  | `LockerIn` | `LockerResponse` |
| GET | `/gold/schemes` | q |  | `SchemesResponse` |
| GET | `/gold/holdings/{id}/splits` |  |  | `SplitsResponse` |
| POST | `/gold/holdings/{id}/splits/confirm` |  | `SplitConfirmIn` | `SplitsResponse` |

## health

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/health` |  |  | untyped |

## household (holdings, home, portfolio, journal, assets)

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/household/aggregate/tax-gains` | tax_year |  | `TaxGainsOut` |
| GET | `/household-members/{member_id}/tax-gains` | tax_year |  | `TaxGainsOut` |
| PUT | `/household-members/{member_id}/tax-profile` |  | `TaxProfileInput` | `TaxProfileView` |
| GET | `/household-members/{member_id}/cas-imports` |  |  | list of `CASImportStatusResponse` |
| GET | `/household-members/{member_id}/coverage-gaps` |  |  | list of `CoverageGapItemResponse` |
| POST | `/household-members` |  | `HouseholdMemberCreate` | `HouseholdMemberResponse` |
| GET | `/household-members` |  |  | list of `HouseholdMemberResponse` |
| PUT | `/household-members/{member_id}/profile` |  | `MemberProfileRequest` | `HouseholdMemberResponse` |
| POST | `/household-members/{member_id}/merge-into/{target_id}` |  |  | untyped |
| DELETE | `/household-members/{member_id}/portfolio` | remove_member |  | `DeleteImportResponse` |
| GET | `/household-members/{member_id}/holdings` |  |  | `MemberHoldingsResponse` |
| GET | `/household-members/{member_id}/distributor-comparison` |  |  | list of `DistributorPortfolioRow` |
| GET | `/household-members/{member_id}/allocation` |  |  | `AllocationSummary` |
| GET | `/household-members/{member_id}/sips` | include_stopped |  | list of `SipRow` |
| GET | `/household-members/{member_id}/sips/monthly` | year, month |  | list of `SipMonthlyRow` |
| GET | `/household-members/{member_id}/cash-flow` |  |  | list of `CashFlowEntry` |
| GET | `/household-members/{member_id}/snapshots` |  |  | list of `SnapshotRow` |
| GET | `/household-members/{member_id}/snapshots/{month}` |  |  | `MonthDetail` |
| GET | `/household/aggregate/snapshots/{month}` |  |  | `MonthDetail` |
| GET | `/household/aggregate/holdings` |  |  | `AggregateHoldingsResponse` |
| GET | `/household/aggregate/distributor-comparison` |  |  | `AggregateDistributorComparisonResponse` |
| GET | `/household/aggregate/allocation` |  |  | `AggregateAllocationResponse` |
| GET | `/household/aggregate/sips` | include_stopped |  | `AggregateSipsResponse` |
| GET | `/household/aggregate/sips/monthly` | year, month |  | `AggregateSipsMonthlyResponse` |
| GET | `/household/aggregate/cash-flow` |  |  | `AggregateCashFlowResponse` |
| GET | `/household/aggregate/snapshots` |  |  | `AggregateSnapshotsResponse` |
| GET | `/household/aggregate/home/summary` |  |  | `WealthSummaryResponse` |
| GET | `/household-members/{member_id}/home/summary` |  |  | `WealthSummaryResponse` |
| GET | `/household/aggregate/home/wealth-series` | period, from, to, benchmark, benchmarks |  | `WealthSeriesResponse` |
| GET | `/household-members/{member_id}/home/wealth-series` | period, from, to, benchmark, benchmarks |  | `WealthSeriesResponse` |
| GET | `/household/aggregate/home/allocation` |  |  | `AllocationResponse` |
| GET | `/household-members/{member_id}/home/allocation` |  |  | `AllocationResponse` |
| GET | `/household/aggregate/home/movers` | by, all |  | `MoversResponse` or `MoversAllResponse` |
| GET | `/household-members/{member_id}/home/movers` | by, all |  | `MoversResponse` or `MoversAllResponse` |
| GET | `/household/aggregate/home/worth-a-look` |  |  | `WorthResponse` |
| GET | `/household-members/{member_id}/home/worth-a-look` |  |  | `WorthResponse` |
| GET | `/household/aggregate/home/benchmarks` |  |  | `BenchmarksResponse` |
| GET | `/household-members/{member_id}/home/benchmarks` |  |  | `BenchmarksResponse` |
| GET | `/household/aggregate/home/news` |  |  | `NewsResponse` |
| GET | `/household-members/{member_id}/home/news` |  |  | `NewsResponse` |
| GET | `/household/aggregate/portfolio-allocation` |  |  | `WealthPortfolioAllocationResponse` |
| GET | `/household-members/{member_id}/portfolio-allocation` |  |  | `WealthPortfolioAllocationResponse` |
| GET | `/household/aggregate/portfolio-summary` |  |  | `PortfolioSummaryResponse` |
| GET | `/household-members/{member_id}/portfolio-summary` |  |  | `PortfolioSummaryResponse` |
| GET | `/household/aggregate/portfolio-value-series` | days |  | `PortfolioValueSeriesResponse` |
| GET | `/household-members/{member_id}/portfolio-value-series` | days |  | `PortfolioValueSeriesResponse` |
| GET | `/household/aggregate/portfolio-insights` | include |  | `PortfolioInsightsResponse` |
| GET | `/household-members/{member_id}/portfolio-insights` | include |  | `PortfolioInsightsResponse` |
| GET | `/household/aggregate/fund-xray` |  |  | `FundXrayResponse` |
| GET | `/household-members/{member_id}/fund-xray` |  |  | `FundXrayResponse` |
| GET | `/household/search-index` |  |  | `SearchIndexResponse` |

## imports

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/imports/history` |  |  | list of `HouseholdImportHistoryItem` |
| GET | `/imports/{import_id}/new-funds` |  |  | list of `NewFundOut` |
| DELETE | `/imports/{import_id}` | scope |  | `DeleteImportResponse` |
| POST | `/imports/parse` |  | `Body_parse_import_imports_parse_post` (multipart) | `ImportPreviewResponse` |
| POST | `/imports/confirm` |  | `ImportConfirmRequest` | `ImportConfirmResponse` |
| POST | `/imports/sessions/{session_id}/discard` |  |  | no body |
| POST | `/imports/sessions/{session_id}/resolve-add-as-family` |  |  | `ImportPreviewResponse` |
| POST | `/imports/sessions/{session_id}/resolve-name` |  | `ResolveNameRequest` | `ImportPreviewResponse` |
| POST | `/imports/sessions/{session_id}/resolve-self` |  | `ResolveSelfRequest` | `ImportPreviewResponse` |
| POST | `/imports/sessions/{session_id}/resolve-pan` |  | `ResolvePanRequest` | `ImportPreviewResponse` |
| POST | `/imports/sessions/{session_id}/resolve-same-person` |  | `ResolveSamePersonRequest` | `ImportPreviewResponse` |
| POST | `/imports/sessions/{session_id}/acknowledge` |  | `AcknowledgeRequest` | `ImportPreviewResponse` |

## journal

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/journal/notes` | q, view, type_key, custom_type_id, tag, member_id, kind, target_id, date_from, date_to |  | untyped |
| POST | `/journal/notes` |  | `CreateNote` | untyped |
| GET | `/journal/notes/{note_id}` | trash |  | untyped |
| PUT | `/journal/notes/{note_id}` |  | `SaveNote` | untyped |
| DELETE | `/journal/notes/{note_id}` |  |  | no body |
| POST | `/journal/notes/{note_id}/restore` |  |  | untyped |
| POST | `/journal/notes/{note_id}/pin` |  | `Pin` | untyped |
| POST | `/journal/notes/{note_id}/review/snooze` |  | `Snooze` | untyped |
| POST | `/journal/notes/{note_id}/follow-up` |  |  | untyped |
| GET | `/journal/notes/{note_id}/versions` |  |  | untyped |
| POST | `/journal/notes/{note_id}/versions/{version}/restore` |  | `ExpectedVersion` | untyped |
| GET | `/journal/types` |  |  | untyped |
| POST | `/journal/types` |  | `NewType` | untyped |
| PUT | `/journal/types/{type_id}` |  | `ChangeType` | untyped |
| POST | `/journal/types/{type_id}/archive` |  |  | untyped |
| POST | `/journal/types/{type_id}/merge` |  | `MergeType` | untyped |
| GET | `/journal/templates/{type_key}` | custom_type_id |  | untyped |
| GET | `/journal/collections` |  |  | untyped |
| POST | `/journal/collections` |  | `NewCollection` | untyped |
| POST | `/journal/collections/reorder` |  | `CollectionOrder` | no body |
| GET | `/journal/collections/{collection_id}/notes` |  |  | untyped |
| DELETE | `/journal/collections/{collection_id}` |  |  | no body |
| GET | `/journal/backlinks` | kind, id |  | untyped |
| GET | `/journal/worth-noting` | member_id, limit |  | untyped |
| POST | `/journal/events/{event_id}/dismiss` |  |  | no body |
| POST | `/journal/events/{event_id}/draft` |  |  | untyped |
| GET | `/journal/timeline` | member_id |  | untyped |
| POST | `/journal/fund-blocks` |  | `FundBlock` | untyped |
| POST | `/journal/fund-blocks/today` |  | `TodayBlock` | untyped |
| GET | `/journal/context` | scheme_id, member_id |  | untyped |
| GET | `/journal/notes/{note_id}/attachments` |  |  | untyped |
| POST | `/journal/notes/{note_id}/attachments` |  | `Body_upload_attachment_journal_notes__note_id__attachments_post` (multipart) | untyped |
| GET | `/journal/notes/{note_id}/attachments/{stored_object_id}` |  |  | untyped |
| DELETE | `/journal/notes/{note_id}/attachments/{stored_object_id}` |  |  | no body |

## legal

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/legal/documents` |  |  | list of `LegalDocumentOut` |
| POST | `/legal/consents` |  | `ReconsentBody` | `ReconsentResponse` |
| GET | `/legal/consents/me` |  |  | list of `MyConsentOut` |

## loans

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/loans/solve` |  | `LoanSolveIn` | `LoanTermsView` |

## metals

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/metals/rates` | metal, purity, from, to |  | `RatesResponse` |

## notifications

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/notifications/ses-feedback` |  |  | untyped |
| GET | `/notifications` | unread, kind, limit |  | list of `NotificationOut` |
| GET | `/notifications/unread-count` |  |  | untyped |
| POST | `/notifications/read-all` |  |  | untyped |
| POST | `/notifications/{id}/read` |  |  | no body |
| GET | `/notifications/preferences` |  |  | `PreferencesOut` |
| PUT | `/notifications/preferences` |  | `PreferencesIn` | `PreferencesOut` |
| GET | `/notifications/unsubscribe/{token}` |  |  | untyped |
| POST | `/notifications/unsubscribe/{token}` |  |  | untyped |

## places

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/places/pin/{pin}` |  |  | `PinInfo` |

## real-estate

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/real-estate/stamp-duty` | state_code, property_kind, area_kind, buyer_kind, price, rr_value, on |  | `StampDutyEstimate` |
| GET | `/real-estate/dashboard` | scope |  | `app__api__real_estate__Dashboard` |
| GET | `/real-estate/estimate` | pin, type, anchor_value, anchor_date |  | `EstimateResponse` |
| GET | `/real-estate/properties/duplicates` | pin, type, price, member_ids |  | `DuplicatePropertiesResponse` |
| GET | `/real-estate/properties/{id}` |  |  | `PropertyResponse` |
| PATCH | `/real-estate/properties/{id}` |  | `PropertyPatch` | `PropertyResponse` |
| POST | `/real-estate/properties` |  | `PropertyIn` | `PropertyResponse` |
| POST | `/real-estate/properties/{id}/valuations` |  | `PropertyValueIn` | `PropertyResponse` |
| GET | `/real-estate/properties/{id}/growth` |  |  | `GrowthResponse` |
| POST | `/real-estate/properties/{id}/loan` |  | `LoanIn` | `LoanView` |
| POST | `/real-estate/properties/{id}/rent` |  | `RentIn` | `RentResponse` |
| POST | `/real-estate/properties/{id}/rent-check` |  | `RentCheckIn` | `RentResponse` |
| GET | `/real-estate/past` | scope |  | `app__api__real_estate__PastResponse` |
| GET | `/real-estate/properties/{id}/ready-reckoner` | zone_code |  | `ReadyReckonerResponse` |
| POST | `/real-estate/properties/{id}/ready-reckoner` |  | `ReadyReckonerIn` | `ReadyReckonerResponse` |
| POST | `/real-estate/properties/{id}/ready-reckoner/use` |  | `ReadyReckonerUseIn` | `PropertyResponse` |
| PATCH | `/real-estate/properties/{id}/loan/{loan_id}` |  | `LoanPatch` | `LoanView` |
| DELETE | `/real-estate/properties/{id}/loan/{loan_id}` |  |  | no body |
| GET | `/real-estate/properties/{id}/reminders` |  |  | `PropertyRemindersResponse` |

## reminders

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/reminders/settings` |  |  | `ReminderSettingsOut` |
| PUT | `/reminders/members/{member_id}` |  | `ReminderSwitch` | no body |

## reports

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/reports` |  | `ReportRequest` | untyped |
| GET | `/reports/jobs/{job_id}` |  |  | untyped |
| DELETE | `/reports/jobs/{job_id}` |  |  | untyped |
| GET | `/reports/jobs/{job_id}/file` |  |  | untyped |
| GET | `/reports/jobs/{job_id}/document` |  |  | untyped |
| PATCH | `/reports/{document_id}` |  | `RenameRequest` | untyped |
| POST | `/reports/{document_id}/again` |  |  | untyped |

## scenarios

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/scenarios` | curated |  | list of `ScenarioSummaryRow` |
| GET | `/scenarios/{scenario_id}/results` | member_id, rate_pp |  | `ScenarioResultRow` |

## site-banner

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/site-banner` |  |  | untyped |

## tax-gains

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/tax-gains/years` |  |  | `TaxYearsOut` |

## tax-profiles

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/tax-profiles` |  |  | `ProfilesResponse` |

## vault

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| GET | `/vault/consents` | document_type |  | list of `app__api__vault__ConsentOut` |
| POST | `/vault/consent` |  | `ConsentIn` | no body |
| GET | `/vault/consent/status` |  |  | `ConsentStatusOut` |
| POST | `/vault/consent/withdraw` |  | `WithdrawIn` | `ConsentStatusOut` |
| POST | `/vault/consent/delete-now` |  |  | untyped |
| POST | `/vault/upload/read` |  | `Body_read_upload_vault_upload_read_post` (multipart) | `UploadReadingOut` |
| POST | `/vault/upload` |  | `Body_upload_vault_upload_post` (multipart) | `VaultDocumentOut` |
| GET | `/vault/documents` | member_id, view, kind, fund, year, q |  | list of `VaultDocumentOut` |
| GET | `/vault/documents/{document_id}/file` | download |  | untyped |
| POST | `/vault/documents/{document_id}/assign` |  | `AssignIn` | `VaultDocumentOut` |
| POST | `/vault/documents/{document_id}/unlock` |  | `UnlockIn` | `VaultDocumentOut` |
| DELETE | `/vault/documents/{document_id}` |  |  | no body |
| POST | `/vault/documents/delete` |  | `DeleteIn` | untyped |
| GET | `/vault/storage` |  |  | `StorageSummary` |
| GET | `/vault/by-folio` | member_id |  | `ByFolioOut` |
| GET | `/vault/request-plan` | member_id, folio_id |  | `RequestPlan` |
| POST | `/vault/requests` |  | `RequestIn` | `RequestOut` |
| GET | `/vault/requests` | open |  | list of `RequestOut` |
| DELETE | `/vault/requests/{request_id}` |  |  | no body |
| GET | `/vault/inbox` |  |  | `InboxOut` |
| PUT | `/vault/inbox` |  | `InboxIn` | `InboxOut` |
| POST | `/vault/inbox` |  | `InboxIn` | `InboxOut` |
| POST | `/vault/inbox/rotate` |  |  | `InboxOut` |
| GET | `/vault/inbox/items/{item_id}/why` |  |  | untyped |
| GET | `/vault/inbox/items/{item_id}/cas-file` |  |  | untyped |
| POST | `/vault/inbox/items/{item_id}/unlock` |  | `UnlockIn` | `InboxItemOut` |
| POST | `/vault/inbox/items/{item_id}/dismiss` |  |  | no body |
| GET | `/vault/passwords` |  |  | list of `RememberedOut` |
| DELETE | `/vault/passwords/{password_id}` |  |  | no body |
| POST | `/vault/inbox/items/{item_id}/assign` |  | `AssignIn` | `VaultDocumentOut` |

## what-if

| Method | Path | Query parameters | Request | Response |
|---|---|---|---|---|
| POST | `/what-if` |  | `WhatIfRequest` | `WhatIfResult` |
| GET | `/what-if/funds` | q, limit |  | untyped |
| POST | `/what-if/save` |  | `SaveWhatIf` | untyped |
| POST | `/what-if/report` |  | `WhatIfReportRequest` | untyped |
