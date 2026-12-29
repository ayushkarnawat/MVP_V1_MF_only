import pytest

# Independent examples for every fixed packet key, including packs not merged yet.
EXAMPLES = [
 ('portfolio.total_value', 'my portfolio worth', 'mera total kitna hai'),
 ('portfolio.change_explained', 'why did my portfolio value change', 'fund value kyun badli'),
 ('portfolio.returns', 'my portfolio returns', 'mere portfolio ka return'),
 ('portfolio.allocation', 'my asset allocation', 'mera paisa kahan banta hai'),
 ('portfolio.holdings', 'list my holdings', 'mere saare funds dikhao'),
 ('portfolio.movers', 'which fund moved most', 'sabse zyada kaunsa fund badla'),
 ('portfolio.money_in_out', 'money in and out', 'kitna paisa aaya aur gaya'),
 ('portfolio.benchmark_gap', 'portfolio against benchmark', 'benchmark se kitna antar'),
 ('fund.facts', 'fund basic facts', 'fund ki jankari'),
 ('fund.returns', 'fund historical returns', 'fund ka purana return'),
 ('fund.risk', 'fund risk and drawdown', 'fund ka jokhim'),
 ('fund.holds', 'what does this fund hold', 'fund ke andar kya hai'),
 ('fund.manager', 'who manages this fund', 'fund ka manager kaun'),
 ('fund.costs', 'fund annual costs', 'fund ka salana kharcha'),
 ('fund.changes', 'what changed inside this fund', 'fund ke andar kya badla'),
 ('sips.list', 'my running SIPs', 'mera SIP kitna hai'),
 ('sips.missed', 'missed SIP instalments', 'meri SIP chhoot gayi'),
 ('sips.history', 'SIP payment history', 'SIP ka purana hisab'),
 ('sips.find_transaction', 'find a transaction', 'ek len den dhundo'),
 ('sips.payouts', 'my dividend payouts', 'mera dividend kitna aaya'),
 ('overlap.two_funds', 'overlap between two funds', 'do funds mein overlap'),
 ('overlap.all_funds', 'overlap across all funds', 'sab funds mein overlap'),
 ('overlap.sector', 'my sector exposure', 'sector mein mera hissa'),
 ('overlap.stock', 'my stock exposure', 'share mein mera hissa'),
 ('costs.regular_vs_direct', 'regular versus direct cost', 'regular aur direct ka antar'),
 ('costs.expense', 'my total expense ratio cost', 'mera kul expense kharcha'),
 ('costs.exit_load_today', 'exit load if I sell today', 'aaj bechu toh exit load'),
 ('tax.gains_this_year', 'capital gains this financial year', 'is saal ka capital gain'),
 ('tax.allowance_left', 'tax allowance left', 'tax ki chhoot kitni bachi'),
 ('tax.lots', 'show my tax lots', 'mere tax lots dikhao'),
 ('tax.turning_long_term', 'when units turn long term', 'units kab long term hongi'),
 ('tax.sale_what_if', 'tax if I sell', 'bechu toh tax kitna'),
 ('tax.report', 'download tax report', 'tax report nikalo'),
 ('explore.find', 'find a mutual fund', 'ek mutual fund dhundo'),
 ('explore.filter', 'filter funds by category', 'category se funds chhanto'),
 ('explore.compare', 'compare these funds', 'in funds ki tulna'),
 ('explore.similar', 'funds similar to this', 'iske jaise funds'),
 ('explore.category', 'explain this fund category', 'fund category samjhao'),
 ('explore.holds_stock', 'which funds hold this stock', 'ye share kaunse fund mein hai'),
 ('assets.gold', 'my gold value', 'mere sone ki kimat'),
 ('assets.property', 'my property value', 'meri property ki kimat'),
 ('assets.debt', 'my debt holdings', 'meri debt holdings'),
 ('assets.maturity', 'upcoming maturities', 'kab maturity hogi'),
 ('assets.missing', 'assets missing from total', 'total mein kya nahi gina'),
 ('records.folio_health', 'folio health checks', 'folio ki galtiyan'),
 ('records.freshness', 'how fresh are my statements', 'statement kitna purana hai'),
 ('records.journal', 'read my journal', 'meri diary padho'),
 ('records.vault', 'find my vault document', 'vault ka kagaz dhundo'),
 ('records.family', 'list my family members', 'mere parivar ke log'),
 ('explain.term', 'what does XIRR mean', 'XIRR ka matlab'),
 ('explain.how_calculated', 'how was this calculated', 'ye hisab kaise hua'),
 ('explain.app_help', 'how do I use this app', 'app kaise chalaye'),
 ('explain.why_moved', 'why did this fund price move', 'fund ka daam kyun badla'),
]


@pytest.mark.parametrize('key,en,hi', EXAMPLES)
def test_200_patterns_each_with_an_example_that_matches_only_it(key, en, hi):
    from app.services.mira.patterns import matching_keys, match_pattern
    for text in [en, 'Please show ' + en, hi, 'batao ' + hi]:
        assert matching_keys(text) == [key]
        assert match_pattern(text) == key


def test_ambiguous_patterns_do_not_choose_one():
    from app.services.mira.patterns import match_pattern
    assert match_pattern('my gold value and my property value') is None


def test_registered_skill_examples_match_their_own_key():
    from app.services.mira.patterns import match_pattern
    from app.services.mira.registry import all_skills
    for skill in all_skills():
        for language, text in skill.examples:
            assert match_pattern(text) == skill.key, (skill.key, language, text)
