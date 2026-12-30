"""All goals together: shared pot, priority by date, and best single nudge (B6)."""
import math
from datetime import date
from decimal import Decimal

from app.services.mira.goals import cost_by_then, is_movable
from app.services.mira.lives.returns import Months
from app.services.mira.lives.shape import (
    INFLATION,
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
from app.services.mira.schemas import (
    Goal,
    Lang,
    LivesIn,
    LivesOut,
    Marker,
    OneLife,
    PerGoal,
    Point,
    Row,
    TryThat,
)
from app.services.mira.templates import say


def _goal_spec(g: Goal, moves: dict[str, int], today: date, extra_years: int = 0) -> tuple[str, str, int, float, bool]:
    base_years = max(1, round((date.fromisoformat(g.target_date) - today).days / 365.25)) if g.target_date else 3
    movable = is_movable(g.kind)
    move_by = moves.get(g.id, 0) if movable else 0
    eff_years = max(1, min(10, base_years + move_by + (extra_years if movable else 0)))
    amt = Decimal(g.amount_today or '0')
    eff_cost = float(cost_by_then(amt, eff_years))
    return g.id, g.name, eff_years, eff_cost, movable


def _eval_pots(
    prefixes: list[tuple[list[float], list[float]]],
    spec: list[tuple[str, int, float]],
    pot: float,
    monthly: float,
) -> list[tuple[float, float, list[bool]]]:
    """Evaluate all 1,000 lives using precomputed G and S arrays."""
    out: list[tuple[float, float, list[bool]]] = []
    for g_arr, s_arr in prefixes:
        v = pot
        m = 0
        sh = 0.0
        hit: list[bool] = []
        for _, n_m, cost in spec:
            if n_m > m:
                v = v * (g_arr[n_m] / g_arr[m]) + monthly * g_arr[n_m] * (s_arr[n_m] - s_arr[m])
                m = n_m
            if v >= cost:
                hit.append(True)
                v -= cost
            else:
                hit.append(False)
                sh += cost - v
                v = 0.0
        out.append((v, sh, hit))
    return out


def _count_ok(prefixes: list[tuple[list[float], list[float]]], spec: list[tuple[str, int, float]], pot: float, monthly: float) -> int:
    return sum(1 for _, sh, _ in _eval_pots(prefixes, spec, pot, monthly) if sh == 0.0)


def _all_sliders(body: LivesIn, language: Lang) -> list:
    pot_val = Decimal(body.pot)
    monthly_val = Decimal(body.monthly)
    return [
        make_slider('monthly', text_or_key('lives.slider.monthly', language), 0, max(100000, int(monthly_val) * 2), 1000, monthly_val, 'inr', language),
        make_slider('pot', text_or_key('lives.slider.pot', language), 0, max(int(pot_val * 2), 1000000), 50000, pot_val, 'inr', language),
    ]


def _note_text(months: Months, language: Lang) -> str:
    parts = [say('lives.note', language)]
    for filled in months.filled_from:
        parts.append(say('lives.borrowed', language, fund=filled.scheme_name, date=day(filled.before_date, language)))
    if months.has_gold_or_property:
        parts.append(text_or_key('lives.gold_property_excluded', language))
    return ' '.join(parts)


def run_together(body: LivesIn, months: Months, goals: list[Goal], seed: int, *, today: date, language: Lang) -> LivesOut:
    moves = body.moves or {}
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
            sliders=_all_sliders(body, language),
            note=_note_text(months, language),
            missing=missing_block(months.months_of_history, language),
            months_of_history=months.months_of_history,
        )

    on_set = set(body.goal_ids)
    specs = sorted((_goal_spec(g, moves, today) for g in goals), key=lambda s: s[2])
    max_months = max((s[2] * 12 for s in specs), default=12) + 12  # one more year: "try that" moves a goal by one
    paths = draw_blocks(months.values, seed, max_months)
    prefixes = [build_prefix(p) for p in paths]

    on_specs = [(gid, yrs * 12, cost) for gid, _, yrs, cost, _ in specs if gid in on_set]
    outcomes = _eval_pots(prefixes, on_specs, pot, monthly)
    reached = sum(1 for _, sh, _ in outcomes if sh == 0.0)

    so = sorted(
        ((k, v, sh, -sh if sh > 0 else v) for k, (v, sh, _) in enumerate(outcomes)),
        key=lambda x: x[3],
    )
    a_val = max(so[20][2], 1e5)
    c_val = max(so[980][1], 1e5)
    z = min(0.8, max(0.12, a_val / (a_val + c_val)))
    entries: list[tuple[int, float, bool]] = [
        (k, z * (1.0 - sh / a_val) if sh > 0 else z + (1.0 - z) * (v / c_val), sh == 0.0)
        for k, (v, sh, _) in enumerate(outcomes)
    ]
    columns = make_columns(entries, lo=0.0, hi=1.0, align_frac=z)

    on_index = {gid: idx for idx, (gid, _, _) in enumerate(on_specs)}
    per_goal: list[PerGoal] = []
    for gid, name, yrs, cost, movable in specs:
        is_on = gid in on_set
        alone = _count_ok(prefixes, [(gid, yrs * 12, cost)], pot, monthly)
        tg = sum(1 for _, _, hit in outcomes if hit[on_index[gid]]) if is_on else 0
        when_str = f'{yrs} साल' if language == 'hi' else f'{yrs} {"year" if yrs == 1 else "years"}'
        note_str = (
            text_or_key('lives.per_goal.status', language, alone=alone, together=tg)
            if is_on else text_or_key('lives.per_goal.off', language)
        )
        per_goal.append(PerGoal(
            goal_id=gid,
            name=f'{name}, {short_rupees(cost, language)}',
            when=when_str,
            note=note_str,
            alone=alone,
            together=tg,
            on=is_on,
            movable=movable,
            can_sooner=movable and yrs > 1,
            can_later=movable and yrs < 10,
        ))

    help_text: str | None = None
    try_that: TryThat | None = None
    if on_specs and reached < 950:
        best_count = reached
        best_kind: str | None = None
        best_goal_id: str | None = None
        best_goal_name: str = ''

        for gid, name, yrs, _, movable in specs:
            if gid not in on_set or not movable or yrs >= 10:
                continue
            cand_specs = sorted(
                (
                    (g_id, (yrs + 1) * 12 if g_id == gid else g_yrs * 12, g_cost * INFLATION if g_id == gid else g_cost)
                    for g_id, _, g_yrs, g_cost, _ in specs if g_id in on_set
                ),
                key=lambda x: x[1],
            )
            c = _count_ok(prefixes, cand_specs, pot, monthly)
            if c > best_count:
                best_count = c
                best_kind = 'move'
                best_goal_id = gid
                best_goal_name = name

        if monthly + 5000 <= 100000:
            c5 = _count_ok(prefixes, on_specs, pot, monthly + 5000)
            if c5 > best_count:
                best_count = c5
                best_kind = 'more'

        if best_kind == 'move' and best_goal_id is not None:
            help_text = say('lives.help.later', language, goal=best_goal_name, reached=best_count)
            try_that = TryThat(move=best_goal_id)
        elif best_kind == 'more':
            help_text = say('lives.help.more', language, reached=best_count)
            try_that = TryThat(monthly=str(int(round(monthly + 5000))))

    def _say_row(item: tuple[int, float, float, float]) -> str:
        _, v, sh, _ = item
        return short_rupees(sh, language) if sh > 0 else short_rupees(v, language)

    tiles = [
        Row(label=text_or_key('lives.tile.all', language), value=f'{reached} / 1,000'),
        Row(label=text_or_key('lives.tile.middle', language), value=_say_row(so[500])),
        Row(label=text_or_key('lives.tile.p10', language), value=_say_row(so[100])),
    ]
    return LivesOut(
        total=NUM_LIVES,
        reached=reached,
        columns=columns,
        markers=[Marker(label=text_or_key('lives.marker.all', language), at=f'{z:.2f}')],
        tiles=tiles,
        per_goal=per_goal,
        sentence=say('lives.all', language, reached=reached),
        help=help_text,
        try_that=try_that,
        sliders=_all_sliders(body, language),
        note=_note_text(months, language),
        missing=None,
        months_of_history=months.months_of_history,
    )


