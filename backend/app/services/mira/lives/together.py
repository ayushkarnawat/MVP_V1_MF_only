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


def _goal_spec(
    g: Goal,
    moves: dict[str, int],
    today: date,
    extra_years: int = 0,
) -> tuple[str, str, int, float, bool, int]:
    """Return (id, name, eff_months, eff_cost, movable, max_move_years)."""
    target_dt = date.fromisoformat(g.target_date)  # type: ignore[arg-type]
    base_months = max(1, (target_dt.year - today.year) * 12 + (target_dt.month - today.month))
    base_years = max(1, round((target_dt - today).days / 365.25))
    max_move_years = max(10, base_years)
    movable = is_movable(g.kind)
    move_by = moves.get(g.id, 0) if movable else 0
    extra = extra_years if movable else 0
    if move_by == 0 and extra == 0:
        eff_months = base_months
        eff_years_dec = Decimal(eff_months) / Decimal('12')
    else:
        eff_years = max(1, min(max_move_years, base_years + move_by + extra))
        eff_months = eff_years * 12
        eff_years_dec = Decimal(eff_years)
    amt = Decimal(g.amount_today or '0')
    eff_cost = float(cost_by_then(amt, eff_years_dec))
    return g.id, g.name, eff_months, eff_cost, movable, max_move_years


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
        make_slider('monthly', text_or_key('lives.slider.monthly_all', language), 0, max(100000, int(monthly_val) * 2), 1000, monthly_val, 'inr', language),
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

    eligible = [g for g in goals if g.kind != 'retirement' and g.amount_today is not None and g.target_date is not None]
    on_set = set(body.goal_ids)
    specs = sorted((_goal_spec(g, moves, today) for g in eligible), key=lambda s: s[2])
    max_months = max((s[2] for s in specs), default=12) + 12  # one more year: "try that" moves a goal by one
    paths = draw_blocks(months.values, seed, max_months)
    prefixes = [build_prefix(p) for p in paths]

    on_specs = [(gid, eff_m, cost) for gid, _, eff_m, cost, _, _ in specs if gid in on_set]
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
    from_label = say('lives.edge.short', language, amount=short_rupees(a_val, language))
    to_label = say('lives.value.left', language, amount=short_rupees(c_val, language)) if c_val > 0 else say('lives.edge.over', language)
    columns = make_columns(entries, lo=0.0, hi=1.0, align_frac=z, from_label=from_label, to_label=to_label)

    on_index = {gid: idx for idx, (gid, _, _) in enumerate(on_specs)}
    per_goal: list[PerGoal] = []
    for gid, name, eff_m, cost, movable, max_move_yrs in specs:
        is_on = gid in on_set
        alone = _count_ok(prefixes, [(gid, eff_m, cost)], pot, monthly)
        tg = sum(1 for _, _, hit in outcomes if hit[on_index[gid]]) if is_on else 0
        yrs_disp = eff_m // 12 if eff_m % 12 == 0 else round(eff_m / 12, 1)
        when_str = f'{yrs_disp} साल' if language == 'hi' else f'{yrs_disp} {"year" if yrs_disp == 1 else "years"}'
        if is_on:
            note_str = text_or_key('lives.per_goal.status', language, alone=alone, together=tg)
            if not movable:
                note_str = f"{note_str} {say('lives.per_goal.fixed', language)}"
        else:
            note_str = text_or_key('lives.per_goal.off', language)
        per_goal.append(PerGoal(
            goal_id=gid,
            name=f'{name}, {short_rupees(cost, language)}',
            when=when_str,
            note=note_str,
            alone=alone,
            together=tg,
            on=is_on,
            movable=movable,
            can_sooner=movable and eff_m > 12,
            can_later=movable and (eff_m / 12.0) < max_move_yrs,
        ))

    help_text: str | None = None
    try_that: TryThat | None = None
    if on_specs and reached < 950:
        best_count = reached
        best_kind: str | None = None
        best_goal_id: str | None = None
        best_goal_name: str = ''

        for gid, name, eff_m, _, movable, max_move_yrs in specs:
            if gid not in on_set or not movable or (eff_m / 12.0) >= max_move_yrs:
                continue
            cand_specs = sorted(
                (
                    (g_id, g_m + 12 if g_id == gid else g_m, g_cost * INFLATION if g_id == gid else g_cost)
                    for g_id, _, g_m, g_cost, _, _ in specs if g_id in on_set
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
        else:
            help_text = say('lives.help.none', language)

    def _say_row(item: tuple[int, float, float, float]) -> str:
        _, v, sh, _ = item
        if sh > 0:
            return say('lives.value.short', language, amount=short_rupees(sh, language))
        return say('lives.value.left', language, amount=short_rupees(v, language))

    tiles = [
        Row(label=text_or_key('lives.tile.all', language), value=say('lives.tile.of', language, n=reached)),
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
    eligible = [g for g in goals if g.kind != 'retirement' and g.amount_today is not None and g.target_date is not None]
    on_set = set(body.goal_ids)
    specs = sorted((_goal_spec(g, moves, today) for g in eligible if g.id in on_set), key=lambda s: s[2])
    max_months = max((s[2] for s in specs), default=12)

    path = draw_blocks(months.values, seed, max_months, n_lives=life + 1)[life]
    v = pot
    m = 0
    sh = 0.0
    series = [v]
    for _, _, end_m, cost, _, _ in specs:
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
