# MF New Features: new wording for your approval

> Every string below is **not drawn in any mockup** and is marked `NEW_` in its copy file (a copy file is one place; a change is one edit). **Owner decision 1 Dec 2026: approved as written (plan default).** A later change to any string is one edit in its copy file. Rules applied by the workers: plain words, no emojis, no "pp", no gendered words, no advice wording. Gathered by Claude on 1 Dec from the merged front end (`batch/fe-all`); strings flagged other ways (comments in the notifications, folio health, overview and X-Ray copy files) are not in this list yet and will be added when those screens are checked.

| Screen | Copy file | Count |
|---|---|---|
| Admin: Admins screen (no mockup) | `admin/features/admins/adminsCopy.ts` | 34 |
| Admin: Audit log | `admin/features/audit/auditCopy.ts` | 6 |
| Admin: Feature flags | `admin/features/flags/flagsCopy.ts` | 7 |
| Admin: Jobs | `admin/features/jobs/jobsCopy.ts` | 18 |
| Admin: MF Central | `admin/features/mf-central/mfCentralCopy.ts` | 19 |
| Admin: Data pipelines | `admin/features/pipelines/pipelinesCopy.ts` | 11 |
| Admin: Data quality | `admin/features/quality/qualityCopy.ts` | 11 |
| Admin: Reference data | `admin/features/reference/referenceCopy.ts` | 7 |
| Admin: Stored results | `admin/features/results/resultsCopy.ts` | 20 |
| Admin: Settings and tax rules | `admin/features/settings/settingsCopy.ts` | 6 |
| Admin: Settings and tax rules | `admin/features/settings/taxRulesCopy.ts` | 8 |
| Admin: Sign-in (email code only) | `admin/features/sign-in/signInCopy.ts` | 9 |
| Admin: Source checks | `admin/features/sources/sourcesCopy.ts` | 8 |
| Admin: Today | `admin/features/today/todayCopy.ts` | 3 |
| Contacts | `features/contacts/contactsCopy.ts` | 9 |
| Journal | `features/journal/journalCopy.ts` | 21 |
| Freshness | `lib/freshness/freshnessCopy.ts` | 1 |

## Admin: Admins screen (no mockup)
`admin/features/admins/adminsCopy.ts`

| Key | Text |
|---|---|
| `NEW_title` | Admins |
| `NEW_subtitle` | Staff accounts, roles and active sessions. |
| `NEW_inviteAdmin` | Invite admin |
| `NEW_name` | Name |
| `NEW_email` | Email address |
| `NEW_role` | Role |
| `NEW_owner` | Owner |
| `NEW_ops` | Ops |
| `NEW_support` | Support |
| `NEW_reviewer` | Reviewer |
| `NEW_active` | Active |
| `NEW_invited` | Invited |
| `NEW_deactivated` | Deactivated |
| `NEW_neverSignedIn` | Not signed in yet |
| `NEW_noSessions` | No active sessions |
| `NEW_viewSessions` | View sessions |
| `NEW_started` | Started |
| `NEW_lastSeen` | Last seen |
| `NEW_address` | Address |
| `NEW_endSession` | End session |
| `NEW_changeRole` | Change role |
| `NEW_deactivate` | Deactivate |
| `NEW_resetSecondFactor` | Reset second factor |
| `NEW_reason` | Reason |
| `NEW_reasonRequired` | Enter a reason for this change. |
| `NEW_confirm` | Confirm |
| `NEW_sendInvite` | Send invite |
| `NEW_cancel` | Cancel |
| `NEW_close` | Close |
| `NEW_lastOwner` | Last active Owner |
| `NEW_ownerEmailNotice` | Every active Owner is emailed when an admin is added or a role changes. |
| `NEW_noAccess` | You do not have permission to manage admins. |
| `NEW_empty` | No admin accounts to show. |
| `NEW_changeFailed` | This change could not be saved. Try again. |

## Admin: Audit log
`admin/features/audit/auditCopy.ts`

| Key | Text |
|---|---|
| `NEW_last7Days` | Last 7 days |
| `NEW_empty` | No audit entries match these filters. |
| `NEW_loading` | Loading audit log… |
| `NEW_more` | Show more |
| `NEW_sessionOneMinute` | Your session ends in 1 minute |
| `staySignedIn` | Stay signed in |

## Admin: Feature flags
`admin/features/flags/flagsCopy.ts`

| Key | Text |
|---|---|
| `NEW_reason` | Reason |
| `NEW_secondOwnerCode` | Second Owner's confirmation code |
| `NEW_confirm` | Confirm |
| `NEW_cancel` | Cancel |
| `NEW_saved` | Flag change recorded. |
| `NEW_error` | Could not record this flag change. Try again. |
| `productionNote` | Turning a flag on in Production asks for a reason and a second Owner's confirmation code. The flag change is written to the audit log. |

