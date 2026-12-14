# Admin site: owner guide (14 Dec 2026)

Who this is for: the owner, a non-engineer. It describes the staff admin site at **https://admin.unifolio.in** as it works once tag **`mf-rc6`** is deployed to staging. Some fixes below (empty Source checks columns, the System page error, the blank "Data this month" card, the 30 Nov date) only appear after that deploy. Until then the older `mf-rc5` behaviour is what you will see.

Button and label names are written exactly as the site shows them, in **bold**.

---

## 1. Signing in

1. Open **https://admin.unifolio.in** in a normal browser window. The site sends you to the sign-in page, titled **Sign in to the admin panel**.
2. Type your staff email address in **Staff email address**, then click **Send email code**.
3. Check your inbox for the 6-digit code. Type it into the six boxes under **6-digit code from your email**, then click **Sign in**.
   - Five wrong codes lock the account for 15 minutes.
   - Investor accounts cannot sign in here. Only staff emails with an admin role can.
4. You land on **Today**.

Sessions end after 30 minutes without activity, and after 8 hours in all. When that happens, sign in again.

Every change asks you for a **Reason**. Your reason, your name, the time, and the value before and after are all written to the audit log.

If a page ever looks stuck, hold **Ctrl** and press **F5** (a hard refresh).

---

## 2. The Today page: what each item means

**The header line** shows the date and time the server built the page, for example "Sunday 14 Dec 2026, 09:12 IST". Click **Refresh** to rebuild it.

- If the page could not be loaded, a red line reads "Today could not be loaded. Use Refresh to try again."
- (Before `mf-rc6`, a fixed date from the design, "Monday 30 Nov 2026, 09:12 IST", appeared while the page loaded or after a failed load. That was a bug and is fixed.)

### The tiles across the top

| Tile | What it counts | What to do |
|---|---|---|
| **Jobs today** | Successful runs out of all runs since midnight IST. The note names any job that failed or missed. | If the number is red, open **Jobs & schedules**. |
| **Outside sources** | Outside web addresses that changed since they were last checked. | If the number is above 0, open **Source checks**. |
| **Data quality** | Import items that need a person. | If the number is above 0, open **Imports & data quality**. |
| **MF Central hits** | Pulls used out of this year's budget. | Nothing to do unless it turns amber (90% used). |
| **Emails sent, 30 days** | Emails sent, with the share that bounced. | Act only if bounces are above 0 (see **Email & messages**). |

### The "Needs a person" list

Each line has a coloured label on the left and a link on the right.

- **Failed job** / **Missed run**: a scheduled job failed or did not start today. Click **Jobs & schedules →**, find the job, and click **Log** to see why. Tell the engineer if it repeats.
- **Missed-run watcher**: the job that checks for missed runs has not run for over 45 minutes. Tell the engineer; it usually means the server's scheduled tasks are stopped.
- **Outside sources**: "N sources changed". Click **Review →**; see section 4.
- **Data quality**: "N items need review". Click **Review →**; open each row and choose what happened. Only rows that need a decision have a button.
- **Privacy**: "N open requests, M overdue". Click **Review →**. Legal deadlines apply, so handle overdue requests first.
- **Reference data**: contact details fetched from official lists that need checking. Click **Review →**; for each row, compare old and new, then click **Verify and publish** or **Keep the old value**.
- **MF Central**: shown when 90% or more of the yearly quota is used. This is information for planning.
- **Email**: some emails bounced. Look at the log on **Email & messages**.
- **System**:
  - **"Required settings are missing: ADMIN_IP_ALLOWLIST, SES_FEEDBACK_TOPIC_ARN"**. Before `mf-rc6`, this line read only "Required settings are missing". It lists server settings (names only, never their values) that are empty on the server.
    - On staging, both of these were left empty **on purpose** by the deploy guide:
      - `ADMIN_IP_ALLOWLIST` is empty, so the admin site is reachable from any network.
      - `SES_FEEDBACK_TOPIC_ARN` waits for email forwarding, a later step.
    - **So on staging this line is information only: you need do nothing.**
    - Before production, `ADMIN_IP_ALLOWLIST` should be set. That is security item 2 in `Docs/orchestration/2026-12-04-secrets-and-security-recommendations.md`. You will need to give the engineer the office and home IP addresses; a wrong list locks you out.
    - If any **other** name appears in this line, a deploy step was missed. Send the name to the engineer (names are safe to share; values never are).
    - The **System** page's **Required secrets** tile shows the same names.
  - "Backup needs attention", "Disk needs attention", "Memory needs attention": the nightly backup is late, or the server is over 80% full or busy. Tell the engineer.
  - **"Schedules need attention"**: the list of scheduled tasks on the server has not been compared with the app's list in the last 26 hours, or the two differ. On staging this shows until the engineer installs the crontab snapshot. Tell the engineer; there is nothing to do in the admin site.
- **Debt files**: "Debt files read without a rating column: N houses (…)". Fund houses whose latest monthly portfolio file had debt holdings but no credit-rating column.
  - Those debt funds show without credit ratings.
  - **This is information only.** It is the fund houses' file format and cannot be fixed in the admin site.
  - With many houses, the names are folded behind **Show all N**; click it to see them.
  - The link now goes to **Jobs & schedules**, where the monthly disclosure job's warnings list the same houses. (The **Data pipelines** page is not built yet.)
  - If a large house you care about is in the list, tell the engineer; the parser may need that house's file layout.
- **Risk-free series**: the 91-day T-bill series used for risk ratios is older than its limit, or empty. Tell the engineer; a job run usually fixes it.
- **Fund classes**: funds whose asset or tax class changed since the last daily run. This is information; open **Reference data** if you want to see which ones.
- **"Could not be read"**: one part of the page failed to load. The rest still works. If it stays, tell the engineer.

