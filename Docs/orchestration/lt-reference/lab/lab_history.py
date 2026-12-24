"""LT-6: history page while one fund has no price for its first 300 days, then the price arrives. A 55490 today, B 55491 with the fix."""
import json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, "scripts"); from measure_pages import faster
PSQL = [os.path.expanduser("~/pg16/x/pgserver/pginstall/bin/psql"), "-h", "127.0.0.1", "-p", "55471", "-U", "postgres", "lt", "-Atqc"]
def sql(q): r = subprocess.run(PSQL + [q], capture_output=True, text=True); assert r.returncode == 0, r.stderr; return r.stdout.strip()
def ask(port):
    t = time.perf_counter(); j = json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/household/aggregate/snapshots", headers={"Authorization": "Bearer harness-token"})).read()); s = time.perf_counter() - t
    return s, j["snapshots"]
stamp = lambda: sql("select max(computed_at) from portfolio_snapshots")
mid = lambda x: (sorted(x)[(len(x) - 1) // 2] + sorted(x)[len(x) // 2]) / 2
sid = sql("select f.scheme_id from folios f join transactions t on t.folio_id=f.id group by 1 order by min(t.date) limit 1"); first = sql(f"select min(t.date) from transactions t join folios f on f.id=t.folio_id where f.scheme_id='{sid}'")
ask(55490); full = ask(55490)[1]
sql(f"drop table if exists keep_nav; create table keep_nav as select * from nav_history where scheme_id='{sid}' and date < date '{first}'+300; delete from nav_history where scheme_id='{sid}' and date < date '{first}'+300; delete from portfolio_snapshots")
try:
    ask(55490); A, B, same, built = [], [], True, [0, 0]
    for _ in range(10):
        s0 = stamp(); a = ask(55490); s1 = stamp(); b = ask(55491); s2 = stamp(); A.append(a[0]); B.append(b[0]); same &= a[1] == b[1]; built[0] += s1 != s0; built[1] += s2 != s1
    print(f"LT-6 one price missing: {mid(A)*1000:.0f} ms -> {mid(B)*1000:.0f} ms faster {faster(A, B)} same data {same}; months marked incomplete {sum(bool(r.get('is_partial')) for r in b[1])}; rebuilt on {built[0]} of 10 visits -> {built[1]} of 10")
finally:
    sql("insert into nav_history select * from keep_nav; drop table keep_nav")
s0 = stamp(); b = ask(55491); print("price arrived, next visit with the fix: rebuilt", stamp() != s0, "equal to the complete history", b[1] == full)
A, B = [], []
for _ in range(10): A.append(ask(55490)[0]); B.append(ask(55491)[0])
print(f"nothing missing: {mid(A)*1000:.0f} ms -> {mid(B)*1000:.0f} ms")
