from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.mira import MiraBriefing, MiraInvestigation, MiraPreference, MiraWorldEvent
from app.models.reference import NavHistory
from app.models.transaction import Transaction
from app.models.user import User, HouseholdMember
from app.services.mira.errors import MiraError
from test_detective_recipes import falling
from test_money_map import money_family, offline, TODAY

NOW=datetime(2026,12,29,18,tzinfo=timezone.utc)
SINCE=NOW-timedelta(days=1,hours=9)


@pytest.fixture
def away(falling,monkeypatch):
    from app.services.mira import briefing
    ctx,funds,folios=falling
    for tx in ctx.db.scalars(select(Transaction)):
        tx.units*=100; tx.amount*=100
    ctx.db.add(MiraPreference(user_id=ctx.user.id,last_seen_at=SINCE))
    ctx.db.flush()
    monkeypatch.setattr(briefing,'load_status',lambda *a:NS(enabled=True,consent={'mira':'given'},popup=True,language='en'))
    async def fail_fetch(*a, **kw):
        raise AssertionError('Fetcher forbidden')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached',fail_fetch)
    return ctx,funds,folios,briefing


def make(away):
    ctx,_,_,module=away
    return module.make_briefing(ctx.db,ctx.user,SINCE,NOW)


def saved(away):
    ctx,_,_,module=away
    return module.save_briefing(ctx.db,ctx.user,make(away))


def test_quiet_day_gives_nothing(away):
    ctx,_,_,_=away
    ctx.db.query(MiraWorldEvent).delete();ctx.db.flush()
    assert make(away) is None


def test_biggest_rupee_effect_is_named_first(away):
    result=make(away)
    assert result.facts['scheme_id']==str(away[1][0].id)
    assert result.facts['figures']['change']=='-27300.00'


def test_gain_elsewhere_is_told_too(away):
    ctx,funds,_,_=away
    ctx.db.get(NavHistory,(funds[1].id,TODAY)).nav=D('140');ctx.db.flush()
    result=make(away)
    assert result.facts['figures']['total_change']=='8700.00'
    assert 'more than made up' in result.sentences['en']


def test_not_in_your_prices_yet_line(away):
    ctx,_,_,module=away
    ctx.db.scalar(select(MiraWorldEvent)).starts_at=NOW-timedelta(hours=1);ctx.db.flush()
    row=saved(away)
    result=module.current(ctx.db,ctx.user,NOW)
    assert row is not None and row.facts_json['pending'] and result.rows[1].label=='Not in your prices yet'


def test_shown_once_a_visit_and_not_again_on_refresh(away):
    ctx,_,_,module=away
    row=saved(away)
    first=module.current(ctx.db,ctx.user,NOW)
    shown=row.shown_at
    assert module.current(ctx.db,ctx.user,NOW+timedelta(minutes=2))==first
    assert row.shown_at==shown
    assert module.current(ctx.db,ctx.user,NOW+timedelta(days=1)) is None


def test_two_tabs_show_one(away):
    ctx,_,_,module=away
    row=saved(away)
    assert module.current(ctx.db,ctx.user,NOW)
    assert module.current(ctx.db,ctx.user,NOW)
    assert len(list(ctx.db.scalars(select(MiraBriefing).where(MiraBriefing.shown_at.is_not(None)))))==1
    assert row.shown_at is not None


def test_away_six_months_says_since_30_days(away):
    result=away[3].make_briefing(away[0].db,away[0].user,NOW-timedelta(days=180),NOW)
    assert result.since==NOW-timedelta(days=30)


def test_new_user_without_a_portfolio_gets_nothing(away):
    ctx,_,_,module=away
    user=User(phone_number='+919000000044',created_at=NOW);ctx.db.add(user);ctx.db.flush()
    assert module.make_briefing(ctx.db,user,SINCE,NOW) is None


def test_popup_switch_off(away,monkeypatch):
    ctx,_,_,module=away
    row=saved(away)
    monkeypatch.setattr(module,'load_status',lambda *a:NS(enabled=True,consent={'mira':'given'},popup=False,language='en'))
    assert module.current(ctx.db,ctx.user,NOW) is None and row.shown_at is None


