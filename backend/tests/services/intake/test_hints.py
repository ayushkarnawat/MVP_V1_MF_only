from datetime import date

import pytest


@pytest.mark.parametrize('url,expected', [
    ('https://hsbc.co.in/file', True), ('https://assetmanagement.hsbc.co.in/file', True),
    ('https://evilhsbc.co.in', False), ('https://hsbc.co.in.evil.com', False),
    (r'https://evil.com\@hsbc.co.in/x', False),
    ('http://hsbc.co.in', False), ('https://hsbc.co.in@evil.com', False),
])
def test_host_allowed(url, expected):
    from app.services.intake.hints import host_allowed
    assert host_allowed(url, ['hsbc.co.in']) is expected


DECEMBER = date(2026, 12, 31)


def test_every_by_hand_house_has_a_hint_of_its_own():
    from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    from app.services.intake.hints import _BY_HAND, hint_for, host_allowed
    registries = {'holdings': AMC_DISCLOSURE_RESOLVERS, 'factsheet': AMC_RESOLVERS}
    by_hand = {(kind, name) for kind, registry in registries.items()
               for name, entry in registry.items() if entry.kind.name == 'MANUAL'}
    assert by_hand <= set(_BY_HAND)
    for kind, name in _BY_HAND:
        assert name in registries[kind]
        info = hint_for(kind, name, DECEMBER)
        assert host_allowed(info.page_url, info.allowed_hosts)


@pytest.mark.parametrize('kind,name,pick,avoid', [
    ('holdings', 'ITI Mutual Fund', 'The monthly portfolio of all schemes for 31 December.', None),
    ('holdings', 'HSBC Mutual Fund', 'The monthly portfolios for 31 December, one per fund.', None),
    ('holdings', 'Bandhan Mutual Fund', 'The tab "Monthly and Half Yearly", month December 2026.', 'Not the fortnightly files.'),
    ('holdings', 'Edelweiss Mutual Fund', '"Monthly Portfolio - December 2026 (all schemes, xlsx)".', 'Not the fortnightly debt file.'),
    ('factsheet', 'Kotak Mahindra Mutual Fund', 'The factsheet for December 2026 (pdf).', None),
    ('factsheet', 'HDFC Mutual Fund', 'The factsheets for December 2026 (pdf).', None),
    ('factsheet', 'JM Financial Mutual Fund', 'The factsheet named "January 2027" (pdf). It has December\'s data.', None),
    ('factsheet', 'Bandhan Mutual Fund', 'The factsheet named "January 2027" (pdf). It has December\'s data.', None),
])
def test_hint_texts(kind, name, pick, avoid):
    from app.services.intake.hints import hint_for
    hint = hint_for(kind, name, DECEMBER).hint
    assert (hint.pick, hint.avoid) == (pick, avoid)


def test_automatic_house_uses_its_registry_page():
    from app.services.intake.hints import hint_for
    info = hint_for('holdings', 'Nippon India Mutual Fund', DECEMBER)
    assert (info.short_name, info.allowed_hosts) == ('Nippon India', ['mf.nipponindiaim.com'])
    assert info.page_url.startswith('https://mf.nipponindiaim.com/')
    info = hint_for('holdings', 'SBI Mutual Fund', DECEMBER)
    assert (info.short_name, info.page_url, info.allowed_hosts) == ('SBI', '', [])
