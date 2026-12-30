"""Single savings goal simulation across 1,000 lives (B6)."""
import math
from datetime import date
from decimal import Decimal

from app.services.mira.lives.returns import Months
from app.services.mira.lives.shape import (
    NUM_LIVES,
    build_prefix,
    draw_blocks,
    drawdown_stats,
    make_columns,
    make_slider,
    missing_block,
    short_rupees,
    text_or_key,
)
from app.services.mira.money_text import day
from app.services.mira.schemas import Lang, LivesIn, LivesOut, Marker, OneLife, Point, Row
from app.services.mira.templates import say


def _years_for(body: LivesIn, today: date) -> float:
    if body.years is not None:
        return max(1.0, float(body.years))
    if body.target_date:
        dt = date.fromisoformat(body.target_date)
        return max(1.0, (dt - today).days / 365.25)
    return 3.0


def _note_text(months: Months, language: Lang) -> str:
    parts = [say('lives.note', language)]
    for filled in months.filled_from:
        parts.append(say('lives.borrowed', language, fund=filled.scheme_name, date=day(filled.before_date, language)))
    if months.has_gold_or_property:
        parts.append(text_or_key('lives.gold_property_excluded', language))
    return ' '.join(parts)


def _save_sliders(body: LivesIn, years_val: float, target_val: float, language: Lang) -> list:
    pot_val = Decimal(body.pot)
    monthly_val = Decimal(body.monthly)
    tgt_dec = Decimal(str(round(target_val)))
    max_tgt = max(int(tgt_dec * 2), 1000000)
    min_tgt = max(50000, int(tgt_dec * Decimal('0.4')))
    return [
        make_slider('monthly', text_or_key('lives.slider.monthly', language), 0, max(50000, int(monthly_val) * 2), 1000, monthly_val, 'inr', language),
        make_slider('years', text_or_key('lives.slider.years', language), 1, 10, 1, round(years_val), 'years', language),
        make_slider('amount', text_or_key('lives.slider.amount', language), min_tgt, max_tgt, 50000, tgt_dec, 'inr', language),
        make_slider('pot', text_or_key('lives.slider.pot', language), 0, max(int(pot_val * 2), 1000000), 50000, pot_val, 'inr', language),
    ]


def run_save(body: LivesIn, months: Months, seed: int, *, goal_label: str, today: date, language: Lang) -> LivesOut:
    years_val = _years_for(body, today)
    n_months = max(1, round(years_val * 12))
    target = float(body.amount or '0')
    pot = float(body.pot)
    monthly = float(body.monthly)

    if months.months_of_history < 36:
        return LivesOut(
            total=NUM_LIVES,
            reached=0,
            columns=[],
            markers=[],
            tiles=[],
            per_goal=[],
            sentence=say('lives.missing', language, months=months.months_of_history),
            help=None,
            try_that=None,
            sliders=_save_sliders(body, years_val, target, language),
            note=_note_text(months, language),
            missing=missing_block(months.months_of_history, language),
            months_of_history=months.months_of_history,
        )

    paths = draw_blocks(months.values, seed, n_months)
    results: list[tuple[int, float, bool]] = []
    for k, path in enumerate(paths):
        g_arr, s_arr = build_prefix(path)
        v = pot * g_arr[n_months] + monthly * g_arr[n_months] * s_arr[n_months]
        results.append((k, v, v >= target))

    sorted_vals = sorted(r[1] for r in results)
    reached = sum(1 for _, _, ok in results if ok)
    hi = max(target * 2.4, sorted_vals[990], 1e5)
    columns = make_columns(results, lo=0.0, hi=hi, align_frac=None)

    target_dt = date.fromisoformat(body.target_date) if body.target_date else date(today.year + round(years_val), today.month, min(today.day, 28))
    date_str = day(target_dt, language)
    tiles = [
        Row(label=text_or_key('lives.tile.reached', language), value=f'{reached} / 1,000'),
        Row(label=text_or_key('lives.tile.middle', language), value=short_rupees(sorted_vals[500], language)),
        Row(label=text_or_key('lives.tile.p10', language), value=short_rupees(sorted_vals[100], language)),
    ]
    markers = [Marker(label=short_rupees(target, language), at=str(round(target)))]
    return LivesOut(
        total=NUM_LIVES,
        reached=reached,
        columns=columns,
        markers=markers,
        tiles=tiles,
        per_goal=[],
        sentence=say('lives.save', language, reached=reached, goal=goal_label, date=date_str),
        help=None,
        try_that=None,
        sliders=_save_sliders(body, years_val, target, language),
        note=_note_text(months, language),
        missing=None,
        months_of_history=months.months_of_history,
    )


def one_save(body: LivesIn, months: Months, seed: int, life: int, *, today: date, language: Lang) -> OneLife:
    years_val = _years_for(body, today)
    n_months = max(1, round(years_val * 12))
    target = float(body.amount or '0')
    pot = float(body.pot)
    monthly = float(body.monthly)

    path = draw_blocks(months.values, seed, n_months)[life]
    v = pot
    series = [v]
    for r in path:
        v = (v + monthly) * max(1e-9, 1.0 + r)
        series.append(v)

    ok = v >= target
    dd, at = drawdown_stats(path)
    dd_pct = round(-dd * 100)
    fall_year = today.year + math.ceil(at / 12)
    step = 1 if n_months <= 24 else 3
    points = [
        Point(x=str(i), y=str(round(val, 2)))
        for i, val in enumerate(series)
        if i % step == 0 or i == len(series) - 1
    ]
    if ok:
        sentence = say('lives.one.reached', language, life=life + 1, left=short_rupees(v - target, language))
    else:
        sentence = say('lives.one.short', language, life=life + 1, short=short_rupees(target - v, language))
    tail = text_or_key('lives.one.drawdown', language, pct=dd_pct, year=fall_year)
    return OneLife(
        life=life,
        reached=ok,
        sentence=sentence,
        big=short_rupees(v, language),
        tail=tail,
        target=str(round(target)),
        points=points,
    )