def test_every_figure_is_in_facts_json(away):
    ctx,_,_,module=away
    row=saved(away)
    assert row.facts_json['member_ids']==[str(mid) for mid in ctx.member_ids]
    assert row.facts_json['subject']['scheme_id']==str(away[1][0].id)
    assert set(row.facts_json['figures'])>={'change','affected','share_pct','total_change'}
    assert ctx.db.scalar(select(MiraInvestigation).where(MiraInvestigation.briefing_id==row.id))
    assert 'Invented' not in str(row.facts_json)
    assert 'Invented' not in row.text_encrypted


def test_hindi_briefing_has_the_same_figures(away):
    from app.services.mira.money_text import rupees
    result=make(away)
    for lang in ('en','hi'):
        assert rupees('27300') in result.sentences[lang]
    assert result.facts['figures']['change']=='-27300.00'


def test_unshared_member_disappears_between_night_and_morning(away):
    ctx,_,_,module=away
    row=saved(away)
    other=User(phone_number='+919000000045',created_at=NOW);ctx.db.add(other);ctx.db.flush()
    ctx.db.get(HouseholdMember,ctx.member_ids[0]).user_id=other.id;ctx.db.flush()
    assert module.current(ctx.db,ctx.user,NOW) is None and row.shown_at is None


def test_consent_taken_back_hides_unshown_briefing(away,monkeypatch):
    ctx,_,_,module=away
    row=saved(away)
    monkeypatch.setattr(module,'load_status',lambda *a:NS(enabled=True,consent={'mira':None},popup=True,language='en'))
    assert module.current(ctx.db,ctx.user,NOW) is None and row.shown_at is None


def test_visit_does_not_shorten_later_briefing(away):
    ctx,_,_,module=away
    assert module.current(ctx.db,ctx.user,NOW) is None
    assert module.briefing_since(ctx.db,ctx.user,NOW+timedelta(hours=1))==SINCE


def test_current_never_creates_a_briefing(away):
    ctx,_,_,module=away
    saved(away)
    count=ctx.db.query(MiraBriefing).count()
    assert module.current(ctx.db,ctx.user,NOW)
    assert ctx.db.query(MiraBriefing).count()==count+1


def test_four_buttons_match_k1(away):
    ctx,_,_,module=away
    row=saved(away)
    result=module.current(ctx.db,ctx.user,NOW)
    assert [i.do.model_dump(exclude_none=True) for i in result.items]==[dict(kind='ask',text='What should I do?'),dict(kind='ask',text='How do you know?'),dict(kind='focus'),dict(kind='react',target='briefing',id=str(row.id),value='not_useful')]


def test_reaction_other_households_id_is_404(away):
    from app.api.mira.reactions import react,ReactionIn
    ctx,_,_,_=away
    row=saved(away)
    other=User(phone_number='+919000000047',created_at=NOW);ctx.db.add(other);ctx.db.flush()
    with pytest.raises(MiraError) as error:
        react(ctx.db,other,ReactionIn(target='briefing',id=row.id,value='useful'),NOW)
    assert error.value.status_code==404 and row.reaction is None


def test_reaction_undo_restores_last_value(away):
    from app.api.mira.reactions import react,ReactionIn
    ctx,_,_,_=away
    row=saved(away)
    for value in ('useful','not_useful','undo'):
        react(ctx.db,ctx.user,ReactionIn(target='briefing',id=row.id,value=value),NOW)
    assert row.reaction=='useful'


def test_kind_waved_away_means_last_two(away):
    ctx,_,_,module=away
    for n,value in enumerate(('not_useful','useful','not_useful')):
        ctx.db.add(MiraBriefing(user_id=ctx.user.id,since=SINCE,until=NOW+timedelta(seconds=n),facts_json={'event_kind':'sector'},reaction=value))
    ctx.db.flush()
    assert not module.waved_away(ctx.db,ctx.user,'sector')


