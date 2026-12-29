"""Finished text for amounts, shares and dates. The only place Mira turns a figure into words."""
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

MONTHS = {
    'en': ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
           'September', 'October', 'November', 'December'),
    'hi': ('जनवरी', 'फ़रवरी', 'मार्च', 'अप्रैल', 'मई', 'जून', 'जुलाई', 'अगस्त',
           'सितंबर', 'अक्टूबर', 'नवंबर', 'दिसंबर'),
}


def _grouped(whole: str) -> str:
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ','.join([*parts, tail])


def rupees(value: Decimal | str) -> str:
    """₹1,42,000 and −₹86,400.50. Paise only when there are any."""
    amount = Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    whole, paise = str(abs(amount)).split('.')
    return ('−' if amount < 0 else '') + '₹' + _grouped(whole) + (f'.{paise}' if paise != '00' else '')


def percent(value: Decimal | str) -> str:
    """14.2%. The value is already a percentage, not a fraction."""
    share = Decimal(value).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
    return ('−' if share < 0 else '') + f'{abs(share)}%'


def day(value: date, language: str, *, year: bool = True) -> str:
    text = f'{value.day} {MONTHS[language][value.month - 1]}'
    return f'{text} {value.year}' if year else text


def show(value, unit: str, language: str) -> str:
    if isinstance(value, date):
        return day(value, language)
    if unit == 'date':
        return day(date.fromisoformat(value), language)
    return rupees(value) if unit == 'inr' else percent(value) if unit == 'pct' else str(value)
