"""Select approved sentences and bind existing facts. Never calculate a figure."""
from collections.abc import Callable

from app.services.mira.money_text import day
from app.services.mira.skills.base import Figure, SkillResult

Slots = dict[str, Figure | str]
Sentences = list[tuple[str, Slots]]


def _facts(result: SkillResult) -> dict[str, Figure]:
    rows = [row for group in result.rows.values() for row in group]
    return {**(dict(rows[0]) if rows else {}),
            **{f.key: f for row in rows[:1] for f in row.values()},
            **{f.key: f for f in result.figures}}


def _bind(result, who, key, **aliases) -> Sentences:
    facts = _facts(result)
    slots: Slots = {'who': who}
    for slot, source in aliases.items():
        if source not in facts:
            return []
        slots[slot] = facts[source]
    return [(key, slots)]


def total_value(r, language, who):
    return _bind(r, who, r.formula, total='total')


def change_explained(r, language, who):
    facts = _facts(r)
    if 'total_change' not in facts:
        return []
    value = facts['total_change'].value
    case = 'up' if value > 0 else 'down' if value < 0 else 'flat'
    return _bind(r, who, r.formula + '.' + case, change='change_magnitude' if 'change_magnitude' in facts else 'total_change',
                 new_money='new_money', market='market', since='since')


def portfolio_returns(r, language, who):
    return _bind(r, who, r.formula, xirr='lifetime_xirr', since='since')


def allocation(r, language, who):
    return _bind(r, who, r.formula, largest='largest', share='share')


def holdings(r, language, who):
    return _bind(r, who, r.formula, count='fund_count', largest='largest')


def movers(r, language, who):
    return _bind(r, who, r.formula, fund='fund' if 'fund' in _facts(r) else 'name', change='mover_change', since='since')


def money_in_out(r, language, who):
    month = 'period' in _facts(r)
    return _bind(r, who, r.formula + ('.month' if month else ''), put_in='put_in', taken_out='taken_out',
                 **({'period': 'period'} if month else {'since': 'since'}))


def benchmark_gap(r, language, who):
    facts = _facts(r)
    if 'gap' not in facts:
        return []
    case = 'period_ahead' if facts['gap'].value >= 0 else 'period_behind'
    return _bind(r, who, r.formula + '.' + case, gap='gap_magnitude' if 'gap_magnitude' in facts else 'gap',
                 benchmark='benchmark', period='period')


def fund_facts(r, language, who):
    complete = {'started', 'size'} <= _facts(r).keys()
    return _bind(r, who, r.formula + ('' if complete else '.short'), fund='fund', category='category', house='house',
                 **({'started': 'started', 'size': 'size'} if complete else {}))


def fund_returns(r, language, who):
    facts = _facts(r)
    period = facts.get('return_pct')
    short = period and period.period in ('1M', '3M', '6M', 'short')
    index = {'benchmark', 'benchmark_return_pct'} <= facts.keys()
    case = 'short' if short else 'index' if index else 'alone'
    return _bind(r, who, r.formula + '.' + case, fund='fund', value='return_pct', period='period',
                 **({'benchmark': 'benchmark', 'benchmark_value': 'benchmark_return_pct'} if index and not short else {}))


def fund_risk(r, language, who):
    return _bind(r, who, r.formula + '.plain', fund='fund', fall='fall', period='period')


def fund_holds(r, language, who):
    facts = _facts(r)
    debt = 'kind' in facts and facts['kind'].value == 'debt'
    return _bind(r, who, r.formula + ('.bonds' if debt else ''), fund='fund', largest='largest', share='share',
                 **({} if debt else {'count': 'stock_count'}))


def fund_manager(r, language, who):
    since = 'since' in _facts(r)
    return _bind(r, who, r.formula + ('' if since else '.plain'), fund='fund', manager='manager',
                 **({'since': 'since'} if since else {}))


