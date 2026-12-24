# Packet S1 + S2

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-lt-c1`. **Branch:** `batch/lt-c1`.
Everything you need is in this file. Commits, reviews and steps marked (Claude) are not yours.

## Notes for this run (they win over the task text)

1. **Do not open the plan artifact (`2026-11-17-…-report.html`).** It is several megabytes of pictures. The two parts the tasks name are here.
2. **Section 9, the twelve tests that get a new answer.** They describe the old limits. Every other existing test stays unchanged and must pass.

| Test | Old answer | New answer |
|---|---|---|
| `test_sip.py::test_sip_next_due_date_rolls_forward_from_last_transaction` | the old SIP is active | its last payment is moved closer; the date check stays |
| `…::test_sips_for_month_uses_actual_transaction_when_one_exists_in_month` | an unpaid SIP is listed too | only the paid one |
| `…::test_sips_for_month_uses_projected_date_when_no_actual_transaction` | a made-up payment | a row only if the day is not covered yet, with `expected=True` |
| `…::test_sips_for_month_projects_backward_correctly_when_a_later_transaction_exists` | a skipped month shows a payment | it shows nothing |
| `…::test_active_sips_ist_midnight_window_uses_the_ist_date_not_the_utc_date` | changes at 4 missed months | same check, at the new limit |
| `test_generators.py::test_sip_stopped_two_missed_and_not_one` | card after 2 missed months | card after 3, none after 2 (rename it) |
| `…::test_sip_parallel_emits_separate_started_and_stopped`, `test_sip_longer_gap_emits_separate_started_and_stopped`, `test_sip_continuing_parallel_series_prevents_changed`, `test_sip_two_starts_prevents_changed`, `test_sip_same_amount_twins_prevent_changed` | stopped card after 2 missed months | same checks, with one more missed month in the test data |
| `…::test_same_amount_sip_restart_after_gap_is_separate_episode` | a gap of 2 months makes a stop and a new start | a gap of 2 months is the same SIP; a gap of 3 makes a stop and a new start |

3. **Section 6, the 28 cases.** Files and answers are already in this folder: `Docs/CAS Files/synthetic/pdfs/sips/*.pdf` and `expected.json` beside them. Read them from there; do not make or change PDFs.
4. `services/tax/whatif_lots.py`, `search/index.py`, `api/dashboard.py`, `aggregate.py` and `portfolio_insights.py` also use these functions. They are not changed; their tests must pass.
5. Another lane is changing `D/snapshots.py`, `D/portfolio_summary.py`, `D/portfolio_schemas.py` and `app/api/portfolio.py` at the same time. Do not touch them.
6. Do S1 first and completely, then S2. If S1 is done and S2 is not, report PARTIAL and say so.

## Global Constraints

- Paths are under `backend/` unless they start with `Docs/`. `A/` is `app/services/analytics/`, `D/` is `app/services/dashboard/`, `T/` is `tests/services/`. Line numbers are from commit `1b0af5a3`: find the symbol by name first.
- Tests first; show that each fails for the stated reason. Then implement, run the neighbouring test files, report. Claude commits, one commit per fix, with the message given.
- Money stays exact `Decimal`, never `float`. No number that a user sees may change, except where a task says so.
- Nothing remembered outlives what the task says. No shared cache, no new dependency, no refactor beyond the task.
- No real website is called in any test. All data is invented.
- "Today" is the India date (`today_ist()` or the `today` argument already passed in).

### Task S1: Follow each SIP by its own due dates (SP-1, SP-2, SP-3, field of SP-4)

**Files:** Modify `D/sip.py`, `D/schemas.py` (`SipRow`, `SipMonthlyRow`), `A/investment_withdrawal.py:172-226`. Tests `T/dashboard/test_sip_streams.py`, `T/dashboard/test_sip.py` (five changed answers), `tests/api/test_sip_statements.py` (28 cases through the real import, for Claude).

**Attach:** Docs/orchestration/lt-reference/sip/proto.py

**Interfaces.** Everything that calls these today keeps its call: `compute_active_sips(db, ids, *, include_stopped=False, today)`, `compute_sips_for_month(db, ids, year, month, *, today)`. `sip_series` and `missed_instalments` stay for the Journal.

```python
GRACE_DAYS = 7
STOP_AFTER_MISSED = 3
@dataclass
class SipStream:
    paid: list[tuple[date, Decimal]]    # oldest first
    per_month: int = 1                  # above 1 only for a weekly or daily SIP
    frequent: bool = False
    @property
    def every(self) -> int              # months between payments
    def due(self, n: int) -> date       # n-th due date after the last payment
    def missed(self, as_of: date) -> int
def sip_streams(transactions: list[Transaction]) -> list[SipStream]
def statement_date(folio: Folio, references: dict[uuid.UUID, date], today: date) -> date
def is_stopped(stream: SipStream, units: Decimal, as_of: date) -> bool
# SipRow gains two fields that are never sent: missed: int = Field(0, exclude=True), first_missed: date | None = Field(None, exclude=True)
# SipMonthlyRow gains: expected: bool = False
```

**The rules, exactly**

1. **Statement date (SP-1):** the later of today's linked statement end (`_references`) and `folio.last_seen_as_of`. If `folio.units_check == "differs"`, `last_seen_as_of` is ignored. Neither known: `today`.
2. **Missed (SP-2):** a due date counts as missed when `due + 7 days <= statement date`. Three missed, or no units left: Stopped. A weekly or daily SIP is Stopped when its last payment is more than 30 days before the statement date.
3. **Bounced payments (SP-3):** a `REVERSAL` cancels the latest SIP payment with the same units up to 30 days before it.
4. **Following (SP-3):** within one amount (`_same_sip`), a payment joins the SIP whose due date is at most 7 days away, nearest first; otherwise it starts a new SIP. Six or more payments with a middle gap of 1 to 8 days form one weekly or daily SIP; `per_month` is its number of payments in the last 28 days.
5. **Changed amount or day (SP-3):** when one SIP ends and another starts 1 to 45 days later in the same folio, they are one SIP with the latest amount.
6. **How often:** the middle of the last six gaps, in months; monthly until there are three payments.
7. **Rows:** equal SIPs with the same last date and status are one row with `series_count`, as today.
8. **A month (SP-4):** payments found are shown. If there is none: a due date that the statement date does not cover yet (`due + 7 days > statement date`) gives one row with `expected=True`; otherwise nothing. A Stopped, weekly or daily SIP never gets an expected row.

- [ ] **Step 1: Failing unit tests** in `test_sip_streams.py`, transactions built in the test:

```python
@pytest.mark.parametrize("last,statement,stopped", [
    (date(2026,8,5), date(2026,11,11), False), (date(2026,8,5), date(2026,11,12), True),
    (date(2026,8,15), date(2026,11,22), True), (date(2026,8,28), date(2026,12,4), False), (date(2026,8,28), date(2026,12,5), True)])
def test_monthly_sip_stops_after_three_missed(last, statement, stopped): ...
def test_two_skipped_payments_never_show_as_stopped(): ...              # [RF] every day of the gap is Active
def test_three_skipped_then_paid_again_is_active_by_itself(): ...
def test_quarterly_is_active_between_payments_and_stops_on_12_jan(): ... # [RF] last paid 5 Apr 2026
def test_quarterly_with_two_payments_so_far_is_active_on_the_third_due_date(): ...
def test_payment_six_days_late_is_not_missed(): ...
def test_statement_date_uses_last_seen_unless_units_differ(): ...
def test_missing_last_seen_falls_back_to_todays_rule(): ...
def test_deleting_the_newer_import_brings_back_the_older_date(): ...
def test_equal_sips_on_5th_and_20th_are_two(): ...
def test_equal_sips_on_the_same_day_are_one_row_counted_twice(): ...
def test_debits_on_2_and_31_march_are_one_sip(): ...
def test_step_up_every_april_leaves_no_stopped_row(): ...
def test_day_moved_from_5_to_20_is_one_sip(): ...
def test_bounced_payments_do_not_count(): ...
def test_stamp_duty_paise_do_not_split_a_sip(): ...
def test_month_rows_paid_covered_expected_and_before_the_start(): ...
def test_missed_count_and_date_in_insights(): ...                         # at most 2 per active SIP; date is the first missed due date
def test_api_rows_do_not_contain_missed(): assert "missed" not in SipRow(...).model_dump()
```
- [ ] **Step 2: The 28 cases** (`tests/api/test_sip_statements.py`), today = 23 Dec 2026, statement to 20 Dec unless the artifact's section 6 says otherwise. This table is also `expected.json` (Task M-2). A = Active, S = Stopped, ×n = `series_count`, date = last payment.

| # | SIP rows | December | Journal | # | SIP rows | December | Journal |
|---|---|---|---|---|---|---|---|
| 1 | S 5 Sep | none | 0 | 15 | S 5 Nov | none | 0 |
| 2 | S 5 Aug | none | 1 | 16 | A 5 Dec | paid 5 | 1 |
| 3 | S 5 Jul | none | 1 | 17 | S ×4 24 Aug | none | 1 |
| 4 | A 5 Dec | paid 5 | 0 | 18 | A 5 Oct | none | 0 |
| 5 | S 5 May | none | 1 | 19 | A 20 Dec | paid 20 | 0 |
| 6 | S 5 May | none | 1 | 20 | A 5 Dec | paid 5 | 0 |
| 7 | A 5 Aug | expected 5 | 0 | 21 | A 25 May | expected 25 | 0 |
| 8 | A 5 Dec, S 20 Apr | paid 5 | 0 | 22 | S 5 May | none | 1 |
| 9 | A 30 Nov | expected 30 | 0 | 23 | A ×2 5 Dec | paid 5 twice | 0 |
| 10 | A 5 Dec (₹7,500) | paid 5 | 0 | 24 | A 5 Dec (₹2,500), S 5 Jun | paid 5 | 1 |
| 11 | S 5 Aug | none | 0 | 25 | A 5 Dec, S 12 Aug (₹3,000) | paid 5 | 1 |
| 12 | S 5 Sep | none | 0 | 26 | A 5 Aug | expected 5 | 0 |
| 13 | no SIP | none | 0 | 27 | A ×20 17 Dec | 13 paid | 0 |
| 14 | S 5 Aug | none | 1 | 28 | A 5 Apr | none | 0 |

The Journal column is Task S2's; until then only the first two columns are checked. The table is what the prototype with 3 payments really answered in the lab, case by case, and it was checked against the rules above. **Every file also holds a second SIP,** ₹2,000 on the 10th in another fund, not in the table: Active in all 28 cases, `expected` on 10 December in cases 7 and 26, no Journal card. Amounts in the database are the paid amount less stamp duty.

- [ ] **Step 3:** Implement. `proto.py` shows the shape; it has the limit 2, a doubled line in `every`, and `group` as a help field you may name better. `investment_withdrawal.py` reads `row.missed` and `row.first_missed` instead of counting months itself, still weighted by `series_count`.
- [ ] **Step 4:** Five tests in `test_sip.py` describe the old rule; change them exactly as the artifact's section 9 says (Stopped SIPs tab). All others stay. Run `T/dashboard`, `T/analytics/test_investment_withdrawal.py`, `T/tax`, `T/search`. Working out the SIPs of the 1,783-transaction family may take at most 20 ms longer than today.
- [ ] **Step 5:** Commits: `SP-1: use the newest statement that lists the fund`, `SP-2, SP-3: follow each SIP, Stopped after three missed payments`, `SP-4: mark expected payments`. SP-2 never goes in without SP-3.

### Task S2: The Journal agrees with the SIP card (SP-6)

**Files:** Modify `app/services/events/generators.py` (`_sip_episodes` 154, `_sip_events` 169). Tests `T/events/test_generators.py` (seven changed answers), new ones in the same file.

**Interfaces:** Consumes `sip_streams`, `statement_date`, `STOP_AFTER_MISSED`, `GRACE_DAYS` from S1.

- [ ] **Step 1: Failing tests**

```python
def test_journal_waits_for_three_whole_months_and_the_card(...):   # last paid 5 Aug: none on 30 Nov, one on 1 Dec
def test_journal_is_never_ahead_of_the_card_for_the_28th(...):     # last paid 28 Aug: none on 4 Dec, one on 5 Dec
def test_quarterly_running_writes_no_card(...): assert cards == []  # [RF]
def test_months_never_uploaded_write_no_card(...): assert cards == []       # units_check == "differs"
def test_stopped_in_an_older_statement_gets_its_card(...): assert len(cards) == 1
def test_running_the_job_twice_writes_one_card(...): ...
```
- [ ] **Step 2:** `every` is the longest interval among the folio's SIPs. The reference date is `min(today, statement_date(...))`. A new episode starts after a gap of more than `3 * every` months. A stopped card is written when `missed_instalments(last, reference) >= 3 * every`, **and** the third due date plus 7 days has passed, **and** `units_check` is not `"differs"`. The wording of the card stays and still names the first two missed months. Cards already written stay.
- [ ] **Step 3:** Seven existing tests get the new answers of the artifact's section 9; the other 31 stay unchanged. Commit `SP-6: the Journal follows the SIP card`. Now the Journal column of the 28 cases is checked too.

## Attached: Docs/orchestration/lt-reference/sip/proto.py

````python
"""Applies the prototype to a throw-away copy of backend/ (never the repo)."""
import sys
from pathlib import Path
b=Path(sys.argv[1]); p=b/"app/services/dashboard/sip.py"; t=p.read_text(encoding="utf8")
new='''
GRACE_DAYS = 7
STOP_AFTER_MISSED = 2


@dataclass
class SipStream:
    paid: list            # [(date, amount)] oldest first
    per_month: int = 1    # more than 1 only for a weekly or daily SIP
    frequent: bool = False
    group: int = 0

    @property
    def last_date(self): return self.paid[-1][0]
    @property
    def first_date(self): return self.paid[0][0]
    @property
    def amount(self): return self.paid[-1][1]
    @property
    def every(self):
        days = [d for d, _ in self.paid]
        gaps = sorted(max(1, round((b - a).days / 30.44)) for a, b in zip(days, days[1:]))
        gaps = sorted(max(1, round((b - a).days / 30.44)) for a, b in list(zip(days, days[1:]))[-6:])
        return gaps[(len(gaps) - 1) // 2] if len(gaps) >= 2 else 1

    def due(self, n): return _add_months_clamped(self.last_date, n * self.every)

    def missed(self, as_of):
        if self.frequent:
            return STOP_AFTER_MISSED if (as_of - self.last_date).days > 30 else 0
        n = 0
        while self.due(n + 1) + timedelta(days=GRACE_DAYS) <= as_of:
            n += 1
        return n


def _without_reversed(transactions):
    paid = [t for t in transactions if t.type == TransactionType.PURCHASE_SIP]
    for rev in (t for t in transactions if t.type == TransactionType.REVERSAL):
        hits = [t for t in paid if 0 <= (rev.date - t.date).days <= 30 and abs(t.units) == abs(rev.units)]
        if hits:
            paid.remove(max(hits, key=lambda t: t.date))
    return sorted(paid, key=lambda t: t.date)


def sip_streams(transactions) -> list[SipStream]:
    clusters = []
    for t in sorted(_without_reversed(transactions), key=lambda t: t.amount):
        if clusters and _same_sip(clusters[-1][0].amount, t.amount):
            clusters[-1].append(t)
        else:
            clusters.append([t])
    streams = []
    for g, cluster in enumerate(clusters):
        rows = sorted(((t.date, t.amount) for t in cluster))
        gaps = sorted((b[0] - a[0]).days for a, b in zip(rows, rows[1:]))
        if len(rows) >= 6 and gaps[len(gaps) // 2] <= 8 and gaps[len(gaps) // 2] > 0:
            recent = sum(1 for d, _ in rows if (rows[-1][0] - d).days < 28)
            streams.append(SipStream(rows, recent, True, g))
            continue
        open_ = []
        for d, a in rows:
            best = None
            for s in open_:
                k = max(1, round((d - s.last_date).days / 30.44))
                off = abs((d - _add_months_clamped(s.last_date, k)).days)
                if off <= GRACE_DAYS and (best is None or (off, k) < best[0]):
                    best = ((off, k), s)
            if best:
                best[1].paid.append((d, a))
            else:
                open_.append(SipStream([(d, a)], group=g))
        streams.extend(open_)
    # A SIP whose amount or day was changed: one ends, another starts within 45 days.
    streams.sort(key=lambda s: s.first_date)
    out = []
    for s in streams:
        prior = [o for o in out if not o.frequent and not s.frequent and 0 < (s.first_date - o.last_date).days <= 45]
        if prior:
            old = max(prior, key=lambda o: o.last_date)
            old.paid.extend(s.paid)
            old.group = s.group
        else:
            out.append(s)
    return out


def _as_of(folio, references, today):
    linked = references.get(folio.id)
    seen = folio.last_seen_as_of if folio.units_check != "differs" else None
    return max((d for d in (linked, seen) if d), default=None) or today


def _stopped(stream, units, as_of): return units <= 0 or stream.missed(as_of) >= STOP_AFTER_MISSED

'''
t=t.replace("from datetime import date\n","from datetime import date, timedelta\n")
i=t.index("def compute_active_sips("); t=t[:i]+new.lstrip()+"\n"+t[i:]
a=t.index("        for series in sip_series(transactions):\n            active"); b_=t.index("    return rows\n",a)
t=t[:a]+'''        as_of = _as_of(folio, references, today)
        merged = {}
        for s in sip_streams(transactions):
            status = "stopped" if _stopped(s, units, as_of) else "active"
            key = (s.group, s.last_date, status)
            merged[key] = (merged[key][0] + s.per_month, max(s, merged[key][1], key=lambda x: x.amount)) if key in merged else (s.per_month, s)
        for (_, last, status), (count, s) in merged.items():
            amount = s.amount
            if status == "stopped" and not include_stopped:
                continue
            scheme = schemes[folio.scheme_id]
            nxt = last
            n = 0
            while nxt < today:
                n += 1
                nxt = last + timedelta(days=7 * n) if s.frequent else s.due(n)
            rows.append(SipRow(scheme_id=str(scheme.id), scheme_name=scheme.name,
                               household_member_id=str(folio.household_member_id),
                               household_member_name=members[folio.household_member_id].name,
                               sip_date=last, sip_amount=f"{amount:.2f}", next_due_date=nxt,
                               series_count=count, status=status))
'''+t[b_:]
a=t.index("        for series in sip_series(transactions):\n            actual"); b_=t.index("            for day, amount in dates:",a)
t=t[:a]+'''        as_of = _as_of(folio, references, today)
        for s in sip_streams(transactions):
            dates = [(d, a) for d, a in s.paid if (d.year, d.month) == (year, month)]
            expected = False
            if not dates and not s.frequent and not _stopped(s, units, as_of):
                n = 1
                while (s.due(n).year, s.due(n).month) < (year, month):
                    n += 1
                due = s.due(n)
                if (due.year, due.month) == (year, month) and due + timedelta(days=GRACE_DAYS) > as_of:
                    dates, expected = [(due, s.amount)], True
'''+t[b_:]
t=t.replace("date=day, amount=f\"{amount:.2f}\", instalment=counts[key])","date=day, amount=f\"{amount:.2f}\", instalment=counts[key], expected=expected)")
p.write_text(t,encoding="utf8",newline="\n")
q=b/"app/services/dashboard/schemas.py"; u=q.read_text(encoding="utf8"); u=u.replace("class SipMonthlyRow(BaseModel):\n","class SipMonthlyRow(BaseModel):\n    expected: bool = False\n"); q.write_text(u,encoding="utf8",newline="\n")

# Journal: same date, same idea of "how often", nothing said about months no statement covers.
g=b/"app/services/events/generators.py"; v=g.read_text(encoding="utf8")
v=v.replace("missed_instalments, sip_series\n","missed_instalments, sip_series, sip_streams, _as_of\n")
v=v.replace("def _sip_episodes(transactions):\n    episodes = []\n","def _sip_episodes(transactions):\n    episodes = []\n    every = max((s.every for s in sip_streams(transactions)), default=1)\n")
v=v.replace("_add_months_clamped(chunk[-1].date.replace(day=1), 2)","_add_months_clamped(chunk[-1].date.replace(day=1), 2 * every)")
v=v.replace("        reference = min(_today(ctx), max(ends)) if ends else _today(ctx)\n","        reference = min(_today(ctx), _as_of(f, {f.id: max(ends)} if ends else {}, _today(ctx)))\n        every = max((s.every for s in sip_streams(transactions)), default=1)\n")
v=v.replace("if i not in changed_old and missed_instalments(s.last_date, reference) >= 2:","if i not in changed_old and f.units_check != \"differs\" and missed_instalments(s.last_date, reference) >= 2 * every:")
g.write_text(v,encoding="utf8",newline="\n")
````
