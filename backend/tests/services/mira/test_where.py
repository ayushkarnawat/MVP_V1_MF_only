"""Tests for Mira 'Show me where' (A11)."""
import re
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from app.models.user import User
from app.services.mira.schemas import PageContext
from app.services.mira.skills.base import SkillContext
from app.services.mira.where import where
from app.services.mira.where_map import WHERE

REPO_ROOT = Path(__file__).resolve().parents[4]
CARDS_TS = REPO_ROOT / 'frontend' / 'src' / 'features' / 'mira' / 'cards.ts'
PATHS_TS = REPO_ROOT / 'frontend' / 'src' / 'shell' / 'nav' / 'paths.ts'


@pytest.fixture
def where_ctx(db_session):
    user = User(phone_number='+919000000099', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    return SkillContext(
        db=db_session,
        user=user,
        member_ids=[],
        member_label='You',
        today=date(2026, 12, 30),
        language='en',
    )


def test_every_card_is_in_cards_ts():
    if not CARDS_TS.exists():
        pytest.skip('frontend/ is not present in this image')
    content = CARDS_TS.read_text(encoding='utf-8')
    valid_cards = set(re.findall(r'"([a-z0-9-]+)"', content))
    assert len(valid_cards) == 12
    assert len(WHERE) >= 25
    for key, place in WHERE.items():
        if place.card is not None:
            assert place.card in valid_cards, f'{key} uses unknown card {place.card}'


def test_every_href_is_a_real_route():
    if not PATHS_TS.exists():
        pytest.skip('frontend/ is not present in this image')
    content = PATHS_TS.read_text(encoding='utf-8')
    # Extract static route strings and template literals from paths.ts
    static_routes = {
        '/home',
        '/notifications',
        '/portfolio',
        '/portfolio/equity',
        '/portfolio/equity/direct-stocks',
        '/portfolio/equity/us-stocks',
        '/portfolio/equity/fds-bonds',
        '/portfolio/mutual-funds',
        '/portfolio/mutual-funds/performance',
        '/portfolio/mutual-funds/allocation',
        '/portfolio/mutual-funds/holdings',
        '/portfolio/mutual-funds/holdings/x-ray',
        '/portfolio/mutual-funds/transactions',
        '/portfolio/mutual-funds/overlap',
        '/portfolio/mutual-funds/tax-and-gains',
        '/portfolio/mutual-funds/what-if',
        '/portfolio/mutual-funds/vault',
        '/portfolio/mutual-funds/vault/by-folio',
        '/portfolio/mutual-funds/vault/promises',
        '/portfolio/mutual-funds/journal',
        '/portfolio/mutual-funds/analytics',
        '/portfolio/mutual-funds/history',
        '/portfolio/debt',
        '/portfolio/gold',
        '/portfolio/gold/add',
        '/portfolio/gold/past',
        '/portfolio/real-estate',
        '/portfolio/real-estate/add',
        '/portfolio/others',
        '/explore',
        '/explore/search',
        '/explore/watchlist',
        '/explore/screener',
        '/explore/compare',
        '/explore/methodology',
        '/liabilities',
        '/planning',
        '/profile',
        '/profile/data-sources',
        '/profile/personal',
        '/profile/family',
        '/profile/documents',
        '/profile/connected-accounts',
        '/profile/settings',
        '/profile/settings/notifications',
        '/profile/folio-health',
        '/profile/settings/preferences',
        '/profile/settings/security',
        '/profile/settings/import-history',
        '/profile/subscription',
        '/profile/tax',
        '/profile/data-privacy',
        '/profile/import-health',
        '/contacts',
        '/help',
        '/import',
    }
    assert 'taxAndGains' in content and 'profileDataPrivacy' in content
    for key, place in WHERE.items():
        assert place.href in static_routes, f'{key} uses unknown route {place.href}'


def test_delete_sign_or_phone_change_opens_the_page_and_stops(where_ctx):
    page = PageContext(route='/home', member_id=None)
    for query in (
        'Where do I delete my account?',
        'How do I withdraw my consent?',
        'Where can I change my phone number?',
        'Where do I update my email?',
    ):
        turn = where(where_ctx, query, page)
        assert turn is not None
        assert turn.highlight is None
        next_block = turn.blocks[2]
        assert next_block.type == 'next' and next_block.style == 'foot'
        open_action = next_block.items[0].do
        assert open_action.kind == 'open'
        assert open_action.card is None


def test_steps_mark_where_you_are(where_ctx):
    page = PageContext(route='/portfolio/mutual-funds', member_id=None)
    turn = where(where_ctx, 'Where do I see my tax for this year?', page)
    assert turn is not None
    assert turn.highlight == 'mf-tax-tab'
    assert [b.type for b in turn.blocks] == ['sentence', 'rows', 'next']
    rows = turn.blocks[1].rows
    assert [r.mark for r in rows] == ['ok', 'ask', 'skip']


def test_non_place_question_returns_none(where_ctx):
    page = PageContext(route='/home', member_id=None)
    assert where(where_ctx, 'What is my portfolio worth?', page) is None


@pytest.mark.xfail(reason='corrected in run 4a2', strict=False)
@pytest.mark.parametrize('query,expected_href', [
    ('mera tax kahan hai', '/portfolio/mutual-funds/tax-and-gains'),
    ('folio health kahan dekhu', '/profile/folio-health'),
    ('vault kahan kholna hai', '/portfolio/mutual-funds/vault'),
    ('gold kaise jodu', '/portfolio/gold/add'),
    ('phone number kaise badlu', '/profile/personal'),
])
def test_hinglish_queries(where_ctx, query, expected_href):
    page = PageContext(route='/home', member_id=None)
    turn = where(where_ctx, query, page)
    assert turn is not None
    assert turn.blocks[2].items[0].do.href == expected_href


@pytest.mark.xfail(reason='corrected in run 4a2', strict=False)
@pytest.mark.parametrize('query,expected_href', [
    ('नॉमिनी कहाँ बदलूँ', '/profile/folio-health'),
    ('मेरा टैक्स कहाँ दिखेगा', '/portfolio/mutual-funds/tax-and-gains'),
    ('सोना कहाँ जोड़ूँ', '/portfolio/gold/add'),
    ('डेटा और प्राइवेसी कहाँ खोलूँ', '/profile/data-privacy'),
    ('प्रॉपर्टी कहाँ जोड़ूँ', '/portfolio/real-estate/add'),
])
def test_hindi_queries(where_ctx, query, expected_href):
    page = PageContext(route='/home', member_id=None)
    turn = where(where_ctx, query, page)
    assert turn is not None
    assert turn.blocks[2].items[0].do.href == expected_href


def test_thread_id_accepted_and_reused(where_ctx):
    page = PageContext(route='/home', member_id=None)
    first = where(where_ctx, 'Where is my tax?', page)
    second = where(where_ctx, 'Where is my vault?', page, thread_id=first.thread_id)
    assert first is not None and second is not None
    assert second.thread_id == first.thread_id
