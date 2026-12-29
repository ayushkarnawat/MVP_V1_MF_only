from dataclasses import replace

from app.services.mira.resolve import Facts, Slots


def carry_over(slots: Slots, facts: Facts) -> Slots:
    changes = {}
    if len(facts.amounts) == 1:
        changes['amount'] = facts.amounts[0].value
    if len(facts.periods) == 1:
        changes['period'] = facts.periods[0]
    if len(facts.people) == 1:
        changes['member_id'] = facts.people[0].member_id
    if facts.fund and facts.fund.kind == 'one':
        changes['fund_id'] = facts.fund.options[0].key
    return replace(slots, **changes)
