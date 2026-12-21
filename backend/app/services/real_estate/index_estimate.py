"""NHB assessment indices, linked on their observed overlap without forecasting."""
import calendar
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.price_index import PriceIndexSeries
from app.services.settings import get_setting


@dataclass(frozen=True)
class IndexEstimate:
    value: Decimal
    quarter_label: str
    lower_confidence: bool
    revised: bool


def _latest(db: Session, geo_code: str, on: date | None = None) -> tuple[dict[tuple[str, date], PriceIndexSeries], set[tuple[str, date]]]:
    rows = db.scalars(select(PriceIndexSeries).where(
        PriceIndexSeries.geo_code == geo_code,
        PriceIndexSeries.vintage <= (on if on is not None else date.today()),
        PriceIndexSeries.index_code.in_(("NHB_BY2018_ASSESS", "NHB_BY2024_ASSESS")),
    ).order_by(PriceIndexSeries.vintage)).all()
    latest: dict[tuple[str, date], PriceIndexSeries] = {}
    revised: set[tuple[str, date]] = set()
    for row in rows:
        key = (row.index_code, row.period_end)
        if key in latest and latest[key].value != row.value:
            revised.add(key)
        latest[key] = row
    return latest, revised


def _ratio(rows: dict[tuple[str, date], PriceIndexSeries]) -> Decimal:
    ratios = [old.value / rows[("NHB_BY2024_ASSESS", end)].value
              for (code, end), old in rows.items()
              if code == "NHB_BY2018_ASSESS" and ("NHB_BY2024_ASSESS", end) in rows]
    if not ratios:
        raise ValueError("NHB base years have no overlapping quarters")
    return sum(ratios, Decimal(0)) / Decimal(len(ratios))


def _configured_ratio(db: Session, rows: dict[tuple[str, date], PriceIndexSeries], on: date | None) -> Decimal:
    default = _ratio(rows)
    ratio = get_setting(db, 're.nhb_link_ratio_by2018_to_by2024', default, on=on)
    return ratio if ratio > 0 else default


def link_ratio(db: Session, geo_code: str, *, on: date | None = None) -> Decimal:
    return _configured_ratio(db, _latest(db, geo_code, on)[0], on)


def _mid_quarter(end: date) -> date:
    return date(end.year, end.month - 1, 15)


def estimate(db: Session, *, geo_code: str, anchor_value: Decimal,
             anchor_date: date, on: date) -> IndexEstimate | None:
    if min(anchor_date, on) < date(2013, 6, 1) or on < anchor_date:
        return None
    rows, revisions = _latest(db, geo_code, on)
    has_new = any(code == "NHB_BY2024_ASSESS" for code, _ in rows)
    try:
        ratio = _configured_ratio(db, rows, on) if has_new and any(
            code == "NHB_BY2018_ASSESS" and end < date(2018, 6, 30) for code, end in rows
        ) else Decimal(1)
    except ValueError:
        return None
    points: list[tuple[date, Decimal, PriceIndexSeries, bool]] = []
    for key, row in rows.items():
        code, end = key
        if has_new and ((code == "NHB_BY2018_ASSESS" and end >= date(2018, 6, 30))
                        or (code == "NHB_BY2024_ASSESS" and end < date(2018, 6, 30))):
            continue
        value = row.value / ratio if has_new and code == "NHB_BY2018_ASSESS" else row.value
        points.append((_mid_quarter(end), value, row, key in revisions))
    points.sort(key=lambda point: point[0])
    if not points:
        return None

    def interpolate(day: date) -> tuple[Decimal, PriceIndexSeries, bool] | None:
        if day < points[0][0]:
            # The first published quarter still covers its own month.
            if day.year == 2013 and day.month == 6 and points[0][2].period_end == date(2013, 6, 30):
                return points[0][1], points[0][2], points[0][3]
            return None
        for left, right in zip(points, points[1:]):
            if day == left[0]:
                return left[1], left[2], left[3]
            if left[0] < day < right[0]:
                if (right[0].year - left[0].year) * 12 + right[0].month - left[0].month != 3:
                    return None
                value = left[1] + (right[1] - left[1]) * Decimal((day - left[0]).days) / Decimal((right[0] - left[0]).days)
                return value, right[2], left[3] or right[3]
        return points[-1][1], points[-1][2], points[-1][3]

    anchor, current = interpolate(anchor_date), interpolate(on)
    if anchor is None or current is None:
        return None
    revision_in_link = has_new and any(
        ("NHB_BY2018_ASSESS", end) in rows and ("NHB_BY2024_ASSESS", end) in rows
        for _, end in revisions
    ) and anchor_date < date(2018, 5, 15)
    month = ((on.month - 1) // 3 + 1) * 3
    calendar_quarter = date(on.year, month, calendar.monthrange(on.year, month)[1])
    label_end = min(calendar_quarter, points[-1][2].period_end)
    return IndexEstimate(
        value=anchor_value * current[0] / anchor[0],
        quarter_label=f"NHB RESIDEX {current[1].geo_name} · {label_end.strftime('%b %Y')}",
        lower_confidence=(on.year, on.month, on.day) > (anchor_date.year + 10, anchor_date.month, anchor_date.day),
        revised=anchor[2] or current[2] or revision_in_link,
    )


def estimate_if_enabled(db: Session, *, geo_code: str, anchor_value: Decimal,
                        anchor_date: date, on: date) -> IndexEstimate | None:
    if not get_setting(db, "re.index_estimate_enabled", True, on=on):
        return None
    return estimate(db, geo_code=geo_code, anchor_value=anchor_value, anchor_date=anchor_date, on=on)