def fund_costs(r, language, who):
    held = {'annual_cost', 'holding_value'} <= _facts(r).keys()
    return _bind(r, who, r.formula + ('' if held else '.not_held'), fund='fund', expense='expense',
                 **({'value': 'holding_value', 'rupees': 'annual_cost'} if held else {}))


def fund_changes(r, language, who):
    facts = _facts(r)
    count = facts.get('change_count')
    if count is None:
        return []
    return _bind(r, who, r.formula + ('.none' if count.value == 0 else ''), fund='fund', since='since',
                 **({} if count.value == 0 else {'count': 'change_count'}))


def sip_list(r, language, who):
    return _bind(r, who, r.formula, count='sip_count', total='sip_monthly')


def sip_missed(r, language, who):
    period = 'period' in _facts(r)
    return _bind(r, who, r.formula + ('' if period else '.so_far'), count='missed_count',
                 **({'period': 'period'} if period else {}))


def sip_history(r, language, who):
    fund = 'fund' in _facts(r)
    return _bind(r, who, r.formula + ('.plain' if fund else '.all'), installments='installments', invested='sip_invested',
                 **({'fund': 'fund'} if fund else {}))


def transactions(r, language, who):
    return _bind(r, who, r.formula, count='transaction_count')


def payouts(r, language, who):
    period = 'period' in _facts(r)
    return _bind(r, who, r.formula + ('' if period else '.so_far'), total='payout_total',
                 **({'period': 'period'} if period else {}))


def two_funds(r, language, who):
    return _bind(r, who, r.formula, fund='fund', fund_b='fund_b', share='overlap_share')


def all_funds(r, language, who):
    one = 'fund_b' not in _facts(r)
    return _bind(r, who, 'overlap.one_fund' if one else r.formula, fund='fund' if 'fund' in _facts(r) else 'name',
                 share='overlap_share', **({} if one else {'fund_b': 'fund_b'}))


def sector(r, language, who):
    return _bind(r, who, r.formula, sector='name', amount='sector_amount', share='sector_share')


def stock(r, language, who):
    return _bind(r, who, r.formula, company='name', count='fund_count', amount='stock_amount', share='stock_share')


def regular_vs_direct(r, language, who):
    none = 'extra' not in _facts(r)
    main = _bind(r, who, r.formula + '.none') if none else _bind(r, who, r.formula, extra='extra')
    return main + [(r.formula + '.note', {})]


def expense(r, language, who):
    return _bind(r, who, r.formula, rupees='annual_cost', share='expense')


def exit_load(r, language, who):
    load = _facts(r).get('exit_load')
    if load is None:
        return []
    return _bind(r, who, r.formula + ('.none' if load.value == 0 else ''), fund='fund', amount='sale_value',
                 **({} if load.value == 0 else {'load': 'exit_load'}))


def gains(r, language, who):
    return _bind(r, who, r.formula, tax='estimated_tax', year='year')


def allowance(r, language, who):
    if 'members' in r.rows and len(r.rows['members']) > 1:
        return _bind(r, who, r.formula + '.family', year='year')
    return _bind(r, who, r.formula, left='allowance_left', limit='allowance_limit', year='year')


def lots(r, language, who):
    fund = 'fund' in _facts(r)
    return _bind(r, who, r.formula + ('' if fund else '.all'), count='lot_count', **({'fund': 'fund'} if fund else {}))


def turning(r, language, who):
    return _bind(r, who, r.formula, count='lot_count', date='until')


def sale(r, language, who):
    return _bind(r, who, r.formula, amount='sale_value', receive='receive', tax='tax', load='exit_load')


def report(r, language, who):
    return _bind(r, who, r.formula, year='year')


def second_you(r, language, who):
    facts = _facts(r)
    if 'difference' not in facts:
        return []
    value = facts['difference'].value
    case = 'ahead' if value > 0 else 'behind' if value < 0 else 'flat'
    # The words say which way it went, so the amount stands without its sign.
    return _bind(r, who, r.formula + '.' + case, **({} if case == 'flat' else {'difference': 'gap_magnitude'}))


