from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.config import settings
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.assets import Asset, AssetLiability, AssetOwner, LiabilityBalance
from app.models.enums import ImportStatus, PlanType, Relationship, SchemePlanType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraGoalProfile, MiraMemory, MiraSuggestion
from app.models.reference import ExploreFundMetrics, FundScoreV2, NavHistory, Scheme, SchemeTer
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.skills.base import SkillContext
from app.services.mira.suggest_buy import pick_three, pick_three_with_counts
from app.services.settings import clear_settings_cache

TODAY = date(2026, 12, 31)


def _enable_flags(db, *, user_id=None, scores_on=True):
    db.add(FeatureFlag(
        key='mira_suggestions',
        environment=settings.environment,
        on=(user_id is None),
        allow_list=[str(user_id)] if user_id else [],
        approved_by='tester',
    ))
    if scores_on:
        db.add(AppSetting(
            key='explore.score_visible',
            value=True,
            effective_from=date(2020, 1, 1),
            approved_by='tester',
        ))
    db.flush()
    clear_settings_cache()


def _make_family(db, phone='+919000000201'):
    now = datetime.now(timezone.utc)
    user = User(phone_number=phone, created_at=now)
    db.add(user)
    db.flush()
    self_m = HouseholdMember(
        user_id=user.id,
        name='Priya',
        relationship=Relationship.SELF,
        created_at=now,
    )
    db.add(self_m)
    db.flush()
    return user, self_m


def _add_fund(
    db,
    *,
    code: str,
    name: str,
    category: str = 'Equity Scheme - Flexi Cap Fund',
    cat_key: str = 'flexi_cap',
    cat_raw: str = 'Flexi Cap Fund',
    plan: SchemePlanType = SchemePlanType.DIRECT,
    is_active: bool = True,
    is_index: bool = False,
    aum: Decimal = Decimal('80000'),
    history_days: int = 1500,
    ter: Decimal | None = Decimal('0.55'),
    ter_period: date | None = date(2026, 12, 1),
    score: Decimal | None = Decimal('82.0'),
    volatility: Decimal = Decimal('14.0'),
):
    now = datetime.now(timezone.utc)
    scheme = Scheme(
        amfi_code=code,
        name=name,
        amc_name='Test AMC',
        sebi_category=category,
        plan_type=plan,
        option_kind='growth',
        is_active=is_active,
    )
    db.add(scheme)
    db.flush()
    db.add(ExploreFundMetrics(
        scheme_id=scheme.id,
        name=name,
        amc_name='Test AMC',
        category_key=cat_key,
        category_raw=cat_raw,
        plan_type=plan.value,
        option_kind='growth',
        is_live=True,
        is_index_fund=is_index,
        eligibility='ok',
        aum=aum,
        history_days=history_days,
        first_nav_date=date(2022, 1, 1) if history_days >= 1095 else date(2025, 6, 1),
        ter=ter,
        ter_period=ter_period,
        volatility_3y=volatility,
        source_nav_date=TODAY,
        computed_at=now,
        formula_version='v1',
    ))
    if ter is not None and ter_period is not None:
        db.add(SchemeTer(scheme_id=scheme.id, reference_period=ter_period, ter_value=ter, source='amfi'))
    if score is not None:
        db.add(FundScoreV2(
            scheme_id=scheme.id,
            as_of=TODAY,
            amfi_code=code,
            plan_type=plan.value.upper(),
            sebi_category=category,
            tier='FULL',
            score=score,
            band='Top',
            status='PUBLISHED',
            methodology_version='v2',
        ))
    db.flush()
    return scheme


