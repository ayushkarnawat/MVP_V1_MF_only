"""Source-neutral journal facts rebuilt from confirmed, dated portfolio data."""
import calendar
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.models.enums import AssetType, DisclosureBatchStatus, ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNote, JournalNoteLink, PortfolioEvent
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeFundManager, SchemeHolding
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from app.services.analytics.disclosure_diff import RawLine, Thresholds, collapse_lines, diff_funds
from app.services.analytics.equity_universe import is_equity_fund
from app.services.analytics.fund_xray import XrayScheme, pick_top_three, _read_settings
from app.services.analytics.lookthrough import DisclosureScope, build_lookthrough_table
from app.services.analytics.overlap import compute_fund_pair_overlap
from app.services.analytics.schemas import LookthroughCoverage, LookthroughFundAge
from app.services.dashboard.holdings import _LOT_CONSUMING_TYPES, _process_folio_lots
from app.services.dashboard.sip import (
    GRACE_DAYS, STOP_AFTER_MISSED, _add_months_clamped, missed_instalments, sip_series, sip_streams, statement_date,
)
from app.services.events.registry import EventDraft, Generator
from app.services.settings import get_setting

REAL_IMPORT_KINDS = ("new_fund", "sip_stopped", "fund_sold_out")
_ZERO = Decimal("0")
_EQUITY = {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL}


@dataclass(frozen=True)
class SchemeChange:
    scheme_id: uuid.UUID
    occurred_on: date
    text: str


def scheme_changes(db, since: date) -> list[SchemeChange]:
    return []


def _ist_day(when):
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(ZoneInfo("Asia/Kolkata")).date()


def _today(ctx):
    return _ist_day(ctx.now)