def _more(r, count_fig: Figure) -> Sentences:
    shown = len(r.rows.get('funds', ()))
    if shown and count_fig.value > shown:
        return [('explore.more', {'shown': str(shown), 'count': count_fig})]
    return []


def explore_find(r, language, who):
    facts = _facts(r)
    if not r.rows.get('funds') or 'count' not in facts:
        return []
    return _bind(r, who, r.formula, count='count') + _more(r, facts['count'])


def explore_filter(r, language, who):
    out: Sentences = []
    if r.rows.get('filters'):
        out.append(('explore.filters_used', {}))
    facts = _facts(r)
    if r.rows.get('funds') and 'count' in facts:
        out.extend(_bind(r, who, r.formula, count='count'))
        out.extend(_more(r, facts['count']))
    return out


def explore_compare(r, language, who):
    funds = r.rows.get('funds', ())
    if not funds:
        return []
    names = ', '.join(row['name'].value for row in funds if 'name' in row)
    return [(r.formula, {'funds': names})] if names else []


def explore_similar(r, language, who):
    if not r.rows.get('funds'):
        return []
    return _bind(r, who, r.formula, count='count', fund='fund')


def explore_category(r, language, who):
    facts = _facts(r)
    if not r.rows.get('funds') or 'count' not in facts:
        return []
    return _bind(r, who, r.formula + '.plain', category='category', count='count') + _more(r, facts['count'])


def explore_holds_stock(r, language, who):
    facts = _facts(r)
    funds = r.rows.get('funds')
    if not funds or 'count' not in facts:
        return []
    out = _bind(r, who, r.formula, count='count', company='company', date='date') + _more(r, facts['count'])
    dates = {row['holdings_as_of'].value for row in funds if 'holdings_as_of' in row}
    if len(dates) > 1:
        newest = facts['date'] if 'date' in facts else day(max(dates), language)
        out.append(('explore.holds_stock.each_date', {'date': newest}))
    return out


def assets_gold(r, language, who):
    facts = _facts(r)
    total = facts.get('total')
    as_of = total.as_of if total and total.as_of else r.data_dates.get('gold')
    if total is None or as_of is None:
        return []
    return [(r.formula, {'who': who, 'value': total, 'date': day(as_of, language)})]


def assets_property(r, language, who):
    facts = _facts(r)
    if 'total' not in facts:
        return []
    if 'owed' not in facts:
        return _bind(r, who, r.formula + '.value', value='total')
    if facts['owed'].value == 0:
        return _bind(r, who, r.formula + '.no_loan', value='total')
    return _bind(r, who, r.formula, value='total', owed='owed')


def assets_debt(r, language, who):
    return _bind(r, who, r.formula, value='total', share='share')


def assets_maturity(r, language, who):
    rows = r.rows.get('maturities', ())
    if not rows:
        return []
    first = rows[0]
    if 'name' not in first or 'maturity_date' not in first:
        return []
    if 'current_value' in first:
        return [(r.formula, {'item': first['name'], 'date': first['maturity_date'], 'value': first['current_value']}),
                (r.formula + '.value_note', {})]
    return [(r.formula + '.no_value', {'item': first['name'], 'date': first['maturity_date']})]


def assets_missing(r, language, who):
    facts = _facts(r)
    count = facts.get('count')
    if count is None:
        return []
    if count.value == 0:
        return [(r.formula + '.none', {'who': who})]
    rows = r.rows.get('assets', ())
    if len(rows) == 1 and count.value == 1 and 'name' in rows[0]:
        field = ('cost' if language == 'en' else 'लागत') if 'missing_cost' in rows[0] else ('value' if language == 'en' else 'कीमत')
        return [(r.formula, {'item': rows[0]['name'], 'field': field})]
    return [(r.formula + '.many', {'count': count, 'who': who})]


