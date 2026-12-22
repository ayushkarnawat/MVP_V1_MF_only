# Handoff c2-run4: Tables, stored files and house hints for uploads

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c2`. **Branch:** `batch/amc-r3-c2` (new; Claude has switched the folder to it). **Base:** c2-run3 plus the frozen data shapes.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R3-1`. Do not read the rest of the plan or the artifact. Skip the commit step.
**Data shapes, frozen, do not change:** `backend/app/schemas/pipelines.py` and `backend/tests/fixtures/pipelines/*.json`.

**Tables (migration `0102`, `down_revision = "0101"`; look at `0100_degraded_parts.py` and `app/models/degraded.py` for style; import the model module in `app/models/__init__.py`)**

`pipeline_intakes`: `id` integer pk · `kind` text · `amc_name` text · `period` date (month end for holdings, first of the month for factsheets) · `source` text · `status` text, default `open` · `files` json, default `[]` · `result` json null · `execution_id` integer null · `created_by` fk `admin_users`, `created_at` · `saved_by` fk null, `saved_at` null · `removed_by` fk null, `removed_at` null, `removed_reason` text null. Checks on `kind`, `source` and `status` with the values of `Kind`, `Source` and `IntakeStatus` in the schemas. Index on `(kind, period, amc_name)`, and a **partial unique** index on the same three where `status in ('open','checking','ready','needs_look')`, for both Postgres and SQLite.

`collector_devices`: `id` uuid pk · `admin_id` fk `admin_users` · `name` text · `token_hash` text unique · `created_at` · `last_used_at` null · `expires_at` · `revoked_at` null.

Admin ids are `Uuid`. No cascade: an admin with intakes cannot be deleted. `tests/test_migrations.py`: change `HEAD_REVISION` to `0102` and add one test like the one for `0101`; run only those with `-k`.

**Decided by Claude, so you need not ask (`files.py`)**
- **One entry of `files`** holds exactly the fields of `IntakeFile`, plus `key` (where it is stored), which no response ever shows. A new entry has `result="received"`; `date_found`, `date_from`, `reason` and `other_house` are null. `label` is `file_label(name)`, or the name when the label is empty.
- **Storage:** `S3FileStorage(bucket)` from `app/services/import_/file_storage.py` when the environment has `PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET`, otherwise `LocalFileStorage(settings.intake_file_dir)` (new setting, default `var/intake_files`, beside `cas_file_storage_dir`; add `backend/var/intake_files/` to `.gitignore`). Build it on each call, so a test can replace it. Any storage error becomes `IntakeError("storage_unavailable")`.
- **Errors:** `class IntakeError(Exception)` with `.code`: `file_too_large`, `file_type_not_allowed`, `intake_closed`, `storage_unavailable`.
- **Reading the upload:** in chunks of 1 MiB, counting and hashing as it goes, and stopping at the first byte over `MAX_FILE_BYTES`. The bytes are held once.
- **Allowed content:** holdings: `.xls`, `.xlsx` and ZIP (`sniff_workbook_format` in the disclosure parsing module; a ZIP that is not a workbook must hold at least one `.xls` or `.xlsx`). Factsheet: starts with `%PDF-` in the first 1024 bytes. Never unpack a ZIP here.
- **Open or closed:** `open`, `checking`, `ready` and `needs_look` accept a file; the others give `intake_closed`. A new file sets `open`, and `result` to null, except while `checking`: then both stay, and R3-4 sees that `files` changed.
- **Parallel uploads:** the panel sends one after another, but two people may work at once. Lock the row (`with_for_update`) before changing `files`, and always assign a new list; a JSON list changed in place is not saved.
- **Order:** store the object first, then add the entry. If saving the entry fails, delete the object, best effort. `remove_file` removes the entry first, then the object.
- **Safe name in the key:** the last path part, only letters, digits, `.`, `-` and `_`, at most 120 characters. `name` in the entry keeps the original last path part.

