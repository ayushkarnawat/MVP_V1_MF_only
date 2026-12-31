from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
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
from app.services.analytics.scheme_universe import canonical_category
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


@pytest.fixture(autouse=True)
def small_groups_count(request, monkeypatch):
    """Most tests need only one or two funds; the real smallest group (6) has a test of its own."""
    if request.function is not test_a_score_the_fund_page_hides_is_not_used:
        monkeypatch.setattr('app.services.mira.suggest_buy.peer_minimum', lambda db, on=None: 1)


def _add_fund(
    db,
    *,
    code: str,
    name: str,
    category: str = 'Equity Scheme - Flexi Cap Fund',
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
        category_key=canonical_category(category),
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
        db.add(SchemeTer(scheme_id=scheme.id, reference_period=ter_period, ter_value=ter))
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
        category='Debt Scheme - Short Duration Fund', cat_raw='Short Duration Fund',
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
        category='Other Schemes - Index Funds', cat_raw='Index Funds',
        is_index=True, score=None, ter=Decimal('0.20'), aum=Decimal('90000'), volatility=Decimal('12.0'),
    )
    d_costly = _add_fund(
        db_session, code='200008', name='Costly Index - Direct - Growth',
        category='Other Schemes - Index Funds', cat_raw='Index Funds',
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


def test_account_goal_without_member_blocks_share_fund_for_single_adult(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000209')
    db_session.add(MiraGoalProfile(
        user_id=user.id, member_id=None, goal='home', name='House',
        amount=Decimal('2000000'), target_date=date(2027, 8, 1), movable=True, included=True,
    ))
    equity = _add_fund(db_session, code='200015', name='Equity Flexi - Direct - Growth', score=Decimal('91.0'))
    debt = _add_fund(
        db_session, code='200016', name='Short Term Debt - Direct - Growth',
        category='Debt Scheme - Short Duration Fund', cat_raw='Short Duration Fund',
        score=None, ter=Decimal('0.30'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    picked_ids = {p.scheme_id for p in res.picks}
    assert equity.id not in picked_ids
    assert debt.id in picked_ids


def test_past_goal_does_not_block_share_fund(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000210')
    db_session.add(MiraGoalProfile(
        user_id=user.id, member_id=None, goal='trip', name='Old Trip',
        amount=Decimal('100000'), target_date=date(2025, 6, 1), movable=True, included=True,
    ))
    equity = _add_fund(db_session, code='200017', name='Equity Top - Direct - Growth', score=Decimal('90.0'))
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert any(p.scheme_id == equity.id for p in res.picks)


def test_partial_scope_excludes_child_and_treats_overlap_as_unknown(db_session, monkeypatch):
    from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
    from app.models.consent import ConsentRecord
    from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
    from app.models.enums import AssetType, DisclosureBatchStatus
    import app.services.mira.suggest_buy as suggest_buy_mod

    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000211')
    now = datetime.now(timezone.utc)
    spouse = HouseholdMember(
        user_id=user.id, name='Amit', relationship=Relationship.SPOUSE, created_at=now,
    )
    child = HouseholdMember(
        user_id=user.id, name='Asha', relationship=Relationship.CHILD, created_at=now,
    )
    db_session.add_all([spouse, child])
    db_session.flush()

    # Child holds 100% IT fund; adults hold nothing. With a 20% IT limit, scope=[self, spouse] must NOT see child.
    imp = Import(household_member_id=child.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()
    child_fund = _add_fund(db_session, code='200018', name='Child IT Fund - Direct - Growth', score=Decimal('75.0'))
    db_session.add(NavHistory(scheme_id=child_fund.id, date=TODAY, nav=Decimal('100')))
    folio = Folio(household_member_id=child.id, scheme_id=child_fund.id, folio_number='FC1', plan_type=PlanType.DIRECT)
    db_session.add(folio)
    db_session.flush()
    db_session.add(Transaction(
        folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
        date=date(2024, 1, 1), amount=Decimal('50000'), units=Decimal('500'), nav=Decimal('100'),
    ))
    db_session.add(StockMaster(isin='INE009A01021', name='Infosys', sector='Information Technology', as_of_date=date(2026, 11, 30), source='test'))
    batch = DisclosureBatch(
        scheme_id=child_fund.id, as_of_date=date(2026, 11, 30), amc_name='Test AMC', status=DisclosureBatchStatus.WRITTEN,
    )
    db_session.add(batch)
    db_session.flush()
    db_session.add(SchemeHolding(
        batch_id=batch.id, isin='INE009A01021', instrument_name='Infosys',
        asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('50'), market_value=Decimal('1'),
    ))

    # Give adults a fit fund; ensure portfolio_fit is NOT called because child was left out.
    fit_calls: list[str] = []
    monkeypatch.setattr(
        suggest_buy_mod,
        'portfolio_fit',
        lambda *a, **kw: fit_calls.append('called'),
    )
    ctx = SkillContext(
        db=db_session, user=user, member_ids=[self_m.id, spouse.id],
        member_label='Priya & Amit', today=TODAY, language='en',
    )
    res = pick_three(ctx, Decimal('10000'))
    assert fit_calls == []
    assert res.picks
    assert all(all(r.key != 'suggest.reason.overlap' for r in p.reasons) for p in res.picks)


def test_fund_limit_naming_one_fund_only_blocks_that_fund(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000212')
    now = datetime.now(timezone.utc)
    imp = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()

    f1 = _add_fund(db_session, code='200019', name='Alpha Bluechip - Direct - Growth', score=Decimal('90.0'))
    f2 = _add_fund(db_session, code='200020', name='Beta Flexi - Direct - Growth', score=Decimal('85.0'))
    for f in (f1, f2):
        db_session.add(NavHistory(scheme_id=f.id, date=TODAY, nav=Decimal('100')))
        folio = Folio(household_member_id=self_m.id, scheme_id=f.id, folio_number=f'FL_{f.amfi_code}', plan_type=PlanType.DIRECT)
        db_session.add(folio)
        db_session.flush()
        db_session.add(Transaction(
            folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
            date=date(2024, 1, 1), amount=Decimal('25000'), units=Decimal('250'), nav=Decimal('100'),
        ))

    db_session.add(MiraMemory(
        user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'No Alpha Bluechip above 20%'), confirmed_at=now,
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    picked_ids = {p.scheme_id for p in res.picks}
    assert f1.id not in picked_ids
    assert f2.id in picked_ids
    assert counts['own_limit'] == 1


def test_held_score_excluded_and_counted_as_score_on_hold(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000213')
    held_f = _add_fund(db_session, code='200021', name='Held Score Fund - Direct - Growth', score=Decimal('95.0'))
    db_session.add(FundScoreV2(
        scheme_id=held_f.id, as_of=date(2027, 1, 1) if False else date(2026, 12, 31),
        amfi_code='200021', plan_type='DIRECT', sebi_category='Equity Scheme - Flexi Cap Fund',
        tier='FULL', score=None, band=None, status='HELD', methodology_version='v2',
    ))
    # Replace published date to earlier so HELD as_of > published.as_of
    pub = db_session.scalar(
        select(FundScoreV2).where(FundScoreV2.scheme_id == held_f.id, FundScoreV2.status == 'PUBLISHED')
    )
    pub.as_of = date(2026, 11, 30)
    unscored_equity = _add_fund(db_session, code='200022', name='Unpublished Flexi - Direct - Growth', score=None)
    good_f = _add_fund(db_session, code='200023', name='Good Scored Fund - Direct - Growth', score=Decimal('80.0'))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    picked_ids = {p.scheme_id for p in res.picks}
    assert held_f.id not in picked_ids
    assert unscored_equity.id not in picked_ids
    assert good_f.id in picked_ids
    assert counts['score_on_hold'] == 1


def test_missing_or_stale_sector_weights_counted_as_limit_unknown(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster

    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000214')
    now = datetime.now(timezone.utc)
    no_weights = _add_fund(db_session, code='200024', name='No Disclosure Fund - Direct - Growth', score=Decimal('92.0'))
    stale_weights = _add_fund(db_session, code='200025', name='Stale Disclosure Fund - Direct - Growth', score=Decimal('91.0'))
    fresh_weights = _add_fund(db_session, code='200026', name='Fresh Disclosure Fund - Direct - Growth', score=Decimal('85.0'))

    db_session.add(StockMaster(isin='INE001A01036', name='RIL', sector='Energy', as_of_date=date(2026, 11, 30), source='test'))
    stale_b = DisclosureBatch(scheme_id=stale_weights.id, as_of_date=date(2026, 7, 31), amc_name='Test AMC', status=DisclosureBatchStatus.WRITTEN)
    fresh_b = DisclosureBatch(scheme_id=fresh_weights.id, as_of_date=date(2026, 11, 30), amc_name='Test AMC', status=DisclosureBatchStatus.WRITTEN)
    db_session.add_all([stale_b, fresh_b])
    db_session.flush()
    db_session.add_all([
        SchemeHolding(batch_id=stale_b.id, isin='INE001A01036', instrument_name='RIL', asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('10'), market_value=Decimal('1')),
        SchemeHolding(batch_id=fresh_b.id, isin='INE001A01036', instrument_name='RIL', asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('10'), market_value=Decimal('1')),
    ])
    db_session.add(MiraMemory(
        user_id=user.id, kind='limit', text_encrypted=encrypt_bytes(b'Not more than 20% in one sector'), confirmed_at=now,
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    picked_ids = {p.scheme_id for p in res.picks}
    assert no_weights.id not in picked_ids
    assert stale_weights.id not in picked_ids
    assert fresh_weights.id in picked_ids
    assert counts['limit_unknown'] == 2


def test_unknown_overlap_ordered_after_known_overlap_with_same_score(db_session, monkeypatch):
    from app.services.explore.fit import FitResult, Unavailable as FitUnavailable
    import app.services.mira.suggest_buy as suggest_buy_mod

    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000215')
    now = datetime.now(timezone.utc)
    imp = Import(household_member_id=self_m.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add(imp)
    db_session.flush()

    f_unknown = _add_fund(db_session, code='200027', name='AAA Unknown Overlap - Direct - Growth', score=Decimal('85.0'), ter=Decimal('0.40'))
    f_known = _add_fund(db_session, code='200028', name='ZZZ Known Overlap - Direct - Growth', score=Decimal('85.0'), ter=Decimal('0.60'))
    db_session.add(NavHistory(scheme_id=f_known.id, date=TODAY, nav=Decimal('100')))
    folio = Folio(household_member_id=self_m.id, scheme_id=f_known.id, folio_number='FK1', plan_type=PlanType.DIRECT)
    db_session.add(folio)
    db_session.flush()
    db_session.add(Transaction(
        folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
        date=date(2024, 1, 1), amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100'),
    ))
    db_session.flush()

    def fake_fit(db, uid, sid, scope, *, now=None):
        if sid == f_known.id:
            return FitResult(
                overlap_pct=Decimal('15.0'), basis='test', shared_stocks=[],
                as_of=TODAY, computed_at=datetime.now(timezone.utc), caveats=[],
            )
        return FitUnavailable(reason='no_disclosure', computed_at=datetime.now(timezone.utc))

    monkeypatch.setattr(suggest_buy_mod, 'portfolio_fit', fake_fit)
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert [p.scheme_id for p in res.picks] == [f_known.id, f_unknown.id]


def test_loan_pick_records_liability_id_in_risks_json(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000216')
    asset = Asset(
        user_id=user.id, asset_class='real_estate', subtype='flat', name='Home Flat',
        status='active', acquired_on_precision='year', cost_basis_kind='purchase',
        entry_precision='exact', source='manual',
    )
    db_session.add(asset)
    db_session.flush()
    db_session.add(AssetOwner(asset_id=asset.id, household_member_id=self_m.id, share_pct=Decimal('100')))
    loan = AssetLiability(
        asset_id=asset.id, borrower_share_pct=Decimal('100'), rate_pct=Decimal('10.2'),
        kind='home_loan', original_amount=Decimal('2000000'),
    )
    db_session.add(loan)
    db_session.flush()
    db_session.add(LiabilityBalance(
        liability_id=loan.id, as_on=date(2026, 12, 1), outstanding=Decimal('1000000'), source='manual',
    ))
    db_session.flush()

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert any(p.kind == 'repay_loan' for p in res.picks)
    saved = db_session.scalar(select(MiraSuggestion).where(MiraSuggestion.user_id == user.id, MiraSuggestion.scheme_id.is_(None)))
    assert saved is not None
    assert {'key': 'loan', 'slots': {'liability_id': str(loan.id)}} in saved.risks_json


def test_simple_rules_not_in_top_blocks_when_mixed_with_scored_picks(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000217')
    _add_fund(db_session, code='200029', name='Scored One - Direct - Growth', score=Decimal('88.0'))
    _add_fund(db_session, code='200030', name='Scored Two - Direct - Growth', score=Decimal('84.0'))
    _add_fund(
        db_session, code='200031', name='Index Three - Direct - Growth',
        category='Other Schemes - Index Funds', cat_raw='Index Funds',
        is_index=True, score=None, ter=Decimal('0.20'),
    )
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert len(res.picks) == 3
    assert not any('no score for this kind of fund' in b.plain.lower() for b in res.blocks if hasattr(b, 'plain'))
    assert any(r.key == 'suggest.simple_rules' for r in res.picks[2].reasons)
    assert not any(r.key == 'suggest.simple_rules' for r in res.picks[0].reasons)


def test_query_count_constant_for_10_and_40_funds_and_below_40(db_session):
    from sqlalchemy import event

    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000218')
    for i in range(10):
        _add_fund(db_session, code=f'2100{i:02d}', name=f'Fund {i} - Direct - Growth', score=Decimal(80 + (i % 10)))

    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    pick_three(ctx, Decimal('10000'))      # the first run also saves the picks
    engine = db_session.get_bind()
    q_10: list[str] = []

    def count_10(conn, cursor, statement, parameters, context, executemany):
        q_10.append(statement)

    event.listen(engine, 'before_cursor_execute', count_10)
    try:
        pick_three(ctx, Decimal('10000'))
    finally:
        event.remove(engine, 'before_cursor_execute', count_10)

    for i in range(10, 40):
        _add_fund(db_session, code=f'2100{i:02d}', name=f'Fund {i} - Direct - Growth', score=Decimal(80 + (i % 10)))

    pick_three(ctx, Decimal('10000'))      # the new picks are saved here
    q_40: list[str] = []

    def count_40(conn, cursor, statement, parameters, context, executemany):
        q_40.append(statement)

    event.listen(engine, 'before_cursor_execute', count_40)
    try:
        pick_three(ctx, Decimal('10000'))
    finally:
        event.remove(engine, 'before_cursor_execute', count_40)

    assert len(q_10) == len(q_40)
    assert len(q_40) < 40


def _hold_one(db, member, fund):
    imp = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    folio = Folio(household_member_id=member.id, scheme_id=fund.id, folio_number='HOLD1', plan_type=PlanType.DIRECT)
    db.add_all([imp, folio, NavHistory(scheme_id=fund.id, date=TODAY, nav=Decimal('100'))])
    db.flush()
    db.add(Transaction(folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE, date=date(2024, 1, 1),
                       amount=Decimal('10000'), units=Decimal('100'), nav=Decimal('100')))
    db.flush()


def test_a_fund_never_wins_because_its_overlap_was_not_checked(db_session, monkeypatch):
    from app.services.explore.fit import FitResult
    import app.services.mira.suggest_buy as suggest_buy_mod
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000231')
    funds = [_add_fund(db_session, code=f'2310{i:02d}', name=f'Same {i:02d} - Direct - Growth', score=Decimal('80') - Decimal(i) / 10)
             for i in range(12)]
    _hold_one(db_session, self_m, funds[0])
    asked = []

    def fit(db, uid, sid, scope, *, now=None):
        asked.append(sid)
        return FitResult(overlap_pct=Decimal('95'), basis='test', shared_stocks=[], as_of=TODAY,
                         computed_at=datetime.now(timezone.utc), caveats=[])
    monkeypatch.setattr(suggest_buy_mod, 'portfolio_fit', fit)
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    picks = pick_three(ctx, Decimal('10000')).picks
    assert [p.scheme_id for p in picks] == [f.id for f in funds[:3]]
    assert {p.scheme_id for p in picks} <= set(asked)
    # The person reads the fund's own score, not the one used for the order.
    assert picks[0].score == Decimal('80')
    assert next(r for r in picks[0].reasons if r.key == 'suggest.reason.score').slots['score'].startswith('80')


def test_scores_switched_off_uses_the_simple_rules_and_says_so(db_session, monkeypatch):
    import app.services.mira.suggest_buy as suggest_buy_mod
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000232')
    _add_fund(db_session, code='232001', name='Any Flexi - Direct - Growth', score=Decimal('90'))
    monkeypatch.setattr(suggest_buy_mod, 'score_visible', lambda *a, **k: False)
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    res = pick_three(ctx, Decimal('10000'))
    assert [p.name for p in res.picks] == ['Any Flexi - Direct - Growth'] and res.picks[0].score is None
    assert any('no score for this kind of fund' in b.plain.lower() for b in res.blocks if hasattr(b, 'plain'))


def test_a_score_the_fund_page_hides_is_not_used(db_session):
    from app.services.explore.score_card import score_card

    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000231')
    funds = [_add_fund(db_session, code=f'2300{i:02d}', name=f'Fund {i} - Direct - Growth') for i in range(5)]
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    now = datetime(TODAY.year, TODAY.month, TODAY.day, 6, tzinfo=timezone.utc)
    assert score_card(db_session, funds[0].id, now=now).state == 'not_scored'
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    assert [p.kind for p in res.picks] == ['none'] and counts['no_score'] == 5

    funds.append(_add_fund(db_session, code='230099', name='Fund Six - Direct - Growth'))
    assert score_card(db_session, funds[0].id, now=now).state != 'not_scored'
    res, counts = pick_three_with_counts(ctx, Decimal('10000'))
    assert len(res.picks) == 3 and counts['no_score'] == 0


def test_every_suggested_fund_names_a_risk(db_session):
    _enable_flags(db_session)
    user, self_m = _make_family(db_session, '+919000000291')
    _add_fund(db_session, code='200291', name='Known Fall Fund - Direct - Growth', score=Decimal('85.0'))
    _add_fund(db_session, code='200292', name='Young Fund - Direct - Growth', score=Decimal('80.0'))
    for row in db_session.scalars(select(ExploreFundMetrics)):
        row.max_drawdown_3y = Decimal('-23.4') if row.name.startswith('Known') else None
    db_session.flush()
    ctx = SkillContext(db=db_session, user=user, member_ids=[self_m.id], member_label='Priya', today=TODAY, language='en')
    risks = {p.name.split()[0]: p.risks[0] for p in pick_three(ctx, Decimal('10000')).picks}
    assert risks['Known'].key == 'suggest.risk.fall' and '23.4' in risks['Known'].slots['fall'] and '-' not in risks['Known'].slots['fall']
    assert risks['Young'].key == 'suggest.risk.fall_unknown'
