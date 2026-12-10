from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from statistics import median
from uuid import UUID


@dataclass(frozen=True)
class MetalsConfig:
    min_clean_etfs: int = 3
    unit_break_factor: Decimal = Decimal('3')
    median_outlier_pct: Decimal = Decimal('3')
    spread_alert_pct: Decimal = Decimal('0.30')
    anchor_warn_days: int = 45
    anchor_low_confidence_days: int = 60
    anchor_stop_days: int = 120
    purity_22k: Decimal = Decimal('0.916')
    purity_18k: Decimal = Decimal('0.750')
    purity_14k: Decimal = Decimal('0.585')

    @classmethod
    def from_settings(cls, get_setting: Callable[[str, int | Decimal], int | Decimal]) -> 'MetalsConfig':
        defaults = cls()
        return cls(**{name: get_setting('gold.' + name, getattr(defaults, name))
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


def clean_etfs(day_navs: Sequence[EtfQuote], prev_navs: Mapping[UUID, Decimal], *,
               cfg: MetalsConfig) -> list[EtfQuote]:
    candidates = [q for q in day_navs if q.ratio > 0 and q.scheme_id in prev_navs
                  and not nav_break(q.nav, prev_navs[q.scheme_id], cfg)]
    if not candidates:
        return []
    mid = median(q.price_per_g for q in candidates)
    return [q for q in candidates if abs(q.price_per_g / mid - 1) * 100 <= cfg.median_outlier_pct]
