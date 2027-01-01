from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.reference import ExploreFundMetrics, Scheme, StockMaster
from app.services.mira.asked_inputs import completes, pair_skill, read_inputs
from app.services.mira.registry import all_skills
from app.services.mira.resolve import Slots
from test_trial_skills import family  # noqa: F401

ENTRIES = {entry.key: entry for entry in all_skills()}


@pytest.fixture
def lane(family):
    ctx, _ = family
    ids = {}
    for name, category in (('Zebra Flexi Cap Fund Direct Growth', 'Equity Scheme - Flexi Cap Fund'), ('Quokka Bluechip Fund Direct Growth', 'Equity Scheme - Large Cap Fund'),
                           ('Zebra Technology Fund Direct Growth', 'Equity Scheme - Sectoral/ Thematic'), ('Quokka Mid Fund Direct Growth', 'Equity Scheme - Large & Mid Cap Fund'),
                           ('Quokka Tiny Fund Direct Growth', 'Equity Scheme - Small Cap Fund'), ('Quokka Cash Fund Direct Growth', 'Debt Scheme - Liquid Fund'),
                           ('Quokka Centre Fund Direct Growth', 'Equity Scheme - Mid Cap Fund')):
        scheme = Scheme(name=name, amc_name=name.split()[0] + ' Mutual Fund', sebi_category=category)
        ctx.db.add(scheme)
        ctx.db.flush()
        ids[name.split(' Fund')[0]] = str(scheme.id)
        ctx.db.add(ExploreFundMetrics(scheme_id=scheme.id, name=name, amc_name=scheme.amc_name, search_key=name.casefold(), plan_type='direct',
            option_kind='growth', category_key=category, category_raw=category, is_live=True, eligibility='ok', ret_3y=Decimal('12'), ter=Decimal('0.4'),
            history_days=4200, nav=Decimal('12'), nav_date=ctx.today, source_nav_date=ctx.today, computed_at=datetime.now(timezone.utc), formula_version='synthetic'))
    for isin, name, sector, symbol in (('INE000000011', 'Infosys Ltd', 'Information Technology', 'INFY'), ('INE000000012', 'Reliance Industries Ltd', 'Oil', 'RELIANCEX'),
                                       ('INE000000013', 'Reliance Power Ltd', 'Power', 'RPOWER'), ('INE000000014', 'HDFC Bank Ltd', 'Banks', 'HDFCBANK')):
        ctx.db.add(StockMaster(isin=isin, name=name, sector=sector, nse_symbol=symbol, as_of_date=date(2026, 12, 1), source='synthetic'))
    ctx.db.flush()
    def read(key, text, *, page_fund=None, **slots):
        return read_inputs(ctx, ENTRIES[key], text, SimpleNamespace(scheme_id=page_fund, route='/home'), Slots(skill_key=key, **slots))
    return SimpleNamespace(ctx=ctx, ids=ids, read=read)


@pytest.mark.parametrize('text,topic', [
    ('What is NAV?', 'nav'), ('What does expense ratio mean?', 'expense_ratio'), ('एनएवी क्या है?', 'nav'), ('SIP क्या है?', 'sip'), ('ELSS kya hota hai?', 'elss'),
    ('What is a large cap fund?', 'cap_size'), ('Explain exit load', 'exit_load'), ('What is an SWP?', 'swp'), ('LTCG ka matlab?', 'ltcg_stcg'),
    ('Difference between regular and direct plans', 'regular_direct'), ('Explain a mutual fund', 'mutual_fund'), ('What is a folio?', 'folio'),
    ('What is TER?', 'expense_ratio'), ('How do units work?', 'units'), ('What is an index fund?', 'index_fund'), ('फोलियो क्या होता है?', 'folio')])
def test_terms(lane, text, topic):
    assert lane.read('explain.term', text).values == {'topic': topic}


def test_every_term_can_be_found_and_is_in_the_library():
    from app.services.mira.asked_inputs import _TERMS
    from app.services.mira.library_drafts import DRAFTS
    assert {key for key, _ in _TERMS} == {row[0] for row in DRAFTS}


def test_unknown_term_is_asked(lane):
    assert lane.read('explain.term', 'Explain the gobbledygook').ask == 'ask.which_term'


@pytest.mark.parametrize('text,topic', [('How is XIRR calculated?', 'xirr'), ('Why are these two XIRRs different?', 'xirr_differs'), ('How is TER worked out?', 'ter'),
                                        ('How does FIFO work?', 'fifo_lots'), ('CAGR kaise nikalta hai?', 'cagr'), ('Why does my statement show another return?', 'xirr_differs')])
def test_workings(lane, text, topic):
    assert lane.read('explain.how_calculated', text).values == {'topic': topic}


