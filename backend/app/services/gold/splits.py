"""NAV breaks propose only; confirmation rescales manual ledger units once."""
from datetime import date, datetime, timezone
from decimal import Decimal
from fractions import Fraction
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, GoldDetail
from app.models.metals import SchemeCorporateAction
from app.models.reference import NavHistory, Scheme
from app.models.admin import AdminUser
from app.services.metals.quality import MetalsConfig, nav_break
from app.services.settings import get_setting


def propose(db: Session, *, scheme_id: UUID, on: date) -> SchemeCorporateAction | None:
    with db.begin_nested():
        # Serialize proposals for a scheme as well as confirmation of each action.
        if db.scalar(select(Scheme).where(Scheme.id == scheme_id).with_for_update()) is None:
            raise ValueError('Scheme not found')
        existing = db.scalar(select(SchemeCorporateAction).where(
            SchemeCorporateAction.scheme_id == scheme_id, SchemeCorporateAction.action_date == on,
            SchemeCorporateAction.kind == 'split'))
        if existing is not None:
            return existing
        current = db.get(NavHistory, (scheme_id, on))
        previous = db.scalar(select(NavHistory).where(NavHistory.scheme_id == scheme_id,
            NavHistory.date < on).order_by(NavHistory.date.desc()).limit(1))
        if current is None or previous is None or current.nav <= 0 or previous.nav <= 0:
            return None
        cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default, on=on))
        if not nav_break(current.nav, previous.nav, cfg):
            return None
        # Provisional ratio only: a human supplies the published ratio on confirmation.
        ratio = Fraction(previous.nav / current.nav).limit_denominator(1000)
        row = SchemeCorporateAction(scheme_id=scheme_id, action_date=on, kind='split',
            ratio_num=ratio.numerator, ratio_den=ratio.denominator, detected_by='nav_break')
        db.add(row)
        db.flush()
    return row


def confirm(db: Session, action_id: UUID, *, confirmed_by: UUID,
            ratio_num: int | None = None, ratio_den: int | None = None) -> SchemeCorporateAction:
    with db.begin_nested():
        action = db.scalar(select(SchemeCorporateAction).where(
            SchemeCorporateAction.id == action_id).with_for_update())
        if action is None:
            raise ValueError('Split proposal not found')
        if action.confirmed_at is not None:
            return action
        admin = db.get(AdminUser, confirmed_by)
        if admin is None or admin.status != 'active':
            raise ValueError('Active confirming admin not found')
        if (ratio_num is None) != (ratio_den is None):
            raise ValueError('Supply both parts of the split ratio')
        num = action.ratio_num if ratio_num is None else ratio_num
        den = action.ratio_den if ratio_den is None else ratio_den
        if type(num) is not int or type(den) is not int or min(num, den) <= 0 or num == den:
            raise ValueError('Invalid split ratio')
        factor = Decimal(num) / Decimal(den)
        assets = list(db.scalars(select(Asset).join(GoldDetail, GoldDetail.asset_id == Asset.id).where(
            GoldDetail.scheme_id == action.scheme_id, GoldDetail.gold_type.in_(['etf', 'fund']),
            Asset.source == 'manual', Asset.entry_precision == 'exact',
            Asset.acquired_on < action.action_date).order_by(Asset.id).with_for_update()))
        months = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
        label = (f'Units adjusted for {num}:{den} split on {action.action_date.day} '
                 f'{months[action.action_date.month - 1]}')
        for asset in assets:
            flows = list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id,
                AssetCashFlow.flow_date < action.action_date).with_for_update()))
            # Mixed/imported ledgers are statement truth, even on a manual asset.
            if any(f.source == 'import' and f.quantity is not None for f in flows):
                continue
            changed = False
            for flow in flows:
                if flow.source in {'manual', 'estimate'} and flow.quantity is not None:
                    flow.quantity *= factor
                    if flow.unit_price is not None:
                        flow.unit_price /= factor
                    changed = True
            if changed:
                # A visible non-cash ledger row; zero has no effect in to_cashflows().
                db.add(AssetCashFlow(asset_id=asset.id, flow_date=action.action_date, kind='charge',
                    amount=Decimal('0'), source='manual', is_estimate=False, item_label=label))
        action.ratio_num, action.ratio_den = num, den
        action.confirmed_by = confirmed_by
        action.confirmed_at = datetime.now(timezone.utc)
        db.flush()
    return action