def _number(value):
    return str(Decimal(value).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _day(on, year=True):
    return f"{on.day} {on:%b}" + (f" {on.year}" if year else "")


def _month_end(on):
    return on.replace(day=calendar.monthrange(on.year, on.month)[1])


def _event(ctx, kind, subject, on, facts, period=None):
    subject = str(subject)
    return EventDraft(ctx.member_id, kind, subject, on, facts,
                      f"{kind}:{ctx.member_id or ctx.user_id}:{subject}:{period or on.isoformat()}")


def _data(db, ctx):
    folios = list(db.scalars(select(Folio).join(HouseholdMember).where(
        HouseholdMember.user_id == ctx.user_id, Folio.household_member_id == ctx.member_id)))
    schemes = {s.id: s for s in db.scalars(select(Scheme).where(Scheme.id.in_({f.scheme_id for f in folios})))}
    rows = list(db.scalars(select(Transaction).join(Import, Transaction.import_id == Import.id).where(
        Transaction.folio_id.in_([f.id for f in folios]), Transaction.date <= _today(ctx),
        Import.status == ImportStatus.CONFIRMED, Import.confirmed_at <= ctx.now).order_by(Transaction.date, Transaction.id)))
    rows.sort(key=lambda t: (t.date, t.type in _LOT_CONSUMING_TYPES, str(t.id)))
    return folios, schemes, rows


def _units(folios, rows, on):
    result = defaultdict(lambda: _ZERO)
    for f in folios:
        units, _, _ = _process_folio_lots([t for t in rows if t.folio_id == f.id and t.date <= on])
        result[f.scheme_id] += units
    return dict(result)


def _values(db, folios, rows, on, *, partial=False):
    values = {}
    for sid, units in _units(folios, rows, on).items():
        if units <= 0:
            continue
        nav = db.scalar(select(NavHistory).where(NavHistory.scheme_id == sid, NavHistory.date <= on,
                                                NavHistory.date >= on-timedelta(days=10)).order_by(NavHistory.date.desc()).limit(1))
        if nav is None:
            if partial:
                continue
            return None
        values[sid] = units * nav.nav
    return values


def _nav_dates(db, schemes, on):
    return sorted(set(db.scalars(select(NavHistory.date).where(NavHistory.scheme_id.in_(schemes), NavHistory.date <= on))))


def _batches(db, schemes, on):
    result = {}
    for batch in db.scalars(select(DisclosureBatch).where(DisclosureBatch.scheme_id.in_(schemes),
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, DisclosureBatch.as_of_date <= on).order_by(DisclosureBatch.as_of_date.desc())):
        result.setdefault(batch.scheme_id, batch)
    return result


def _lines(db, batch):
    return list(db.scalars(select(SchemeHolding).where(SchemeHolding.batch_id == batch.id)))


def new_fund(db, ctx):
    if ctx.import_id is None:
        return []
    folios, schemes, rows = _data(db, ctx)
    out = []
    for sid, scheme in schemes.items():
        for on in sorted({t.date for t in rows}):
            if _units(folios, rows, on).get(sid, _ZERO) > 0:
                member = db.get(HouseholdMember, ctx.member_id)
                out.append(_event(ctx, "new_fund", sid, on, {"fund": scheme.name, "member": member.name, "date": on.isoformat()}))
                break
    return out


def fund_sold_out(db, ctx):
    if ctx.import_id is None:
        return []
    folios, schemes, rows = _data(db, ctx)
    previous, out = {}, []
    for on in sorted({t.date for t in rows}):
        current = _units(folios, rows, on)
        for sid, units in current.items():
            if units <= 0 and previous.get(sid, _ZERO) > 0:
                out.append(_event(ctx, "fund_sold_out", sid, on, {"fund": schemes[sid].name, "date": on.isoformat()}))
        previous = current
    return out


def _sip_episodes(transactions, limit):
    """A SIP that paused for `limit` whole months or more is a stop and a new start; a shorter pause is one SIP."""
    episodes = []
    for series in sip_series(transactions):
        paid = sorted((t for t in transactions if t.type == TransactionType.PURCHASE_SIP
                       and t.amount in series.amounts), key=lambda t: t.date)
        chunk = []
        for t in paid:
            if chunk and t.date.replace(day=1) > _add_months_clamped(chunk[-1].date.replace(day=1), limit):
                episodes.extend(sip_series(chunk))
                chunk = []
            chunk.append(t)
        episodes.extend(sip_series(chunk))
    return sorted(episodes, key=lambda s: (s.first_date, s.amount))


def _sip_events(db, ctx):
    folios, schemes, rows = _data(db, ctx)
    result = {kind: [] for kind in ("sip_started", "sip_changed", "sip_stopped")}
    for f in folios:
        transactions = [t for t in rows if t.folio_id == f.id]
        links = select(TransactionImport.import_id).join(Transaction, (Transaction.id == TransactionImport.transaction_id)
            & (Transaction.date == TransactionImport.transaction_date)).where(Transaction.folio_id == f.id)
        ends = list(db.scalars(select(Import.statement_to_date).where(
            (Import.id.in_([t.import_id for t in transactions]) | Import.id.in_(links)),
            Import.household_member_id == ctx.member_id, Import.status == ImportStatus.CONFIRMED,
            Import.confirmed_at <= ctx.now, Import.statement_to_date.is_not(None))))
        # The SIP card's date, so the Journal and the card never disagree about what a statement covers.
        reference = min(_today(ctx), statement_date(f, {f.id: max(ends)} if ends else {}, _today(ctx)))
        # The folio's longest interval, so a quarterly SIP is not called stopped between two payments.
        limit = STOP_AFTER_MISSED * max((s.every for s in sip_streams(transactions, reference)), default=1)
        series = _sip_episodes(transactions, limit)

        def identity(s):
            amount = min(t.amount for t in transactions if t.type == TransactionType.PURCHASE_SIP
                         and t.date == s.first_date and t.amount in s.amounts)
            # Keep the identity when an older statement extends an episode.
            prior = db.scalars(select(PortfolioEvent).where(
                PortfolioEvent.user_id == ctx.user_id, PortfolioEvent.member_id == ctx.member_id,
                PortfolioEvent.kind == "sip_started", PortfolioEvent.subject.startswith(f"{f.id}/"),
                PortfolioEvent.occurred_on >= s.first_date, PortfolioEvent.occurred_on <= s.last_date,
            ).order_by(PortfolioEvent.created_at, PortfolioEvent.id))
            for event in prior:
                if Decimal(event.subject.rsplit("/", 1)[-1]) in s.amounts:
                    return event.subject
            return f"{f.id}/{s.first_date}/{amount:.2f}"

        changed_old, changed_new = set(), set()
        for i, old in enumerate(series):
            month = _add_months_clamped(old.last_date.replace(day=1), 1)
            stopping = [s for s in series if s.last_date.replace(day=1) == old.last_date.replace(day=1)]
            starting = [(j, s) for j, s in enumerate(series) if s.first_date.replace(day=1) == month]
            parallel = [s for s in series if s.first_date < month and s.last_date >= month]
            if len(stopping) == len(starting) == 1 and not parallel and old.parallel == 1 and starting[0][1].parallel == 1:
                j, new = starting[0]
                changed_old.add(i)
                changed_new.add(j)
                subject = f"{identity(old)}/{new.first_date}"
                result["sip_changed"].append(_event(ctx, "sip_changed", subject, new.first_date,
                    {"fund": schemes[f.scheme_id].name, "previous_amount": _number(old.amount),
                     "amount": _number(new.amount), "month": month.strftime("%B")}))
        for i, s in enumerate(series):
            facts = {"fund": schemes[f.scheme_id].name, "amount": _number(s.amount),
                     "series_count": str(s.parallel), "date": s.first_date.isoformat()}
            subject = identity(s)
            if i not in changed_new:
                original = date.fromisoformat(subject.split("/")[1])
                result["sip_started"].append(_event(ctx, "sip_started", subject, original,
                    {**facts, "date": original.isoformat()}))
            # Whole months, and the card's own limit too: late in a month the card needs a few days longer.
            card_agrees = _add_months_clamped(s.last_date, limit) + timedelta(days=GRACE_DAYS) <= reference
            if (i not in changed_old and f.units_check != "differs" and card_agrees
                    and missed_instalments(s.last_date, reference) >= limit):
                first = _add_months_clamped(s.last_date.replace(day=1), 1)
                second = _add_months_clamped(first, 1)
                result["sip_stopped"].append(_event(ctx, "sip_stopped", subject, _month_end(second),
                    {**facts, "first_month": first.strftime("%B"), "second_month": second.strftime("%B")}))
    return result


def sip_started(db, ctx):
    return _sip_events(db, ctx)["sip_started"] if ctx.import_id else []


def sip_changed(db, ctx):
    return _sip_events(db, ctx)["sip_changed"] if ctx.import_id else []


def sip_stopped(db, ctx):
    return _sip_events(db, ctx)["sip_stopped"] if ctx.import_id is None else []


def statement_imported(db, ctx):
    if ctx.import_id is None:
        return []
    imp = db.get(Import, ctx.import_id)
    if imp is None or imp.household_member_id != ctx.member_id:
        return []
    member = db.get(HouseholdMember, ctx.member_id)
    if member is None or member.user_id != ctx.user_id:
        return []
    return [_event(ctx, "statement_imported", imp.id, _ist_day(imp.confirmed_at),
                   {"member": member.name, "date": (imp.statement_to_date or _today(ctx)).isoformat()})]


def overlap_rising(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    held = {sid for sid, units in _units(folios, txns, _today(ctx)).items() if units > 0}
    current = _batches(db, held, _today(ctx))
    rise = get_setting(db, "journal.overlap_rise_pct", Decimal("10"), on=_today(ctx))
    out = []
    for a, b in combinations(sorted(current, key=str), 2):
        on = min(current[a].as_of_date, current[b].as_of_date)
        now_batches = _batches(db, (a, b), on)
        before = _month_end(_add_months_clamped(on, -3))
        previous = _batches(db, (a, b), before)
        if len(previous) < 2 or any(previous[s].id == now_batches[s].id for s in (a, b)):
            continue
        if any(_units(folios, txns, before).get(s, _ZERO) <= 0 for s in (a, b)):
            continue
        now_rows = {s: _lines(db, now_batches[s]) for s in (a, b)}
        old_rows = {s: _lines(db, previous[s]) for s in (a, b)}
        if any(not now_rows[s] or not old_rows[s] or not is_equity_fund(schemes[s].sebi_category,
            sum((r.pct_to_nav for r in now_rows[s] if r.asset_type == AssetType.EQUITY_DOMESTIC), _ZERO)) for s in (a, b)):
            continue
        pct = compute_fund_pair_overlap(now_rows[a], now_rows[b]).overlap_pct
        old = compute_fund_pair_overlap(old_rows[a], old_rows[b]).overlap_pct
        if pct-old >= rise:
            names = sorted([schemes[a].name, schemes[b].name])
            out.append(_event(ctx, "overlap_rising", f"{a}/{b}", on,
                {"fund_a": names[0], "fund_b": names[1], "pct": _number(pct), "previous_pct": _number(old),
                 "previous_month": min(previous[a].as_of_date, previous[b].as_of_date).strftime("%B")}))
    return out


def xray_big_change(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    values = _values(db, folios, txns, _today(ctx))
    if not values:
        return []
    batches = _batches(db, values, _today(ctx))
    selection = []
    for sid, value in values.items():
        domestic = sum((r.pct_to_nav for r in _lines(db, batches[sid]) if r.asset_type == AssetType.EQUITY_DOMESTIC), _ZERO) if sid in batches else None
        s = schemes[sid]
        selection.append(XrayScheme(sid, s.name, s.amc_name, s.sebi_category, domestic, value))
    settings, actions = _read_settings(db, _today(ctx))
    thresholds = Thresholds(settings.change_pct, settings.highlight_pct, settings.highlight_sector_pct)
    out = []
    for fund in pick_top_three(selection).funds:
        batch = batches[fund.scheme_id]
        previous = _batches(db, (fund.scheme_id,), batch.as_of_date-timedelta(days=1)).get(fund.scheme_id)
        if previous is None:
            continue
        old, current = _lines(db, previous), _lines(db, batch)
        if not old or not current:
            continue
        def stocks(rows):
            return collapse_lines([RawLine(r.isin, r.instrument_name, r.sector_raw, r.asset_type, r.pct_to_nav) for r in rows], {})
        diff = diff_funds(stocks(old), stocks(current), thresholds, actions)
        if diff.new_count + diff.exited_count >= 1:
            out.append(_event(ctx, "xray_big_change", fund.scheme_id, batch.as_of_date,
                {"fund": fund.name, "new": str(diff.new_count), "exited": str(diff.exited_count)}))
    return out


def _stock_table(db, ctx, folios, schemes, txns, on):
    values = _values(db, folios, txns, on, partial=True)
    if not values:
        return None
    selected = _batches(db, values, on)
    rows, ages = [], {}
    for sid, batch in list(selected.items()):
        lines = _lines(db, batch)
        if not lines:
            del selected[sid]
            continue
        rows.extend(lines)
        ages[sid] = LookthroughFundAge(scheme_id=sid, scheme_name=schemes[sid].name,
                                       holdings_as_of=batch.as_of_date, cadence="monthly", age_tag=None)
    total = sum(values.values(), _ZERO)
    covered = sum((values[sid] for sid in selected), _ZERO)
    named = lambda sid: {"scheme_id": sid, "scheme_name": schemes[sid].name}
    missing = [sid for sid, units in _units(folios, txns, on).items() if units > 0 and sid not in values]
    coverage = LookthroughCoverage(covered_value_pct=covered/total*100, not_published_yet=[],
        not_available_from_amc=[named(sid) for sid in values if sid not in selected],
        missing_value_schemes=[named(sid) for sid in missing], funds=list(ages.values()))
    scope = DisclosureScope([ctx.member_id], values, total, covered, schemes, selected, rows, ages, on, coverage)
    return build_lookthrough_table(scope)


def stock_exposure(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    dates = {b.as_of_date for b in db.scalars(select(DisclosureBatch).where(
        DisclosureBatch.scheme_id.in_(schemes), DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date <= _today(ctx)))}
    dates.update(_nav_dates(db, schemes, _today(ctx)))
    dates.update(t.date for t in txns)
    dates = sorted(dates)
    line = get_setting(db, "journal.stock_line_pct", Decimal("5"), on=_today(ctx))
    old, out = None, []
    for on in dates:
        current = _stock_table(db, ctx, folios, schemes, txns, on)
        if old is not None and current is not None:
            before = {r.isin: r.exposure_pct for r in old.rows if r.isin and r.asset_type in _EQUITY}
            out.extend(_event(ctx, "stock_exposure", r.isin, on, {"stock": r.instrument_name,
                "pct": _number(r.exposure_pct), "previous_pct": _number(before.get(r.isin, _ZERO)),
                "coverage_pct": _number(current.coverage.covered_value_pct),
                "missing_value_count": str(len(current.coverage.missing_value_schemes))})
                for r in current.rows if r.isin and r.asset_type in _EQUITY
                and r.exposure_pct >= line > before.get(r.isin, _ZERO))
        old = current
    return out


def fund_under_small(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    dates = _nav_dates(db, schemes, _today(ctx))
    if len(dates) < 2:
        return []
    old, current = (_values(db, folios, txns, on) for on in dates[-2:])
    if not old or not current:
        return []
    old_total, total = sum(old.values(), _ZERO), sum(current.values(), _ZERO)
    line = get_setting(db, "overview.small_holding_pct", Decimal("2"), on=_today(ctx))
    return [_event(ctx, "fund_under_small", sid, dates[-1], {"fund": schemes[sid].name,
        "pct": _number(value/total*100), "previous_pct": _number(old[sid]/old_total*100)})
        for sid, value in current.items() if sid in old and value/total*100 < line <= old[sid]/old_total*100]


def manager_changed(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    out = []
    for sid, units in _units(folios, txns, _today(ctx)).items():
        if units <= 0:
            continue
        periods = defaultdict(list)
        for row in db.scalars(select(SchemeFundManager).where(SchemeFundManager.scheme_id == sid,
            SchemeFundManager.reference_period <= _today(ctx)).order_by(SchemeFundManager.reference_period.desc())):
            periods[row.reference_period].append(row)
        if len(periods) < 2:
            continue
        current, previous = list(periods.values())[:2]
        if {r.manager_name for r in current} == {r.manager_name for r in previous}:
            continue
        old_names = {r.manager_name for r in previous}
        added = [r for r in current if r.manager_name not in old_names]
        on = min((r.managing_since for r in added if r.managing_since), default=max(periods).replace(day=1))
        if on > _today(ctx):
            continue
        out.append(_event(ctx, "manager_changed", sid, on, {"fund": schemes[sid].name,
            "date": on.isoformat(), "managers": ", ".join(sorted(r.manager_name for r in current))}, max(periods).isoformat()))
    return out


def scheme_changed(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    held = _units(folios, txns, _today(ctx))
    return [_event(ctx, "scheme_changed", c.scheme_id, c.occurred_on, {"text": c.text})
        for c in scheme_changes(db, ctx.window.first_date if ctx.window else _today(ctx))
        if held.get(c.scheme_id, _ZERO) > 0 and c.occurred_on <= _today(ctx)]


def big_market_day(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    dates = _nav_dates(db, schemes, _today(ctx))
    moves = []
    for before, on in zip(dates, dates[1:]):
        if on.year != _today(ctx).year:
            continue
        prior = _values(db, folios, txns, before)
        if not prior:
            continue
        units = _units(folios, txns, before)
        value = _ZERO
        for sid in prior:
            price = db.scalar(select(NavHistory.nav).where(NavHistory.scheme_id == sid,
                NavHistory.date <= on, NavHistory.date >= on-timedelta(days=10)).order_by(NavHistory.date.desc()).limit(1))
            if price is None:
                break
            value += units[sid]*price
        else:
            total = sum(prior.values(), _ZERO)
            moves.append((on, (value-total)/total*100))
    if len(moves) < 20 or moves[-1][1] == 0 or any(abs(pct) >= abs(moves[-1][1]) for _, pct in moves[:-1]):
        return []
    on, pct = moves[-1]
    return [_event(ctx, "big_market_day", "portfolio", on, {"pct": _number(pct), "date": on.isoformat()})]


def long_silence(db, ctx):
    if ctx.import_id:
        return []
    folios, schemes, txns = _data(db, ctx)
    months = get_setting(db, "journal.silence_months", 12, on=_today(ctx))
    out = []
    for sid, units in _units(folios, txns, _today(ctx)).items():
        if units <= 0:
            continue
        first = next(t.date for t in txns if any(f.id == t.folio_id and f.scheme_id == sid for f in folios))
        notes = list(db.scalars(select(JournalNote).join(JournalNoteLink).where(JournalNote.user_id == ctx.user_id,
            JournalNote.deleted_at.is_(None), JournalNote.note_date <= _today(ctx),
            JournalNoteLink.kind == "scheme", JournalNoteLink.target_id == str(sid))))
        def in_scope(note):
            members = set(db.scalars(select(JournalNoteLink.target_id).where(
                JournalNoteLink.note_id == note.id, JournalNoteLink.kind == "member")))
            return not members or str(ctx.member_id) in members
        notes = [n for n in notes if in_scope(n)]
        anchor = max((n.note_date for n in notes), default=first)
        if _add_months_clamped(anchor, months) > _today(ctx):
            continue
        elapsed = (_today(ctx).year-anchor.year)*12 + _today(ctx).month-anchor.month - (_today(ctx).day < anchor.day)
        out.append(_event(ctx, "long_silence", sid, _add_months_clamped(anchor, months),
            {"fund": schemes[sid].name, "months": str(elapsed), "since_purchase": "false" if notes else "true"}, anchor.isoformat()))
    return out


def facts_text(event, names) -> str:
    f, kind = event.facts, event.kind
    fund = f.get("fund", names.get(event.subject, event.subject))
    if kind == "new_fund":
        return f"{fund} appeared in {f['member']}'s {_day(date.fromisoformat(f['date']), False)} statement."
    if kind == "fund_sold_out":
        return f"{fund} was fully sold on {_day(date.fromisoformat(f['date']))}."
    if kind == "sip_started":
        return f"{fund}: an SIP of ₹{f['amount']} started on {_day(date.fromisoformat(f['date']))}."
    if kind == "sip_changed":
        return f"{fund}: SIP amount changed from ₹{f['previous_amount']} to ₹{f['amount']} in {f['month']}."
    if kind == "sip_stopped":
        return f"{fund}: no SIP instalment in {f['first_month']} or {f['second_month']}."
    if kind == "statement_imported":
        return f"{f['member']}'s statement through {_day(date.fromisoformat(f['date']))} was imported."
    if kind == "overlap_rising":
        return f"{f['fund_a']} and {f['fund_b']} now share {Decimal(f['pct']):g}% of their holdings, up from {Decimal(f['previous_pct']):g}% in {f['previous_month']}.".replace(".0%", "%")
    if kind == "xray_big_change":
        return f"{fund} added {f['new']} stock{'s' if f['new'] != '1' else ''} and exited {f['exited']}."
    if kind == "stock_exposure":
        return f"{f['stock']} is now {f['pct']}% of your money across funds."
    if kind == "fund_under_small":
        return f"{fund} is now {f['pct']}% of your portfolio."
    if kind == "manager_changed":
        return f"{fund} has a new fund manager from {_day(date.fromisoformat(f['date']))}."
    if kind == "scheme_changed":
        return f["text"]
    if kind == "big_market_day":
        return f"Your portfolio moved {f['pct'].replace('-', '−')}% on {_day(date.fromisoformat(f['date']), False)}, the largest move this year."
    if kind == "long_silence":
        since = "since you bought it" if f["since_purchase"] == "true" else "in"
        return f"No notes on {fund} {since} {f['months']} months ago." if since != "in" else f"No notes on {fund} in {f['months']} months."
    raise ValueError(f"Unknown event kind: {kind}")


GENERATORS: dict[str, Generator] = {fn.__name__: fn for fn in (
    new_fund, fund_sold_out, sip_started, sip_changed, statement_imported, sip_stopped,
    overlap_rising, xray_big_change, stock_exposure, fund_under_small, manager_changed,
    scheme_changed, big_market_day, long_silence,
)}