def records_folio_health(r, language, who):
    facts = _facts(r)
    count = facts.get('count')
    if count is None:
        return []
    if count.value == 0:
        return [(r.formula + '.none', {'who': who})]
    return _bind(r, who, r.formula, count='count', gap='gap')


def records_freshness(r, language, who):
    facts = _facts(r)
    people = r.rows.get('people', ())
    if not people:
        return []
    if len(people) == 1:
        p = people[0]
        if 'statement_date' in p and 'price_date' in facts:
            return [(r.formula, {'who': p['name'].value, 'price_date': facts['price_date'], 'statement_date': p['statement_date']})]
        if 'statement_date' not in p:
            return [(r.formula + '.none', {'who': p['name'].value})]
    out: Sentences = [(r.formula + '.each', {})]
    for p in people:
        if 'statement_date' not in p:
            out.append((r.formula + '.none', {'who': p['name'].value}))
    return out


def records_journal(r, language, who):
    main = _bind(r, who, r.formula, date='date')
    return main + [(r.formula + '.check', {})] if main else []


def records_vault(r, language, who):
    main = _bind(r, who, r.formula, document='document', page='page')
    return main + [(r.formula + '.check', {})] if main else []


def records_family(r, language, who):
    people = r.rows.get('people', ())
    if not people:
        return []
    return [(r.formula + '.plain', {'count': str(len(people))})]


def explain_term(r, language, who):
    return [(r.formula, {})] if r.rows.get('sections') else []


def explain_how_calculated(r, language, who):
    return _bind(r, who, r.formula, figure='heading')


def explain_app_help(r, language, who):
    return [(r.formula, {})] if r.rows.get('links') else []


def why_moved(r, language, who):
    return [('explain.why_moved.checked', {'n': str(len(r.figures))})]


SLOTS: dict[str, Callable[[SkillResult, str, str], Sentences]] = {
    'portfolio.total_value': total_value, 'portfolio.change_explained': change_explained,
    'portfolio.returns': portfolio_returns, 'portfolio.allocation': allocation,
    'portfolio.holdings': holdings, 'portfolio.movers': movers, 'portfolio.money_in_out': money_in_out,
    'portfolio.second_you': second_you,
    'portfolio.benchmark_gap': benchmark_gap, 'fund.facts': fund_facts, 'fund.returns': fund_returns,
    'fund.risk': fund_risk, 'fund.holds': fund_holds, 'fund.manager': fund_manager,
    'fund.costs': fund_costs, 'fund.changes': fund_changes, 'sips.list': sip_list,
    'sips.missed': sip_missed, 'sips.history': sip_history, 'sips.find_transaction': transactions,
    'sips.payouts': payouts, 'overlap.two_funds': two_funds, 'overlap.all_funds': all_funds,
    'overlap.sector': sector, 'overlap.stock': stock, 'costs.regular_vs_direct': regular_vs_direct,
    'costs.expense': expense, 'costs.exit_load_today': exit_load, 'tax.gains_this_year': gains,
    'tax.allowance_left': allowance, 'tax.lots': lots, 'tax.turning_long_term': turning,
    'tax.sale_what_if': sale, 'tax.report': report,
    'explore.find': explore_find, 'explore.filter': explore_filter, 'explore.compare': explore_compare,
    'explore.similar': explore_similar, 'explore.category': explore_category, 'explore.holds_stock': explore_holds_stock,
    'assets.gold': assets_gold, 'assets.property': assets_property, 'assets.debt': assets_debt,
    'assets.maturity': assets_maturity, 'assets.missing': assets_missing,
    'records.folio_health': records_folio_health, 'records.freshness': records_freshness,
    'records.journal': records_journal, 'records.vault': records_vault, 'records.family': records_family,
    'explain.term': explain_term, 'explain.how_calculated': explain_how_calculated, 'explain.app_help': explain_app_help,
    'explain.why_moved': why_moved,
}