### The "Data this month" card

No job reports monthly totals to this card yet, so it is always empty for now. From `mf-rc6` it says so: "Nothing is counted here yet. No job reports monthly totals to this card." It is not a fault.

### "Job runs, last 24 hours"

This is the latest run of each job, with its outcome. Click **All runs →** for the full Jobs page.

---

## 3. Jobs & schedules

The page lists every scheduled job. For each one you see:

- when it last ran, and how long it took;
- its outcome;
- its warnings;
- when it runs next.

The right-hand column has **Log** (or **See warnings**) and **Run now**. From `mf-rc6` that column stays pinned at the right edge, and long warning texts are cut to two lines, with the full text on hover and in the panel.

**Run now** asks for a **Reason**, then queues the job. Only use it when the engineer asks, or to retry a failed job.

---

## 4. Source checks

This page lists every outside web address the code uses.

The tabs are **Changed**, **All**, **User-facing** and **Marked as known**, each with a live count. (The fourth tab replaced the design's "Resolved this month"; the server keeps no such history.)

The table columns are:

- **Source**
- **Expected**: the expected host
- **Seen today**: "Same", or the status and host it answered with
- **Used by**
- **First seen**
- **Emailed**

For a changed source you have two options:

- If the change is expected, for example a known block, click **Mark as known** and give a **Reason**.
- If the address has really moved, tell the engineer. **Update address** is not built yet.

**Check now** queues a fresh check. It needs a **Reason**.

---

## 5. Publishing the Vault consent text (do this once)

Until a Vault consent version is **published**, users cannot store documents in the Vault: the app refuses uploads with "consent required". Only an **Owner** can do these steps.

1. In the left menu, click **Content**.
2. Stay on the **Consent texts** tab. In the table, click the row **Vault: storing documents**. Its version shows as "v1 draft" (or "v2 draft").
3. On the right, read the text. It must match the wording you approved on 3 Dec 2026:
   - It begins **Keep documents in your Vault**.
   - It has seven points, ending with "Removing a family member removes their documents…".
4. Click **Record approval**. In the dialog, type a **Reason**, for example "Vault consent wording approved by the owner on 3 Dec 2026, legal OK", then click **Confirm**.
   - The status changes to "approved".
   - The **Publish (needs legal OK)** button becomes clickable.
5. Click **Publish (needs legal OK)**. Type a **Reason**, for example "Publish the approved Vault consent", then click **Confirm**.
6. **Done when:**
   - the row's version shows as "v1" (or "v2") with no "draft";
   - the button reads **Published**;
   - **Effective** shows a date that is today or earlier.

**Do not publish** the second row, **Vault: receive documents by email**. Email forwarding is a later step.

### What a user sees afterwards

1. The user opens **Vault** in the app and clicks to upload a document.
2. The first time, the upload drawer shows the consent text you published. It has a tick box, **I agree to Unifolio storing these documents**, and a button, **Agree and continue**.
3. After agreeing, the user can choose files and save them. Each file is stored encrypted; support staff cannot open it. CAS files are not kept.
4. The agreement is recorded with the date and the text version. The **Accepted by** column on **Content** counts how many users have accepted.
5. If you later publish a new version, every user is asked to accept again the next time they use the Vault. Old versions stay readable, with who accepted them.

---

## 6. Everything the owner must do in admin, in order

| # | Task | Where | Done when |
|---|---|---|---|
| 1 | Sign in once and check that Today loads with today's date in the header. | Today | The header shows today's date (not 30 Nov), and there is no red "could not be loaded" line. |
| 2 | Publish the Vault consent text (section 5). | Content › Consent texts › **Vault: storing documents** | The row shows "v1" (no "draft"), and the button reads **Published**. |
| 3 | Confirm the "Required settings are missing" line names only `ADMIN_IP_ALLOWLIST` and `SES_FEEDBACK_TOPIC_ARN`. | Today, or the **Required secrets** tile on System | No other name is listed. If there is another, send the name to the engineer. |
| 4 | Look at **Source checks › Changed**. Mark each expected change as known, and report real moves. | Source checks | The **Changed** tab is empty, or every remaining row has been reported to the engineer. |
| 5 | Clear open **Privacy** requests, overdue first. | Privacy requests | Today no longer shows a Privacy line. |
| 6 | Review **Reference data** rows that are waiting. | Reference data › Escalation | Each row shows "Verified", or you deliberately kept the old value. |
| 7 | Read the **Debt files** line and decide whether any listed house matters to you. | Today, then Jobs & schedules | Nothing to fix in admin. Tell the engineer about any house you want handled. |
| 8 | Before production only: decide the admin IP allowlist with the engineer. | — (server setting) | `ADMIN_IP_ALLOWLIST` is set on production, and you can still sign in from your own network. |

---

## 7. Known gaps (not fixed in `mf-rc6`)

- **Email & messages**: the **Suppress** action has no server route yet, so it fails. Ops users see the banner button but only an Owner can save a banner.
- **Admins**: an Owner invite or role change creates a request that cannot yet be approved from the site.
- **Feature flags**: production changes stay pending; the site has no approve button for them yet.
- **Users**:
  - the support view has no Vault document count;
  - the 2-hour break-glass option is refused by the server (30 minutes only);
  - there is no approve button for break-glass requests.
- **Rules & settings**:
  - the "Used by" and "Next change" columns show a dash; the server does not send them;
  - the segment count "App settings · 14" comes from the design.
- **Data pipelines** is not built ("This module is not built in this branch").