@pytest.mark.parametrize('text,page', [('Where do I add a statement?', 'statement'), ('Open the Vault', 'vault'), ('Gold ka page dikhao', 'gold'), ('Open contacts', 'contacts'),
                                       ('Where do I add property?', 'property'), ('Take me to notes', 'journal'), ('Where can I upload a CAS?', 'statement'), ('वॉल्ट कहाँ है?', 'vault')])
def test_pages(lane, text, page):
    assert lane.read('explain.app_help', text).values == {'page': page}


@pytest.mark.parametrize('text,ending', [('Show small cap funds', 'Small Cap Fund'), ('Show large cap funds', 'Large Cap Fund'), ('large and mid cap funds', 'Large & Mid Cap Fund'),
                                         ('midcap funds dikhao', '- Mid Cap Fund'), ('स्मॉल कैप फंड दिखाओ', 'Small Cap Fund'), ('list liquid funds', 'Liquid Fund'), ('flexicap funds', 'Flexi Cap Fund')])
def test_categories(lane, text, ending):
    assert lane.read('explore.category', text).values['category'].endswith(ending)


def test_no_category_is_asked(lane):
    assert lane.read('explore.category', 'Show funds in this category?').ask == 'ask.which_category'


def test_stock_for_market_funds(lane):
    assert lane.read('explore.holds_stock', 'Which funds hold Infosys?').values == {'isin': 'INE000000011'}
    assert lane.read('explore.holds_stock', 'which funds own INFY').values == {'isin': 'INE000000011'}
    assert lane.read('explore.holds_stock', 'Which mutual funds hold HDFC Bank shares?').values == {'isin': 'INE000000014'}
    several = lane.read('explore.holds_stock', 'Which funds hold Reliance?')
    assert several.ask == 'ask.which_company' and [label for _, label in several.options] == ['Reliance Power Ltd', 'Reliance Industries Ltd']
    assert lane.read('explore.holds_stock', 'Which funds hold Wombat Steelworks?').ask == 'ask.which_company'


@pytest.mark.parametrize('text,stock', [('How much Infosys do I own through my funds?', 'infosys'), ('How much money do I have in Reliance?', 'Reliance'),
                                        ('How much of my money is in Wombat Steelworks?', 'Wombat Steelworks'), ('Show my company exposure', None)])
def test_stock_inside_own_funds(lane, text, stock):
    assert lane.read('overlap.stock', text).values.get('stock') == stock


@pytest.mark.parametrize('text,sector', [('How much IT do I have?', 'it_tech'), ('Is it all in one place?', None), ('How much do I have in banks?', 'banks_financials'),
                                         ('बैंकिंग में मेरा कितना पैसा है?', 'banks_financials'), ('pharma exposure', 'pharma_health'), ('Show my sector exposure', None)])
def test_sectors(lane, text, sector):
    assert lane.read('overlap.sector', text).values.get('sector') == sector


def test_two_funds(lane):
    first, second = lane.ids['Zebra Flexi Cap'], lane.ids['Quokka Bluechip']
    assert lane.read('explore.compare', 'Compare Zebra Flexi Cap and Quokka Bluechip').values == {'scheme_ids': [first, second]}
    assert lane.read('overlap.two_funds', 'overlap between Zebra Flexi Cap and Quokka Bluechip').values == {'fund': first, 'fund_b': second}
    assert lane.read('explore.compare', 'Compare this with Quokka Bluechip', page_fund=first).values == {'scheme_ids': [first, second]}
    assert lane.read('explore.compare', 'Show these funds side by side?').ask == 'ask.which_funds'


@pytest.mark.parametrize('text,key', [('Compare Zebra Flexi Cap and Quokka Bluechip', 'explore.compare'), ('overlap between Zebra Flexi Cap and Quokka Bluechip', 'overlap.two_funds'),
                                      ('Zebra Flexi Cap vs Quokka Bluechip', 'explore.compare'), ('Compare my returns with the Nifty', None), ('Zebra Flexi Cap and Quokka Bluechip', None)])
def test_a_named_pair_says_what_is_asked(text, key):
    assert pair_skill(text) == key


def test_filters(lane):
    assert lane.read('explore.filter', 'Funds with expense ratio below 0.5%').values == {'cost_max': '0.5'}
    assert lane.read('explore.filter', 'Quokka small cap funds above 1,000 crore').values == {
        'category': 'Equity Scheme - Small Cap Fund', 'amc': 'quokka_mutual_fund', 'size_min': '1000'}
    assert lane.read('explore.filter', 'funds with return over 15%').values == {'ret3y_min': '15'}
    assert lane.read('explore.filter', 'low risk flexi cap funds').values == {'category': 'Equity Scheme - Flexi Cap Fund', 'risk': 'low'}
    assert lane.read('explore.filter', 'cheapest large cap funds').values == {'category': 'Equity Scheme - Large Cap Fund', 'sort': 'cost', 'dir': 'asc'}
    assert lane.read('explore.filter', 'Show funds with these filters?').ask == 'ask.which_category'