**`file_label`**: must give the same label for one fund every month. Drop the extension, a leading or trailing long number or UUID, a copy mark like ` (1)`, **only the last date** (the file's own month), and the words "monthly portfolio", "portfolio as on" and "as on". Separators (`-`, `_`, repeated spaces) become one space. A name that is only a UUID gives `""`. Test data, already in place: `backend/tests/fixtures/intake/november_2026_names.tsv` (real November names and the same names for December): for each line the two labels are equal, and within one house every label is different. An earlier month belongs to the fund and stays ("CRISIL IBX Gilt April 2028 Index Fund"), and so does "Series 179 (3652 days)".

**`hints.py`**: `hint_for(kind, amc_name, period) -> HouseHint` with `short_name`, `page_url`, `allowed_hosts`, `pick`, `avoid`; `period` is the month end. An allowed host also allows its true subdomains; put that test in `host_allowed(url, hosts) -> bool` (https only; `evilhsbc.co.in` and `hsbc.co.in.evil.com` are refused).

| House | Kind | Page | Allowed hosts | Pick |
|---|---|---|---|---|
| Angel One | holdings | `https://www.angelonemf.com/downloads` | `angelonemf.com` | P |
| Bajaj Finserv | holdings | `https://www.bajajamc.com/downloads?tab=portfolio` | `bajajamc.com` | W |
| Bandhan | holdings | `https://bandhanmutual.com/statutory-disclosures/scheme-portfolios` | `bandhanmutual.com` | B |
| Edelweiss | holdings | `https://www.edelweissmf.com/statutory/portfolio-of-schemes` | `edelweissmf.com` | E |
| HSBC | holdings | `https://www.assetmanagement.hsbc.co.in/en/mutual-funds/investor-resources/information-library` | `assetmanagement.hsbc.co.in` | P |
| Invesco | holdings | `https://www.invescomutualfund.com/literature-forms/monthly-holdings/equity` | `invescomutualfund.com` | P |
| ITI | holdings | `https://www.itiamc.com/statuory-disclosure?type=Scheme` | `itiamc.com` | W |
| JM Financial | holdings | `https://www.jmfinancialmf.com/downloads/Portfolio-Disclosure` | `jmfinancialmf.com` | P |
| Mahindra Manulife | holdings | `https://www.mahindramanulife.com/downloads` | `mahindramanulife.com` | W |
| Trust | holdings | `https://www.trustmf.com/downloads/?activeTab=portfolio-of-scheme` | `trustmf.com` | W |
| WhiteOak | holdings | `https://mf.whiteoakamc.com/regulatory-disclosures/scheme-portfolios` | `whiteoakamc.com` | P |
| Axis | factsheet | `https://www.axismf.com/downloads` | `axismf.com` | F |
| Bandhan | factsheet | `https://bandhanmutual.com/downloads/factsheets` | `bandhanmutual.com` | F |
| HDFC | factsheet | `https://www.hdfcfund.com/mutual-funds/factsheets` | `hdfcfund.com` | FF |
| ICICI Prudential | factsheet | `https://www.icicipruamc.com/media-center/downloads` | `icicipruamc.com` | F |
| Invesco | factsheet | `https://www.invescomutualfund.com/literature-forms/factsheets` | `invescomutualfund.com` | F |
| ITI | factsheet | `https://www.itiamc.com/` | `itiamc.com` | F |
| JM Financial | factsheet | `https://www.jmfinancialmf.com/downloads/Factsheet/Factsheet` | `jmfinancialmf.com` | F |
| Kotak | factsheet | `https://www.kotakmf.com/Information/forms-and-downloads` | `kotakmf.com` | F |
| Trust | factsheet | `https://www.trustmf.com/downloads/?activeTab=factsheets` | `trustmf.com` | F |
| WhiteOak | factsheet | `https://mf.whiteoakamc.com/` | `whiteoakamc.com` | F |

Texts, word for word, with the period's own month (example: December 2026): **W** `The monthly portfolio of all schemes for 31 December.` · **P** `The monthly portfolios for 31 December, one per fund.` · **B** `The tab "Monthly and Half Yearly", month December 2026.`, avoid `Not the fortnightly files.` · **E** `"Monthly Portfolio - December 2026 (all schemes, xlsx)".`, avoid `Not the fortnightly debt file.` · **F** `The factsheet for December 2026 (pdf).` · **FF** `The factsheets for December 2026 (pdf).` Every other `avoid` is null.

**A house not in the table** (an automatic one that failed): its registry `landing_url`, that address's host without `www.`, short name = the name without " Mutual Fund", and W or F. No `landing_url`: `page_url` is `""` and no hosts.
**The registry on this branch still lists four houses (Angel One, Bajaj, Trust, WhiteOak holdings) as automatic;** lane 1 has changed that. So the test "every by-hand house has a hint" also passes once they are by hand: it takes both registries and this table.

**Caddy:** inside `handle /admin/api/*` of `admin.unifolio.in` only.
**Neighbouring tests to run:** `tests/services/intake/`, `tests/test_deployment_config.py`, the new migration tests with `-k`. For Claude to run: the whole `tests/test_migrations.py`.
**Most important to get right:** a failed or refused upload leaves no file entry, and two uploads at once never lose one.