def one_together(body: LivesIn, months: Months, goals: list[Goal], seed: int, life: int, *, today: date, language: Lang) -> OneLife:
    moves = body.moves or {}
    pot = float(body.pot)
    monthly = float(body.monthly)
    on_set = set(body.goal_ids)
    specs = sorted((_goal_spec(g, moves, today) for g in goals if g.id in on_set), key=lambda s: s[2])
    max_months = max((s[2] * 12 for s in specs), default=12)

    path = draw_blocks(months.values, seed, max_months)[life]
    v = pot
    m = 0
    sh = 0.0
    series = [v]
    for _, _, yrs, cost, _ in specs:
        end_m = yrs * 12
        while m < end_m:
            v = (v + monthly) * max(1e-9, 1.0 + path[m])
            series.append(v)
            m += 1
        if v >= cost:
            v -= cost
        else:
            sh += cost - v
            v = 0.0
        series[-1] = v

    ok = sh == 0.0
    dd, at = drawdown_stats(path)
    dd_pct = round(-dd * 100)
    fall_year = today.year + math.ceil(at / 12)
    points = [Point(x=str(i), y=str(round(val, 2))) for i, val in enumerate(series) if i % 3 == 0 or i == len(series) - 1]
    if ok:
        sentence = say('lives.one.reached', language, life=life + 1, left=short_rupees(v, language))
        big = short_rupees(v, language)
    else:
        sentence = say('lives.one.short', language, life=life + 1, short=short_rupees(sh, language))
        big = short_rupees(sh, language)
    tail = text_or_key('lives.one.drawdown', language, pct=dd_pct, year=fall_year)
    return OneLife(
        life=life,
        reached=ok,
        sentence=sentence,
        big=big,
        tail=tail,
        target=None,
        points=points,
    )