def test_customer_without_the_flag_never_sees_one(db_session):
    allowed_user, _ = _make_family(db_session, '+919000000201')
    other_user, other_m = _make_family(db_session, '+919000000202')
    _enable_flags(db_session, user_id=allowed_user.id)
    _add_fund(db_session, code='200001', name='Maple Value - Direct - Growth')

    ctx = SkillContext(db=db_session, user=other_user, member_ids=[other_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert res.picks == ()
    assert res.chosen is None
    assert db_session.scalar(select(MiraSuggestion).where(MiraSuggestion.user_id == other_user.id)) is None


def test_own_limit_is_never_broken(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000203')
    now = datetime.now(timezone.utc)
    imp = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()

    held_fund = _add_fund(db_session, code='200002', name='Already Heavy Fund - Direct - Growth', score=Decimal('90.0'))
    other_fund = _add_fund(db_session, code='200003', name='Fresh Fit Fund - Direct - Growth', score=Decimal('80.0'))

    db_session.add(NavHistory(scheme_id=held_fund.id, date=TODAY, nav=Decimal('100')))
    folio = Folio(household_member_id=self_m.id, scheme_id=held_fund.id, folio_number='F1', plan_type=PlanType.DIRECT)
    db_session.add(folio)
    db_session.flush()
    db_session.add(Transaction(
        folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
        date=date(2024, 1, 1), amount=Decimal('18000'), units=Decimal('180'), nav=Decimal('100'),
    ))
    db_session.add(MiraMemory(
        user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'No fund above 20%'), confirmed_at=now,
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    picked_ids = {p.scheme_id for p in res.picks}
    assert held_fund.id not in picked_ids
    assert counts['own_limit'] >= 1


def test_no_share_fund_for_a_goal_next_year(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000204')
    db_session.add(MiraGoalProfile(
        user_id=user.id, member_id=self_m.id, goal='car', name='Car',
        amount=Decimal('500000'), target_date=date(2027, 6, 1), movable=True, included=True,
    ))
    equity = _add_fund(db_session, code='200004', name='Equity Growth - Direct - Growth', score=Decimal('92.0'))
    debt = _add_fund(
        db_session, code='200005', name='Steady Short Term Debt - Direct - Growth',
        category='Debt Scheme - Short Duration Fund', cat_key='short_duration', cat_raw='Short Duration Fund',
        score=None, ter=Decimal('0.35'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    picked_ids = {p.scheme_id for p in res.picks}
    assert equity.id not in picked_ids
    assert debt.id in picked_ids


def test_no_fund_fits_shows_none(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000205')
    db_session.add(MiraGoalProfile(
        user_id=user.id, member_id=self_m.id, goal='car', name='Car',
        amount=Decimal('500000'), target_date=date(2027, 6, 1), movable=True, included=True,
    ))
    _add_fund(db_session, code='200006', name='Only Equity Fund - Direct - Growth', score=Decimal('85.0'))
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert res.chosen is None
    assert len(res.picks) == 1
    assert res.picks[0].kind == 'none'


def test_unscored_kind_says_simple_rules(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000206')
    d_cheap = _add_fund(
        db_session, code='200007', name='Cheap Index - Direct - Growth',
        category='Other Schemes - Index Funds', cat_key='index_funds', cat_raw='Index Funds',
        is_index=True, score=None, ter=Decimal('0.20'), aum=Decimal('90000'), volatility=Decimal('12.0'),
    )
    d_costly = _add_fund(
        db_session, code='200008', name='Costly Index - Direct - Growth',
        category='Other Schemes - Index Funds', cat_key='index_funds', cat_raw='Index Funds',
        is_index=True, score=None, ter=Decimal('0.60'), aum=Decimal('95000'), volatility=Decimal('11.0'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert [p.scheme_id for p in res.picks] == [d_cheap.id, d_costly.id]
    assert any(r.key == 'suggest.simple_rules' for r in res.picks[0].reasons)


def test_missing_cost_data_blocks_the_pick(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000207')
    _add_fund(
        db_session, code='200009', name='Stale Cost Fund - Direct - Growth',
        ter=Decimal('0.50'), ter_period=date(2026, 9, 1), score=Decimal('88.0'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert res.picks == ()
    assert res.chosen is None
    assert any('costs are not loaded' in b.plain.lower() for b in res.blocks if hasattr(b, 'plain'))


def test_filter_counts_and_loan_pick_above_9_pct(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000208')
    _add_fund(db_session, code='200010', name='Closed Fund - Direct - Growth', is_active=False)
    _add_fund(db_session, code='200011', name='Regular Fund - Regular - Growth', plan=SchemePlanType.REGULAR)
    _add_fund(db_session, code='200012', name='Young Fund - Direct - Growth', history_days=400)
    _add_fund(db_session, code='200013', name='Small Fund - Direct - Growth', aum=Decimal('10000'))
    good = _add_fund(db_session, code='200014', name='Good Fund - Direct - Growth', score=Decimal('85.0'))

    asset = Asset(
        user_id=user.id, asset_class='real_estate', subtype='flat', name='Home Flat',
        status='active', acquired_on_precision='year', cost_basis_kind='purchase',
        entry_precision='exact', source='manual',
    )
    db_session.add(asset)
    db_session.flush()
    db_session.add(AssetOwner(asset_id=asset.id, household_member_id=self_m.id, share_pct=Decimal('100')))
    loan = AssetLiability(
        asset_id=asset.id, borrower_share_pct=Decimal('100'), rate_pct=Decimal('9.5'),
        kind='home_loan', original_amount=Decimal('2000000'),
    )
    db_session.add(loan)
    db_session.flush()
    db_session.add(LiabilityBalance(
        liability_id=loan.id, as_on=date(2026, 12, 1), outstanding=Decimal('1500000'), source='manual',
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    assert counts['closed'] == 1
    assert counts['regular_plan'] == 1
    assert counts['young'] == 1
    assert counts['small_aum'] == 1
    assert any(p.scheme_id == good.id for p in res.picks)
    assert any(p.kind == 'repay_loan' for p in res.picks)