## Admin: Jobs
`admin/features/jobs/jobsCopy.ts`

| Key | Text |
|---|---|
| `NEW_drift` | The crontab on the VM differs from this list. |
| `NEW_notChecked` | The crontab on the VM has not been checked yet. |
| `NEW_missing` | Missing from the crontab |
| `NEW_extra` | Only in the crontab |
| `NEW_scheduleDiffers` | Different schedule |
| `NEW_reason` | Reason |
| `NEW_dryRun` | Dry run |
| `NEW_cancel` | Cancel |
| `NEW_close` | Close |
| `NEW_runHistory` | Run history |
| `NEW_alreadyRunning` | This job is already running. Wait for it to finish. |
| `NEW_reasonRequired` | Enter a reason for this run. |
| `NEW_invalidParameters` | Check the job parameters. |
| `NEW_batchSize` | Batch size |
| `NEW_notify` | Send a notice |
| `NEW_source` | Source |
| `NEW_alpha` | Alpha |
| `NEW_beacon` | Beacon |

## Admin: MF Central
`admin/features/mf-central/mfCentralCopy.ts`

| Key | Text |
|---|---|
| `NEW_title` | MF Central |
| `NEW_subtitle` | Usage and the current fetch limits. |
| `NEW_used` | Hits used |
| `NEW_limit` | Contract limit |
| `NEW_percent` | Contract used |
| `NEW_byDay` | Hits by day |
| `NEW_byMember` | Hits by member |
| `NEW_policy` | Current policy |
| `NEW_day` | Day |
| `NEW_member` | Member |
| `NEW_hits` | Hits |
| `NEW_memberPulls` | Pulls per member |
| `NEW_memberPeriod` | Member period (days) |
| `NEW_familyPulls` | Pulls per family per month |
| `NEW_reserve` | Reserve |
| `NEW_yearStart` | Contract year starts |
| `NEW_empty` | No MF Central hits yet. |
| `NEW_error` | Could not load MF Central usage. Try again. |
| `NEW_retry` | Retry |

## Admin: Data pipelines
`admin/features/pipelines/pipelinesCopy.ts`

| Key | Text |
|---|---|
| `NEW_reason` | Reason |
| `NEW_confirm` | Confirm |
| `NEW_cancel` | Cancel |
| `NEW_undoTitle` | Undo this intake |
| `NEW_chooseTitle` | Choose the fund house and month |
| `NEW_house` | Fund house |
| `NEW_period` | Month |
| `NEW_uploadError` | Use a PDF, XLS, XLSX or ZIP file up to 25 MB. |
| `NEW_notAvailable` | Data pipelines are not available yet. |
| `NEW_undoClosed` | The 30-day undo window has closed. |
| `undoNote` | stays available for 30 days and removes exactly the rows this file wrote. |

## Admin: Data quality
`admin/features/quality/qualityCopy.ts`

| Key | Text |
|---|---|
| `NEW_empty` | Nothing needs a check. |
| `NEW_resolveTitle` | Resolve this difference |
| `NEW_reason` | Reason |
| `NEW_add` | Add |
| `NEW_link` | Link |
| `NEW_discard` | Discard |
| `NEW_cancel` | Cancel |
| `NEW_save` | Save resolution |
| `NEW_saved` | Difference resolved. |
| `NEW_error` | Could not resolve this difference. Try again. |
| `seen` | Seen |

## Admin: Reference data
`admin/features/reference/referenceCopy.ts`

| Key | Text |
|---|---|
| `NEW_reason` | Reason |
| `NEW_confirm` | Confirm |
| `NEW_cancel` | Cancel |
| `NEW_saved` | Reference review recorded. |
| `NEW_error` | Could not record this reference review. Try again. |
| `NEW_empty` | No rows in this view. |
| `publishNote` | Nothing reaches the Contacts page until it is verified. Each row shows users \"checked on\" with this date. |

## Admin: Stored results
`admin/features/results/resultsCopy.ts`

| Key | Text |
|---|---|
| `NEW_title` | Stored results |
| `NEW_subtitle` | Rebuild stored portfolio results and check work that has stopped. |
| `NEW_rebuild` | Rebuild results |
| `NEW_scope` | Scope |
| `NEW_all` | All families |
| `NEW_family` | One family |
| `NEW_account` | Account ID |
| `NEW_reason` | Reason |
| `NEW_confirm` | Confirm |
| `NEW_cancel` | Cancel |
| `NEW_progress` | Rebuild progress |
| `NEW_done` | Done |
| `NEW_failed` | Failed |
| `NEW_skipped` | Skipped |
| `NEW_stuck` | Stuck work |
| `NEW_release` | Release |
| `NEW_stuckEmpty` | No stuck work. |
| `NEW_running` | Running |
| `NEW_summary` | Summary |
| `NEW_claimed` | This family already has a rebuild in progress. |

