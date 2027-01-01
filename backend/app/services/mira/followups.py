from dataclasses import replace
from calendar import monthrange
from datetime import date, timedelta
import re

from app.services.mira.registry import Skill
from app.services.mira.resolve import Facts, Period, Slots


def period_for(entry: Skill, period: Period, today: date) -> str | None:
    field = entry.inputs.model_json_schema().get('properties', {}).get('period')
    if not field:
        return None
    forms = field.get('anyOf', [field])
    codes = next((f['enum'] for f in forms if 'enum' in f), None)
    if codes:
        if abs((period.end - today).days) > 2:
            return None
        length = (period.end - period.start).days
        for code in codes:
            match = re.fullmatch(r'(\d+)([DWMY])', code)
            if not match:
                continue
            count, unit = int(match[1]), match[2]
            if unit in ('D', 'W'):
                start = today - timedelta(days=count * (7 if unit == 'W' else 1))
            else:
                year, month = divmod(today.year * 12 + today.month - 1 - count * (12 if unit == 'Y' else 1), 12)
                start = date(year, month + 1, min(today.day, monthrange(year, month + 1)[1]))
            if abs(length - (today - start).days) <= 2:
                return code
        return None
    pattern = next((f.get('pattern') for f in forms if f.get('pattern')), '')
    if '(0[1-9]|1[0-2])' in pattern:
        end = period.start.replace(day=monthrange(period.start.year, period.start.month)[1])
        if period.start.day == 1 and period.end == min(end, today):
            return period.start.strftime('%Y-%m')
    elif pattern:
        start = period.start
        end = date(start.year + 1, 3, 31)
        if start.month == 4 and start.day == 1 and period.end in (end, min(end, today)):
            return f'{start.year}-{str(start.year + 1)[2:]}'
    return None


def carry_over(slots: Slots, facts: Facts) -> Slots:
    changes = {}
    amounts = {amount.value for amount in facts.amounts}
    if amounts:
        changes['amount'] = next(iter(amounts)) if len(amounts) == 1 else None
    if len(facts.periods) == 1:
        changes['period'] = facts.periods[0]
    if len(facts.people) == 1:
        changes['member_id'] = facts.people[0].member_id
    if facts.fund and facts.fund.kind == 'one':
        changes['fund_id'] = facts.fund.options[0].key
    return replace(slots, **changes)
