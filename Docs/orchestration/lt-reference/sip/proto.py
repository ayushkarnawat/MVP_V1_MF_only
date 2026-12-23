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