def test_find_similar_and_fund_page(lane):
    fund = lane.ids['Zebra Flexi Cap']
    assert lane.read('explore.find', 'Find Zebra flexi cap').values == {'text': 'Zebra flexi cap'}
    assert lane.read('explore.similar', 'funds like Zebra Flexi Cap').values == {'scheme_id': fund}
    assert lane.read('explore.similar', 'Show similar funds', page_fund=fund).values == {'scheme_id': fund}
    assert lane.read('explore.similar', 'Show similar funds').ask == 'ask.which_fund'
    assert lane.read('costs.exit_load_today', 'Exit load on Zebra Flexi Cap', fund_id=fund).ask == 'ask.how_much'


@pytest.mark.parametrize('text,expected', [('What did I write about Zebra?', 'Zebra'), ('find my note about college', 'college'), ('show my journal notes', ' ')])
def test_notes(lane, text, expected):
    assert lane.read('records.journal', text).values == {'text': expected}


def test_papers(lane):
    assert lane.read('records.vault', 'Find my insurance paper').values == {'text': 'insurance'}
    assert lane.read('records.vault', 'Show my vault documents?').ask == 'ask.which_paper'


def test_why_did_it_move(lane):
    fund, other = lane.ids['Zebra Technology'], lane.ids['Quokka Bluechip']
    assert lane.read('explain.why_moved', 'Why did Zebra Technology fall?').values == {'kind': 'fund', 'scheme_id': fund}
    assert lane.read('explain.why_moved', 'Why is my portfolio down today?', fund_id=other).values == {'kind': 'total', 'scheme_id': None}
    assert lane.read('explain.why_moved', 'Why did this fund fall?', page_fund=other).values == {'kind': 'fund', 'scheme_id': other}
    assert lane.read('explain.why_moved', 'Why did this fund fall?').ask == 'ask.which_fund'
    assert lane.read('explain.why_moved', 'IT sector ka asar hua kya?', page_fund=other).values == {'kind': 'sector', 'sector': 'it_tech', 'scheme_id': other}
    assert lane.read('explain.why_moved', 'Did my SIP go through?', page_fund=other).values == {'kind': 'sip', 'scheme_id': other}
    assert lane.read('explain.why_moved', 'Why did it fall yesterday?', page_fund=other).values == {'kind': 'fund', 'scheme_id': other}


@pytest.mark.parametrize('text,yes', [('Infosys', True), ('large cap', True), ('What is my total?', False), ('show my SIPs', False), ('my returns', False), ('एनएवी', True)])
def test_a_short_reply_completes_the_question(text, yes):
    assert completes(text) is yes


def test_every_value_is_accepted_by_its_skill(lane):
    for key, text in (('explore.filter', 'low risk flexi cap funds'), ('explore.compare', 'Compare Zebra Flexi Cap and Quokka Bluechip'), ('explain.term', 'What is NAV?'),
                      ('explain.why_moved', 'Why did Zebra Technology fall?'), ('explore.holds_stock', 'Which funds hold Infosys?'), ('explain.app_help', 'Open the Vault')):
        ENTRIES[key].inputs.model_validate(lane.read(key, text).values)


def test_a_fund_we_do_not_know_is_not_the_fund_on_the_page(lane):
    page = lane.ids['Zebra Flexi Cap']
    assert lane.read('explore.similar', 'funds similar to zeta midway', page_fund=page).ask == 'ask.which_fund'
    assert lane.read('explore.similar', 'funds similar to this one', page_fund=page).values
    assert lane.read('explore.similar', 'similar funds', page_fund=page).values
    assert lane.read('explain.why_moved', 'Did my Zeta SIP go through?', page_fund=page).ask == 'ask.which_fund'


def test_whose_money_it_is_stays_out_of_the_name(lane):
    from sqlalchemy import select
    from app.models.user import HouseholdMember
    member = lane.ctx.db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == lane.ctx.user.id)).first()
    member.name = 'Bela Reliance'
    lane.ctx.db.flush()
    assert lane.read('records.vault', "Find Bela's PAN card in vault").values == {'text': 'PAN card'}
    assert lane.read('overlap.stock', "How much of Bela's money is in Infosys?").values == lane.read('overlap.stock', 'How much money is in Infosys?').values
    # The family name is a company here.
    assert 'reliance power' in str(lane.read('overlap.stock', 'How much money is in Reliance Power?').values)


@pytest.mark.parametrize('text', ['no', 'leave it', 'rehne do', 'thank you', 'No thanks.', 'नहीं', 'रहने दो'])
def test_letting_go_is_no_answer(text):
    from app.services.mira.asked_inputs import completes
    assert not completes(text) and completes('Nova Flexi Cap')
