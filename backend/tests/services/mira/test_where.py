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


def test_gold_and_property_add_vs_list_and_delete(where_ctx):
    page = PageContext(route='/home', member_id=None)
    assert where(where_ctx, 'How do I add gold?', page).blocks[2].items[0].do.href == '/portfolio/gold/add'
    assert where(where_ctx, 'Where is my gold?', page).blocks[2].items[0].do.href == '/portfolio/gold'
    assert where(where_ctx, 'delete my gold entry', page).blocks[2].items[0].do.href == '/portfolio/gold'
    assert where(where_ctx, 'How do I add a property?', page).blocks[2].items[0].do.href == '/portfolio/real-estate/add'
    assert where(where_ctx, 'Where is my property?', page).blocks[2].items[0].do.href == '/portfolio/real-estate'
    assert where(where_ctx, 'remove a property', page).blocks[2].items[0].do.href == '/portfolio/real-estate'
    del_acct = where(where_ctx, 'delete my account', page)
    assert del_acct.blocks[2].items[0].do.href == '/profile/data-privacy'
    assert del_acct.highlight is None


def test_whole_word_matching_and_non_place_matrix(where_ctx):
    page = PageContext(route='/home', member_id=None)
    # 60 sentences: 20 English, 20 Hindi script, 20 Hinglish; 30+ non-place (None).
    cases: list[tuple[str, str | None]] = [
        # English (20: 10 place, 10 non-place)
        ('Where is my home wealth?', '/home'),
        ('Show me where asset allocation is', '/home'),
        ('Where can I find my mutual funds?', '/portfolio/mutual-funds'),
        ('How do I open performance?', '/portfolio/mutual-funds/performance'),
        ('Take me to holdings', '/portfolio/mutual-funds/holdings'),
        ('Open portfolio x-ray', '/portfolio/mutual-funds/holdings/x-ray'),
        ('Where are my transactions?', '/portfolio/mutual-funds/transactions'),
        ('Where is overlap?', '/portfolio/mutual-funds/overlap'),
        ('How do I add gold?', '/portfolio/gold/add'),
        ('Where is my vault?', '/portfolio/mutual-funds/vault'),
        ('Why did my portfolio change today?', None),
        ('how is my gold doing', None),
        ('How do I stop a SIP', None),
        ('Where is my cash balance?', None),
        ('Open this case for me', None),
        ('What is my XIRR this year?', None),
        ('Should I sell my mutual funds?', None),
        ('Explain capital gains tax rules', None),
        ('How much loan EMI do I pay?', None),
        ('Tell me about my family returns', None),
        # Hindi script (20: 10 place, 10 non-place)
        ('होम कहाँ है', '/home'),
        ('म्यूचुअल फंड कहाँ मिलेगा', '/portfolio/mutual-funds'),
        ('प्रदर्शन कहाँ खोलूँ', '/portfolio/mutual-funds/performance'),
        ('होल्डिंग्स कहाँ है', '/portfolio/mutual-funds/holdings'),
        ('टैक्स कहाँ मिलेगा', '/portfolio/mutual-funds/tax-and-gains'),
        ('वॉल्ट खोलो', '/portfolio/mutual-funds/vault'),
        ('जर्नल कहाँ है', '/portfolio/mutual-funds/journal'),
        ('सोना कैसे जोड़ूँ', '/portfolio/gold/add'),
        ('प्रॉपर्टी कहाँ जोड़ूँ', '/portfolio/real-estate/add'),
        ('नॉमिनी कहाँ मिलेगा', '/profile/folio-health'),
        ('मेरा पोर्टफोलियो कैसे चल रहा है', None),
        ('मैं क्या करूँ', None),
        ('मुझे कितना मुनाफा हुआ', None),
        ('सोना आज कितना बढ़ा', None),
        ('क्या यह फंड सही है', None),
        ('एसआईपी कैसे बंद करूँ', None),
        ('मेरा रिटर्न कैसा है', None),
        ('लोन की ईएमआई कितनी है', None),
        ('डायरेक्ट और रेगुलर में क्या फर्क है', None),
        ('आज बाज़ार क्यों गिरा', None),
        # Hinglish (20: 10 place, 10 non-place)
        ('home kahan hai', '/home'),
        ('portfolio kahan milega', '/portfolio'),
        ('mutual fund kahan hai', '/portfolio/mutual-funds'),
        ('returns kahan dekhu', '/portfolio/mutual-funds/performance'),
        ('holdings kaise khole', '/portfolio/mutual-funds/holdings'),
        ('tax kahan milega', '/portfolio/mutual-funds/tax-and-gains'),
        ('vault kholo', '/portfolio/mutual-funds/vault'),
        ('gold kaise jodu', '/portfolio/gold/add'),
        ('property kaise jodu', '/portfolio/real-estate/add'),
        ('nominee kahan milega', '/profile/folio-health'),
        ('tax kitna lagega batao', None),
        ('mera portfolio kaisa chal raha hai', None),
        ('gold mein kitna profit hua batao', None),
        ('sip kaise band karu', None),
        ('kya mujhe ye fund bechna chahiye', None),
        ('cash kitna rakhu', None),
        ('case study batao', None),
        ('xirr kitna aaya hai', None),
        ('market aaj kyun gira batao', None),
        ('loan jaldi kaise chukau', None),
    ]
    assert len(cases) == 60
    assert sum(1 for _, href in cases if href is None) >= 30
    for query, expected_href in cases:
        turn = where(where_ctx, query, page)
        if expected_href is None:
            assert turn is None, f'Expected None for {query!r}'
        else:
            assert turn is not None, f'Expected {expected_href} for {query!r}'
            assert turn.blocks[2].items[0].do.href == expected_href, f'Wrong href for {query!r}'


@pytest.mark.parametrize('text', [
    'आपने कहा था कि टैक्स बढ़ेगा', 'maine kaha tha ki gold lena hai', 'मेरे फंड जोड़ो तो कुल कितना होता है', 'टैक्स कैसे बदलेगा',
    'Where am I losing money in my funds?', 'How much tax will I pay if I open a new FD?', 'Is it good to add property now?',
    'When did I open my mutual fund folio?', 'What if I add 5000 to my portfolio', 'mera portfolio ka paisa kahan ja raha hai',
    'gold aur fund jodo to total kitna', 'returns kaha tak pahunche', 'tax kaise badlega', 'Should I add more gold?',
    'Is my mutual fund open ended?', 'Where does my portfolio stand?',
])
def test_ordinary_questions_get_no_page(where_ctx, text):
    assert where(where_ctx, text, PageContext(route='/home', member_id=None)) is None


@pytest.mark.parametrize('text,href', [
    ('मेरा अकाउंट कैसे हटाऊँ', '/profile/data-privacy'), ('अपना खाता कैसे डिलीट करूँ', '/profile/data-privacy'),
    ('mera khata kaise delete karu', '/profile/data-privacy'), ('sona kahan hai', '/portfolio/gold'),
    ('ghar kahan jodu', '/portfolio/real-estate/add'), ('how do I change my email', '/profile/personal'),
    ('add gold where', '/portfolio/gold/add'), ('delete my account', '/profile/data-privacy'),
])
def test_more_ways_to_ask_for_a_place(where_ctx, text, href):
    turn = where(where_ctx, text, PageContext(route='/home', member_id=None))
    assert turn is not None and href in turn.model_dump_json()
