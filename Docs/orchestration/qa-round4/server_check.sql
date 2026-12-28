-- QA round 4: what only the server can tell. Read only: the session refuses every write.
set default_transaction_read_only = on;
\echo == 1 migration
select version_num from alembic_version;
\echo == 2 jobs since 26 Dec that were not ok
select job, status, exit_code, to_char(started_at at time zone 'Asia/Kolkata','DD Mon HH24:MI') as started, left(coalesce(log_excerpt,''),160) as log
from job_executions where started_at >= '2026-12-26 18:30+05:30' and (status <> 'ok' or coalesce(exit_code,0) <> 0) order by started_at desc limit 25;
\echo == 3 the new and changed jobs, last runs
select job, status, to_char(started_at at time zone 'Asia/Kolkata','DD Mon HH24:MI') as started, counts from (
  select *, row_number() over (partition by job order by started_at desc) as n from job_executions
  where job in ('reg-watch-poll','reg-watch-weekly','amc-arrivals-daily','aaum-quarterly','classify-funds-daily','ter-daily')) x
where n <= 4 order by job, started_at desc;
\echo == 4 rule radar items
select source, count(*) as items, count(*) filter (where baseline) as first_run, count(emailed_at) as emailed,
       count(document_text) as with_text, count(*) filter (where words::text <> '[]' and not baseline and document_text is null and source <> 'package') as matched_without_text, max(published) as newest
from reg_items group by 1 order by 1;
\echo == 5 reminders
select key, earliest_date, sent_at is not null as sent from admin_reminders where key like 'radar-%' order by earliest_date;
\echo == 6 fund sizes, newest quarters
select reference_period, count(*) from scheme_aaum group by 1 order by 1 desc limit 3;
\echo == 7 parts that did not work, since 26 Dec
select feature, kind, scope_key, count, to_char(last_seen at time zone 'Asia/Kolkata','DD Mon HH24:MI') as last_seen
from degraded_parts where last_seen >= '2026-12-26 18:30+05:30' order by last_seen desc limit 25;
\echo == 8 slowest parts of the app since 26 Dec (ms)
select part, sum(count) as times, round(sum(total_ms)::numeric / nullif(sum(count),0)) as average_ms, max(max_ms) as slowest_ms, sum(slow_count) as slow
from page_speed where day >= '2026-12-26' group by 1 order by 3 desc limit 25;
\echo == 9 tax and gains
select part, sum(count) as times, round(sum(total_ms)::numeric / nullif(sum(count),0)) as average_ms, max(max_ms) as slowest_ms
from page_speed where day >= '2026-12-26' and part like '%tax-gains%' group by 1;