## Admin: Settings and tax rules
`admin/features/settings/settingsCopy.ts`

| Key | Text |
|---|---|
| `NEW_mfcWindow` | MF Central refresh window (days) |
| `NEW_invalid` | Enter a value in range, a date today or later, and a reason. |
| `NEW_saved` | Change scheduled. |
| `NEW_error` | Could not schedule this change. Try again. |
| `cancel` | Cancel |
| `NEW_mfcWindow` | MF Central refresh window (days) |

## Admin: Settings and tax rules
`admin/features/settings/taxRulesCopy.ts`

| Key | Text |
|---|---|
| `NEW_notAvailable` | Tax rules are not available yet. |
| `NEW_reason` | Reason |
| `NEW_confirm` | Confirm |
| `NEW_cancel` | Cancel |
| `NEW_ownDraft` | The person who drafted this version cannot approve it. |
| `NEW_saved` | Review recorded. |
| `NEW_error` | Could not record this review. Try again. |
| `sendBack` | Send back with a note |

## Admin: Sign-in (email code only)
`admin/features/sign-in/signInCopy.ts`

| Key | Text |
|---|---|
| `NEW_emailStep` | Email address |
| `NEW_emailLabel` | Staff email address |
| `NEW_requestCode` | Send email code |
| `NEW_codeSent` | Email code sent to |
| `NEW_codeLabel` | 6-digit code from your email |
| `NEW_codeHint` | Enter the code sent to your email. Five wrong tries lock the account for 15 minutes. |
| `NEW_wrongCode` | That code is not right. Try again. |
| `NEW_locked` | Five wrong tries have locked the account for 15 minutes. Try again later. |
| `footnote` | Sessions end after 30 minutes without activity and after 8 hours in all. Sign-ins are recorded in the audit log, with the address they came from. |

## Admin: Source checks
`admin/features/sources/sourcesCopy.ts`

| Key | Text |
|---|---|
| `NEW_reason` | Reason |
| `NEW_confirm` | Confirm |
| `NEW_cancel` | Cancel |
| `NEW_ackTitle` | Mark this source as known |
| `NEW_checkTitle` | Queue a source check |
| `NEW_queued` | Source check queued. |
| `NEW_known` | Source marked as known. |
| `emailsBody` | A change is emailed once when first seen, listed in the Monday reminder while it lasts, and emailed once more when it is resolved. Updating the address here resolves it. |

## Admin: Today
`admin/features/today/todayCopy.ts`

| Key | Text |
|---|---|
| `NEW_noNeeds` | Nothing needs a person today. |
| `NEW_couldNotRead` | Could not be read |
| `NEW_directoryQuiet` | 212 rows · 0 to verify |

## Contacts
`features/contacts/contactsCopy.ts`

| Key | Text |
|---|---|
| `NEW_peopleView` | People |
| `NEW_fundHousesView` | Fund houses & registrars |
| `NEW_fundHouseRole` | Fund house |
| `NEW_registrarRole` | Registrar |
| `NEW_fundHousesEmptyTitle` | No verified fund house contacts yet |
| `NEW_fundHousesEmptyBody` | Verified contacts for the fund houses and registrars in your holdings will appear here. |
| `NEW_fundHousesLoading` | Loading fund houses & registrars… |
| `NEW_fundHousesError` | We couldn't load fund houses & registrars. Please try again. |
| `NEW_fundHousesRetry` | Try again |

## Journal
`features/journal/journalCopy.ts`

| Key | Text |
|---|---|
| `NEW_fromHistory` | from history |
| `NEW_contextHoldings` | Current holding |
| `NEW_contextNotes` | Related notes |
| `NEW_document` | Document |
| `NEW_remove` | Remove |
| `NEW_openInJournal` | Open in Journal |
| `NEW_whyDidI` | Why did I do this? |
| `NEW_addNote` | Add note |
| `NEW_noteWhatIDid` | Note what I did |
| `NEW_noteMeeting` | Note a meeting |
| `NEW_timeline` | Timeline |
| `NEW_drafts` | Drafts |
| `NEW_collections` | COLLECTIONS |
| `NEW_trash` | Trash |
| `NEW_downloadPdf` | Download as PDF |
| `NEW_conflict` | This note changed in another tab. Keep yours, keep theirs, or see both. |
| `NEW_offline` | Saved on this device. Sending when you're back online. |
| `NEW_bodyLabel` | Note body |
| `NEW_saving` | Saving… |
| `NEW_saveError` | Could not save. Try again. |
| `standardLine` | Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks. |

## Freshness
`lib/freshness/freshnessCopy.ts`

| Key | Text |
|---|---|
| `addStatement` | Add statement |
