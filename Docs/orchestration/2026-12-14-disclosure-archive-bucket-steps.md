# The disclosure archive bucket (`PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`): what it is and how to set it up, 14 Dec 2026

For the owner (plain English) and the manager's Claude (exact commands). Read from the code at tag `gre-rc2` (`c1ccd87d`); the same code is in `explore-rc` (`9878e4b5`). Nothing here changes the code, and nothing here is done on AWS.

## 1. What it is, in one paragraph
Every month the platform downloads each fund house's portfolio file (what each fund holds) and its factsheet PDF (exit load, minimum SIP, benchmark and similar facts). Today those files are read once and thrown away. With this one setting, the platform keeps a private copy of each file in a storage "bucket" (an online folder on LeapSwitch object storage). Nobody outside sees it; only the app's jobs write and read it.

## 2. Why it matters
- **Scheme Details tab (Explore fund page) stays nearly empty without it.** The weekly job `scheme-facts-extract` (Sundays 03:00) reads the factsheets **only from this bucket**. With the setting empty, it logs `Scheme facts extraction skipped: no document bucket configured` and fills nothing.
- **Re-reading old months later.** If we ever need a field we did not copy (for example, a new column in the portfolio files), we can read the stored files again instead of hoping the fund house still publishes them.
- **Failed files are kept for diagnosis.** When a portfolio file fails its checks, the file is stored so the problem can be looked at.
- **What it does NOT fix (honest correction to the Explore guide's wording):** the holdings history table (`scheme_holdings_history`) is filled from the database whether the bucket is set or not, one month at a time as older months roll off. The 36-month history backfill script is not wired to any archive yet (it reports `reader_configured: false`, see the Explore guide, step 10 item 10), with or without this bucket. So the bucket makes the **Scheme Details** tab fill in. It does not deepen holdings history today.

## 3. What the code does (for the orchestrator)
| Writer or reader | Job (crontab) | What goes in the bucket |
|---|---|---|
| `save_raw_disclosure` (`services/analytics/portfolio_disclosure_client.py`) | `portfolio-disclosures-daily` (1st to 20th, 05:45) | every portfolio file read: `portfolio-disclosures/<amc>/<YYYY-MM>/<file>` |
| `archive_failed_file` (`services/analytics/portfolio_disclosure_retention.py`) | same job | files whose batch failed a check: `failed/<YYYY>/<MM>/<amc>/<file>`; the `s3://` path is saved on the batch row |
| `save_scheme_document` (called from `amfi_factsheet_client._save_factsheet_pdf`) | `fund-managers-monthly` (10th, 06:00) | factsheet PDFs up to 25 MB: `scheme-docs/<amc>/factsheet/<YYYY-MM>/<file>` |
| `refresh_scheme_facts` reads it (`services/explore/scheme_facts_extract.py`) | `scheme-facts-extract` (Sunday 03:00) | lists `scheme-docs/`, reads the newest month per fund house, writes `scheme_facts` |

- **When unset:** every writer silently does nothing and returns; the reader logs the "skipped" line and returns 0. No job fails, and no email is sent.
- **When set but broken** (wrong name, no permission): the first failed write logs one warning (`raw disclosure archive failed: ...` or `factsheet archive failed`). Archiving then **switches itself off for the rest of that job run**, and the job itself carries on and succeeds. So a broken bucket does not show up as a failed job. Look for that warning line.
- **Credentials:** all of it goes through `build_s3_client()` (`services/import_/file_storage.py`), the same client as the CAS files and the Vault. It uses the **existing** `OBJECT_STORAGE_ENDPOINT_URL`, `OBJECT_STORAGE_REGION`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY` and `OBJECT_STORAGE_FORCE_PATH_STYLE`. **There is no separate key setting for this bucket.** A new access key cannot be used without a code change, so do not create one. The existing app key needs write, read and list rights on the new bucket.
- **Permissions needed:** `PutObject`, `GetObject`, `ListBucket` (list on the prefix `scheme-docs/`). No delete is needed by the app.
- **Who reads `.env`:** the jobs run through `run-job.sh` as `docker compose run`, which re-reads `.env` on every run. The new line takes effect at the next job run, with no redeploy. (The backend and worker containers do not use this setting.)

## 4. Reuse the Vault bucket, or make a second one?
**Make a second private bucket.** Reasons:
- The Vault bucket `unifolio-staging-vault` holds families' private documents, encrypted per document. Public fund-house files have no reason to sit next to them, and the Explore guide (step 1 item 2) already says the Vault bucket must not be reused.
- The two have different lives. The Vault bucket must never get an expiry rule. This archive may want one later (for example, delete raw portfolio files after 3 years), and a rule on a shared bucket could reach Vault files.
- A clean, separate name makes the backup and audit story simple.
- It costs nothing extra in set-up: the app's existing key already worked on a bucket made the same way (the Vault test on 4 Dec, `2026-12-04-staging-deploy-record-mf-release.md`, row 1: put, get and delete succeeded with the app's credentials).

**Suggested name:** `unifolio-staging-disclosures`. This follows `unifolio-staging-cas-files` and `unifolio-staging-vault`. If the name is taken, use `unifolio-staging-disclosure-archive`.

## 5. Steps

### Step A (owner): decide and say yes
Tell the manager: "Create the private bucket `unifolio-staging-disclosures` the same way as the Vault bucket and set `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`." That is the only decision. The Vault bucket on 4 Dec was **created by the manager's Claude from the VM** with the VM's `cloudpe` storage profile, on the owner's instruction, not by clicking in a panel. Doing it the same way is the recommended path (Step B1). Step B2 is the panel route, for when the owner prefers to click.

### Step B1 (manager's Claude, on the VM, after the owner's yes): create the bucket from the command line (same as the Vault)
Terminal V (`ssh deploy@ls-redesign.unifolio.in`, from WSL, by hostname). Never print `.env`.
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo sh -c '. ./.env; aws --profile cloudpe --endpoint-url "$OBJECT_STORAGE_ENDPOINT_URL" s3api create-bucket --bucket unifolio-staging-disclosures' </dev/null; echo mb_exit=$?
sudo sh -c '. ./.env; aws --profile cloudpe --endpoint-url "$OBJECT_STORAGE_ENDPOINT_URL" s3 ls' </dev/null | grep -c unifolio-staging-disclosures
sudo sh -c '. ./.env; aws --profile cloudpe --endpoint-url "$OBJECT_STORAGE_ENDPOINT_URL" s3api get-bucket-acl --bucket unifolio-staging-disclosures' </dev/null
```
Expected: `mb_exit=0`, the count `1`, and an ACL with only the owner's grant (no `AllUsers` or `AuthenticatedUsers` grantee). If `create-bucket` asks for a region, add `--create-bucket-configuration LocationConstraint=in-west3`. If it says "BucketAlreadyExists", use the fallback name. Do **not** add a lifecycle (expiry) rule.

### Step B2 (owner, only if preferring the panel): create the bucket by hand
I could not see the LeapSwitch (CloudPe) panel from here, so the labels below are the usual ones and may differ slightly. If something does not match, stop and use B1.
1. Sign in to the LeapSwitch / CloudPe dashboard. This is the same account where the VM `unifolio-staging-1` lives.
2. Open **Object Storage** (it may be under "Storage"). You should see the existing buckets, for example `unifolio-staging-vault` and `unifolio-staging-cas-files`.
3. Click **Create bucket**. Name: `unifolio-staging-disclosures`. Region: the same one as the others (`in-west3`).
4. Access: **Private**. Never "Public" or "Public read".
5. Leave versioning, lifecycle or expiry rules and object lock **off**.
6. **Do not create a new access key.** The app can only use its existing key. If the panel has a per-bucket "access" or "users" setting, give the **same** key or user that the Vault bucket uses read, write and list rights.
7. Tell the manager the bucket name. (The name is not secret. Keys are, so never paste a key into chat.)

### Step C (manager's Claude, on the VM, after the owner's yes): add the setting
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo cp -p "$(readlink -f .env)" /root/env.before-disclosure-bucket.$(date +%F)
sudoedit .env
```
Add one line: `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET` set to the bucket name from step B. Change nothing else. Save. Confirm by count only, without printing the line:
```bash
sudo grep -c '^PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET=.' .env
```
Expected: `1`. No redeploy needed (section 3, last bullet). If this is done during the Explore deploy, it is that guide's step 6 item 2. If Explore is already deployed, it can be done any day on its own.

### Step D (manager's Claude): prove it works, using the app's own credentials
This writes, lists, reads and deletes one test object through the exact client the jobs use:
```bash
cd /opt/unifolio-redesign/deploy/leapswitch
sudo docker compose run --rm -T backend python -c 'import os; from app.services.import_.file_storage import build_s3_client; c=build_s3_client(); n=os.environ["PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET"]; k="healthcheck/archive-test.txt"; c.put_object(Bucket=n,Key=k,Body=b"ok"); print("put ok"); print("list", [o["Key"] for o in c.list_objects_v2(Bucket=n,Prefix="healthcheck/").get("Contents",[])]); print("get", c.get_object(Bucket=n,Key=k)["Body"].read()); c.delete_object(Bucket=n,Key=k); print("delete ok")' </dev/null; echo test_exit=$?
```
Expected: `put ok`, `list ['healthcheck/archive-test.txt']`, `get b'ok'`, `delete ok`, `test_exit=0`.

Then prove it is private. From the laptop (Terminal A), with no credentials, ask for the bucket listing:
```bash
curl -s -o /dev/null -w '%{http_code}\n' "https://s3.in-west3.purestore.io/unifolio-staging-disclosures/"
```
Expected `403` (or `401`). A `200` means the bucket is public: STOP, tell the owner, and set it to private in the panel.

### Step E: first real data (needs the owner's yes: public downloads)
- Portfolio files already fully processed this month may not be fetched again, so the archive can stay empty until the next new files. Factsheets arrive with `fund-managers-monthly` on **10 Jan 2027**, and the Scheme Details tab fills at the next Sunday 03:00 run (**17 Jan 2027**).
- To fill it now instead: with the owner's yes, run `sudo ./scripts/run-job.sh fund-managers-monthly scripts/jobs/refresh_fund_managers_monthly.py </dev/null; echo exit=$?`, then list `scheme-docs/`:
  `sudo sh -c '. ./.env; aws --profile cloudpe --endpoint-url "$OBJECT_STORAGE_ENDPOINT_URL" s3 ls "s3://$PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET/scheme-docs/" --recursive' </dev/null | head`
  Then run `sudo ./scripts/run-job.sh scheme-facts-extract scripts/jobs/scheme_facts_extract.py </dev/null; echo exit=$?`. Its log must **not** contain `skipped: no document bucket configured`. Also check `SELECT extraction_status, count(*) FROM scheme_facts GROUP BY 1;` (read-only), and hand-check 5 funds' Scheme Details against the fund house's factsheet (Explore guide step 10 item 9).
- After any job run, check the log for `archive failed`. That line means writing broke and archiving stopped for that run.
- Expected gaps, not faults: the 10 fund houses that need a monthly hand import and the 5 with no factsheet (Priority 1, `DEFERRED_FEATURES.md`) will have little or nothing in `scheme-docs/`.

## 6. If it does not work
| What you see | Likely cause | What to do |
|---|---|---|
| `test_exit` non-zero with `NoSuchBucket` | name typo, or bucket in another region or account | compare the name in the storage panel; fix the `.env` line |
| `AccessDenied` on put or list | the app's key has no rights on the new bucket | in the panel, give the existing app key or user read, write and list on this bucket (as for the Vault). Do not make a new key: the code cannot use it. |
| `KeyError: 'PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET'` | the line is missing or misspelt in `.env` | redo step C; check the count is `1` |
| curl returns `200` | the bucket is public | set it to private now; re-check |
| job logs `archive failed`, but the step D test passed | a temporary storage error | nothing is lost except that run's copies; check the next run. If it repeats, report it to the orchestrator. |
| Want to undo | | remove the line from `.env` (or restore `/root/env.before-disclosure-bucket.<date>`). The jobs go back to keeping nothing. The bucket can stay; deleting it needs the owner's explicit word, because it cannot be undone. |

## 7. Not decided here
- An expiry rule (for example, raw files older than 3 years). None for now; that is the owner's decision later.
- Whether production gets its own bucket (yes, when production is set up; not part of staging).
- Whether this bucket is included in backups. `backup.sh` backs up Postgres only. The files can be downloaded again from the fund houses only while the fund houses still publish them.
