"""Retirement / spending simulation across 1,000 lives (B6)."""
from datetime import date
from decimal import Decimal

from app.services.mira.goals import add_months
from app.services.mira.lives.returns import Months
from app.services.mira.lives.shape import (
    INFLATION,
    NUM_LIVES,
    draw_blocks,
    drawdown_stats,
    fall_line,
    make_columns,
    make_slider,
    missing_block,
    short_rupees,
    text_or_key,
)
from app.services.mira.money_text import day
from app.services.mira.schemas import Lang, LivesIn, LivesOut, Marker, OneLife, Point, Row
from app.services.mira.templates import say


def _spend_sliders(body: LivesIn, years: int, spend_val: Decimal, language: Lang) -> list:
    pot_val = Decimal(body.pot)
    return [
        make_slider('spend_monthly', text_or_key('lives.slider.spend_monthly', language), 20000, max(200000, int(spend_val) * 2), 5000, spend_val, 'inr', language),
        make_slider('years', text_or_key('lives.slider.years_last', language), 10, max(30, years), 1, years, 'years', language),
        make_slider('pot', text_or_key('lives.slider.pot_spend', language), 0, max(int(pot_val * 2), 1000000), 100000, pot_val, 'inr', language),
    ]


def _simulate_spend(path: list[float], pot: float, spend: float) -> tuple[float, int, float, list[float]]:
    up = INFLATION ** (1.0 / 12.0)
    v = pot
    w = spend
    out = 0
    series = [v]
    for m, r in enumerate(path):
        v = (v - w) * max(1e-9, 1.0 + r)
        w *= up
        if v <= 0:
            v = 0.0
            out = m + 1
            series.append(v)
            break
        series.append(v)
    n = len(path)
    sort_val = float(out - n) if out else v
    return v, out, sort_val, series


def _note_text(months: Months, language: Lang) -> str:
    parts = [say('lives.note', language)]
    for filled in months.filled_from:
        parts.append(say('lives.borrowed', language, fund=filled.scheme_name, date=day(filled.before_date, language)))
    if months.has_gold_or_property:
        parts.append(text_or_key('lives.gold_property_excluded', language))
    return ' '.join(parts)


def run_spend(body: LivesIn, months: Months, seed: int, *, today: date, language: Lang) -> LivesOut:
    years = max(1, body.years or 25)
    n_months = years * 12
    spend_dec = Decimal(body.spend_monthly or body.monthly or '60000')
    spend = float(spend_dec)
    pot = float(body.pot)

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
            sliders=_spend_sliders(body, years, spend_dec, language),
            note=_note_text(months, language),
            missing=missing_block(months.months_of_history, language),
            months_of_history=months.months_of_history,
        )

    paths = draw_blocks(months.values, seed, n_months)
    outcomes: list[tuple[int, float, int, float]] = []
    for k, path in enumerate(paths):
        v, out, sort_val, _ = _simulate_spend(path, pot, spend)
        outcomes.append((k, v, out, sort_val))

    so = sorted(outcomes, key=lambda x: x[3])
    reached = sum(1 for _, _, out, _ in outcomes if out == 0)
    c2 = max(so[950][1], 1e5)

    entries: list[tuple[int, float, bool]] = []
    for k, v, out, _ in outcomes:
        pos = 0.42 * (out / n_months) if out else 0.42 + 0.58 * (v / c2)
        entries.append((k, pos, out == 0))

    columns = make_columns(
        entries,
        lo=0.0,
        hi=1.0,
        align_frac=0.42,
        from_label=say('lives.edge.early', language),
        to_label=say('lives.edge.over', language),
    )

    def _say_row(item: tuple[int, float, int, float]) -> str:
        _, v, out, _ = item
        if out:
            yr = add_months(today, out).year
            return say('lives.value.out', language, year=yr)
        return say('lives.value.left', language, amount=short_rupees(v, language))

    tiles = [
        Row(label=text_or_key('lives.tile.lasts', language), value=say('lives.tile.of', language, n=reached)),
        Row(label=text_or_key('lives.tile.middle', language), value=_say_row(so[500])),
        Row(label=text_or_key('lives.tile.p10', language), value=_say_row(so[100])),
    ]
    return LivesOut(
        total=NUM_LIVES,
        reached=reached,
        columns=columns,
        markers=[Marker(label=say('lives.marker.lasts', language, years=years), at='0.42')],
        tiles=tiles,
        per_goal=[],
        sentence=say('lives.spend', language, reached=reached, years=years),
        help=None,
        try_that=None,
        sliders=_spend_sliders(body, years, spend_dec, language),
        note=_note_text(months, language),
        missing=None,
        months_of_history=months.months_of_history,
    )


def one_spend(body: LivesIn, months: Months, seed: int, life: int, *, today: date, language: Lang) -> OneLife:
    years = max(1, body.years or 25)
    n_months = years * 12
    spend = float(body.spend_monthly or body.monthly or '60000')
    pot = float(body.pot)

    path = draw_blocks(months.values, seed, n_months, n_lives=life + 1)[life]
    v, out, _, series = _simulate_spend(path, pot, spend)
    ok = out == 0
    dd, at = drawdown_stats(path[:len(series) - 1] or path[:1])
    dd_pct = round(-dd * 100)
    fall_year = add_months(today, at).year

    step = 3
    points = [
        Point(x=str(i), y=str(round(val, 2)))
        for i, val in enumerate(series)
        if i % step == 0 or i == len(series) - 1
    ]
    if ok:
        sentence = say('lives.one.reached', language, life=life + 1, left=short_rupees(v, language))
        big = short_rupees(v, language)
    else:
        ran_out_year = add_months(today, out).year
        sentence = say('lives.one.ran_out', language, life=life + 1, year=ran_out_year)
        big = str(ran_out_year)
    tail = fall_line(dd_pct, fall_year, language)
    return OneLife(
        life=life,
        reached=ok,
        sentence=sentence,
        big=big,
        tail=tail,
        target='0',
        points=points,
    )
