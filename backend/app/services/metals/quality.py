import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from statistics import median
from typing import TypedDict
from uuid import UUID

logger = logging.getLogger(__name__)

# 1.4826 x MAD estimates the standard deviation of normally distributed data.
_MAD_TO_SIGMA = Decimal('1.4826')


class TrackingBlock(TypedDict, total=False):
    blocked: bool
    good_anchors: int
    error_pct: str
    last_error_pct: str
    last_anchor: str
    low_alerted: bool
    blocked_at: str
    cleared_by: str
    cleared_at: str


@dataclass(frozen=True)
class MetalsConfig:
    min_clean_etfs: int = 3
    unit_break_factor: Decimal = Decimal('3')
    median_outlier_pct: Decimal = Decimal('3')
    spread_alert_pct: Decimal = Decimal('0.30')
    # Robust second-stage trim (after the coarse 3% gate). An ETF is dropped for the day when its
    # implied price sits further from the median than max(outlier_mad_k x 1.4826 x MAD, outlier_floor_pct).
    # The trim never removes more than outlier_max_trim_pct of the inputs and never leaves fewer than
    # min_clean_etfs; when it would, nothing is trimmed so a genuinely dispersed day still shows its
    # full spread and stays low confidence.
    outlier_mad_k: Decimal = Decimal('3.5')
    outlier_floor_pct: Decimal = Decimal('0.10')
    outlier_max_trim_pct: Decimal = Decimal('20')
    anchor_warn_days: int = 45
    anchor_low_confidence_days: int = 60
    anchor_stop_days: int = 120
    stale_business_days: int = 3
    purity_22k: Decimal = Decimal('0.916')
    purity_18k: Decimal = Decimal('0.750')
    purity_14k: Decimal = Decimal('0.585')

    @classmethod
    def from_settings(cls, get_setting: Callable[[str, int | Decimal], int | Decimal]) -> 'MetalsConfig':
        defaults = cls()
        return cls(**{name: get_setting(
                          'gold.purity_factor.' + name[7:] if name.startswith('purity_') else 'gold.' + name,
                          getattr(defaults, name))
                      for name in cls.__dataclass_fields__})

    def purity_factor(self, purity: str) -> Decimal:
        if purity == '24k':
            return Decimal('1')
        if purity not in ('22k', '18k', '14k'):
            raise ValueError('Unsupported gold purity')
        return getattr(self, 'purity_' + purity)


@dataclass(frozen=True)
class EtfQuote:
    scheme_id: UUID
    nav: Decimal
    ratio: Decimal

    @property
    def price_per_g(self) -> Decimal:
        return self.nav * self.ratio


def nav_break(current: Decimal, previous: Decimal, cfg: MetalsConfig) -> bool:
    return (current <= 0 or previous <= 0 or
            max(current / previous, previous / current) >= cfg.unit_break_factor)


def business_days_since(start: date, end: date) -> int:
    days = max(0, (end - start).days)
    weeks, remainder = divmod(days, 7)
    return weeks * 5 + sum((start.weekday() + offset) % 7 < 5
                           for offset in range(1, remainder + 1))


def clean_etfs(day_navs: Sequence[EtfQuote], prev_navs: Mapping[UUID, Decimal], *,
               cfg: MetalsConfig) -> list[EtfQuote]:
    candidates = [q for q in day_navs if q.ratio > 0 and q.scheme_id in prev_navs
                  and not nav_break(q.nav, prev_navs[q.scheme_id], cfg)]
    if not candidates:
        return []
    mid = median(q.price_per_g for q in candidates)
    gated = [q for q in candidates if abs(q.price_per_g / mid - 1) * 100 <= cfg.median_outlier_pct]
    return robust_trim(gated, cfg=cfg)


def robust_trim(quotes: Sequence[EtfQuote], *, cfg: MetalsConfig) -> list[EtfQuote]:
    """Drop ETFs whose implied price is a robust outlier (modified z-score, Iglewicz-Hoaglin).

    The spread is max-min over median, an extreme-value statistic: with 25 inputs one ETF whose
    NAV lags the gold move by a day defines it alone. Trimming those before the spread is computed
    keeps the 0.30% alert meaningful for the other inputs. Every drop is logged with its deviation.
    """
    if not quotes:
        return []
    mid = median(q.price_per_g for q in quotes)
    devs = {q.scheme_id: (q.price_per_g / mid - 1) * 100 for q in quotes}
    mad = median(abs(d) for d in devs.values())
    limit = max(cfg.outlier_mad_k * _MAD_TO_SIGMA * mad, cfg.outlier_floor_pct)
    outliers = [q for q in quotes if abs(devs[q.scheme_id]) > limit]
    if not outliers:
        return list(quotes)
    allowed = int(len(quotes) * cfg.outlier_max_trim_pct / 100)
    if len(outliers) > allowed or len(quotes) - len(outliers) < cfg.min_clean_etfs:
        logger.warning('METAL_ETF_OUTLIER_TRIM_SKIPPED inputs=%s outliers=%s allowed=%s limit_pct=%s',
                       len(quotes), len(outliers), allowed, limit.quantize(Decimal('0.0001')))
        return list(quotes)
    for q in outliers:
        logger.warning('METAL_ETF_OUTLIER scheme=%s dev_pct=%s limit_pct=%s reason=robust_mad',
                       q.scheme_id, devs[q.scheme_id].quantize(Decimal('0.0001')),
                       limit.quantize(Decimal('0.0001')))
    dropped = {q.scheme_id for q in outliers}
    return [q for q in quotes if q.scheme_id not in dropped]
