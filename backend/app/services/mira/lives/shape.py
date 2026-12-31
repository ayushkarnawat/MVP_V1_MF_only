"""Shared 1,000-lives simulation primitives, column binning, and formatting (B6)."""
from hashlib import sha256
import math
import random
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from app.services.mira.money_text import rupees
from app.services.mira.schemas import Lang, LifeColumn, MissingBlock, Slider
from app.services.mira.templates import say, sentences

NUM_LIVES = 1000
NUM_COLS = 44
FIXED_YEARS = 50
INFLATION = 1.06


def text_or_key(key: str, language: Lang, **slots) -> str:
    if key in sentences():
        return say(key, language, **slots)
    return key


def seed_for(user_id: UUID | str, mode: str, goal_ids: list[str] | tuple[str, ...] = ()) -> int:
    """Deterministic seed across server restarts; independent of slider positions and ticked goals."""
    raw = f'{user_id}:{mode}'.encode('utf-8')
    return int.from_bytes(sha256(raw).digest(), 'big')


def fall_line(pct: int, year: int, language: Lang) -> str:
    if pct <= 0:
        return text_or_key('lives.one.no_fall', language)
    return text_or_key('lives.one.drawdown', language, pct=f'{pct}%', year=year)


def draw_blocks(values: tuple[float, ...], seed: int, months_needed: int, n_lives: int = NUM_LIVES) -> list[list[float]]:
    """Draw `n_lives` paths of fixed 50-year length from `seed`, then slice to `months_needed`."""
    m = len(values)
    if m < 12:
        raise ValueError('Need at least 12 months of returns')
    rng = random.Random(seed)
    max_start = m - 12
    blocks = [values[i:i + 12] for i in range(max_start + 1)]
    randint = rng.randint
    lives: list[list[float]] = []
    for _ in range(n_lives):
        path: list[float] = []
        for _ in range(FIXED_YEARS):
            start = randint(0, max_start) if max_start > 0 else 0
            path.extend(blocks[start])
        lives.append(path[:months_needed])
    return lives


def build_prefix(returns: list[float]) -> tuple[list[float], list[float]]:
    """Precompute running growth G[k] and inverse-growth sum S[k] for O(1) goal evaluation."""
    g_arr = [1.0]
    s_arr = [0.0]
    g = 1.0
    s = 0.0
    for r in returns:
        s += 1.0 / g
        g *= max(1e-9, 1.0 + r)
        g_arr.append(g)
        s_arr.append(s)
    return g_arr, s_arr


def drawdown_stats(returns: list[float]) -> tuple[float, int]:
    """Return (worst_drawdown_fraction <= 0, 1-based month index)."""
    ix = 1.0
    peak = 1.0
    dd = 0.0
    at = 1
    for m, r in enumerate(returns, start=1):
        ix *= max(1e-9, 1.0 + r)
        if ix > peak:
            peak = ix
        cur = ix / peak - 1.0
        if cur < dd:
            dd = cur
            at = m
    return dd, at


def short_rupees(value: float | Decimal, language: Lang = 'en') -> str:
    """Format an amount in Indian lakh/crore shorthand using Decimal."""
    amt = max(Decimal('0'), Decimal(str(round(value))))
    if amt >= Decimal('10000000'):
        cr = (amt / Decimal('10000000')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        txt = f'{cr:.2f}'.rstrip('0').rstrip('.')
        return f'₹{txt} करोड़' if language == 'hi' else f'₹{txt} crore'
    if amt >= Decimal('100000'):
        lk = (amt / Decimal('100000')).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
        txt = f'{lk:.1f}'.rstrip('0').rstrip('.')
        return f'₹{txt} लाख' if language == 'hi' else f'₹{txt} lakh'
    rounded = (amt / Decimal('1000')).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * Decimal('1000')
    return rupees(rounded)


def make_columns(
    entries: list[tuple[int, float, bool]],
    *,
    lo: float,
    hi: float,
    align_frac: float | None = None,
    from_label: str = '',
    to_label: str = '',
) -> list[LifeColumn]:
    """Bin 1,000 lives into 44 columns, ordered worst-to-best within and across columns."""
    span = max(1e-9, hi - lo)
    buckets: list[list[int]] = [[] for _ in range(NUM_COLS)]
    col_ok: list[bool] = [False] * NUM_COLS
    has_ok = any(ok for _, _, ok in entries)
    has_not_ok = any(not ok for _, _, ok in entries)
    edge: int | None = None
    if align_frac is not None:
        if not has_not_ok:
            edge = 0
        elif not has_ok:
            edge = NUM_COLS
        else:
            edge = max(1, min(NUM_COLS - 1, round(align_frac * NUM_COLS)))

    for life_id, val, ok in sorted(entries, key=lambda e: (e[2], e[1], e[0])):
        frac = (val - lo) / span
        col = max(0, min(NUM_COLS - 1, math.floor(frac * NUM_COLS)))
        if edge is not None:
            col = max(col, min(NUM_COLS - 1, edge)) if ok else min(col, max(0, edge - 1))
        buckets[col].append(life_id)
        if ok:
            col_ok[col] = True

    step = span / NUM_COLS
    columns: list[LifeColumn] = []
    for idx in range(NUM_COLS):
        col_from = lo + idx * step
        col_to = lo + (idx + 1) * step
        ok_flag = col_ok[idx] if edge is None else (idx >= edge)
        from_str = from_label if (idx == 0 and from_label) else ('' if from_label else str(round(col_from)))
        to_str = to_label if (idx == NUM_COLS - 1 and to_label) else ('' if to_label else str(round(col_to)))
        columns.append(LifeColumn(**{
            'from': from_str,
            'to': to_str,
            'ok': ok_flag,
            'life_ids': buckets[idx],
        }))
    return columns


def missing_block(months_of_history: int, language: Lang) -> MissingBlock:
    title = say('missing.title', language)
    text = say('lives.missing', language, months=months_of_history)
    return MissingBlock(type='missing', plain=f'{title}: {text}', title=title, text=text)


def make_slider(key: str, label: str, min_v: int, max_v: int, step: int, value: Decimal | int,
                unit: str, language: Lang) -> Slider:
    val_int = int(round(float(value)))
    if unit == 'inr':
        shown = rupees(Decimal(val_int))
    else:
        shown = f'{val_int} साल' if language == 'hi' else f'{val_int} {"year" if val_int == 1 else "years"}'
    return Slider(
        key=key,
        label=label,
        min=str(min_v),
        max=str(max_v),
        step=str(step),
        value=str(val_int),
        shown=shown,
        unit=unit,  # type: ignore[arg-type]
    )
