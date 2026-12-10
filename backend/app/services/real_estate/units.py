"""Area conversions without display rounding (PDF uses 10.764 sq ft per sq m)."""
from decimal import Decimal

FACTORS = {'sqft': Decimal(1), 'sqm': Decimal('10.764'), 'sqyd': Decimal(9),
           'acre': Decimal(43560), 'guntha': Decimal(1089)}


def _validate(area: Decimal, unit: str) -> Decimal:
    if not isinstance(area, Decimal):
        raise TypeError('Area must be Decimal')
    if not area.is_finite() or area < 0 or unit not in FACTORS:
        raise ValueError('Use a nonnegative area and a supported unit')
    return FACTORS[unit]


def to_sqft(area: Decimal, unit: str) -> Decimal:
    return area * _validate(area, unit)


def from_sqft(area: Decimal, unit: str) -> Decimal:
    return area / _validate(area, unit)