def test_due_family_goal_doubles_score_before_threshold(away):
    from app.models.mira import MiraGoalProfile
    ctx,_,_,_=away
    row=ctx.db.scalar(select(MiraWorldEvent))
    row.moves_json=[{**row.moves_json[0],'change_pct':'-0.2'}]
    ctx.db.flush()
    assert make(away) is None
    ctx.db.add(MiraGoalProfile(user_id=ctx.user.id,goal='home',name='Invented Family Goal',target_date=TODAY+timedelta(days=365)))
    ctx.db.flush()
    assert make(away) is not None


def test_twice_waved_kind_halves_score_before_threshold(away):
    ctx,_,_,_=away
    row=ctx.db.scalar(select(MiraWorldEvent))
    row.moves_json=[{**row.moves_json[0],'change_pct':'-0.4'}]
    ctx.db.flush()
    assert make(away) is not None
    for n in range(2):
        ctx.db.add(MiraBriefing(user_id=ctx.user.id,since=SINCE,until=SINCE+timedelta(seconds=n),
            facts_json={'event_kind':'sector'},reaction='not_useful'))
    ctx.db.flush()
    assert make(away) is None


def test_threshold_uses_the_full_family_value(away,monkeypatch):
    ctx,_,_,module=away
    original=module.build_map
    def including_other_assets(*args):
        return replace(original(*args),total_value=D('25000000'))
    monkeypatch.setattr(module,'build_map',including_other_assets)
    assert make(away) is None


def test_briefing_refresh_filters_changed_funds(away):
    ctx,funds,_,module=away
    saved(away)
    assert module.families_for_refresh(ctx.db,{funds[0].id})=={ctx.user.id}
    assert module.families_for_refresh(ctx.db,{uuid4()})==set()


def test_briefing_job_scores_first_and_commits_per_user(away,monkeypatch,caplog):
    from contextlib import contextmanager
    from app.scripts import mira_briefings as job
    ctx,_,_,module=away
    other=User(phone_number='+919000000049',created_at=NOW);ctx.db.add(other);ctx.db.flush()
    ctx.db.add(MiraPreference(user_id=other.id,last_seen_at=SINCE));ctx.db.flush()
    seen=[]
    @contextmanager
    def session():
        yield ctx.db
    def make_one(db,user,since,until):
        seen.append(str(user.id))
        if user.id==sorted((ctx.user.id,other.id),key=str)[0]:
            raise RuntimeError('Invented private question')
    monkeypatch.setattr(job,'SessionLocal',session)
    monkeypatch.setattr(job,'score_yesterday',lambda *a,**kw:seen.append('scored'))
    monkeypatch.setattr(job,'make_briefing',make_one)
    monkeypatch.setattr(ctx.db,'commit',lambda:seen.append('commit'))
    job.main(now=NOW)
    assert seen[0]=='scored'
    assert {str(ctx.user.id),str(other.id)}.issubset(seen)
    assert seen.count('commit')==1
    assert 'Invented private question' not in caplog.text


def test_broken_users_scoring_does_not_stop_the_next_user(away,monkeypatch):
    from contextlib import contextmanager
    from app.scripts import mira_briefings as job
    ctx,_,_,_=away
    other=User(phone_number='+919000000050',created_at=NOW);ctx.db.add(other);ctx.db.flush()
    ctx.db.add(MiraPreference(user_id=other.id,last_seen_at=SINCE));ctx.db.flush()
    bad,good=sorted((ctx.user.id,other.id),key=str)
    made=[]
    @contextmanager
    def session(): yield ctx.db
    def score(db,on,*,user=None):
        if user is None or user.id==bad:
            raise RuntimeError('Invented private question')
        return 0
    monkeypatch.setattr(job,'SessionLocal',session)
    monkeypatch.setattr(job,'score_yesterday',score)
    monkeypatch.setattr(job,'make_briefing',lambda db,user,*a:made.append(user.id))
    monkeypatch.setattr(ctx.db,'commit',lambda:None)
    job.main(now=NOW)
    assert made==[good]
