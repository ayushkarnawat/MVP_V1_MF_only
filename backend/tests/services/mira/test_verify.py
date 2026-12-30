from dataclasses import replace
from decimal import Decimal

from app.services.mira.schemas import FigureBlock, QuoteBlock, SentenceBlock
from app.services.mira.skills.base import Figure, SkillResult


def result():
    return SkillResult((Figure('total', Decimal('100'), 'inr', 'your family', '1Y', None),),
                       {}, (), 'portfolio.total_value', {}, 'home-wealth')


def test_wrong_owner_is_caught():
    from app.services.mira.verify import verify
    block = FigureBlock(type='figure', plain='₹100', value='₹100', tone='plain', caption='Papa · 1Y')
    assert 'owner' in [p.code for p in verify([block], [result()])]


def test_wrong_period_and_wrong_unit_are_caught():
    from app.services.mira.verify import verify
    period = FigureBlock(type='figure', plain='₹100', value='₹100', tone='plain', caption='your family · 1M')
    unit = FigureBlock(type='figure', plain='100.0%', value='100.0%', tone='plain', caption='your family · 1Y')
    assert 'period' in [p.code for p in verify([period], [result()])]
    assert 'unit' in [p.code for p in verify([unit], [result()])]


def test_invented_amount_is_caught_and_a_quote_is_not_a_claim():
    from app.services.mira.verify import verify
    sentence = SentenceBlock(type='sentence', plain='₹999', text='Your total is **₹999**.')
    quote = QuoteBlock(type='quote', kind='note', plain='₹999', text='₹999', small='Note')
    assert 'value' in [p.code for p in verify([sentence], [result()])]
    assert 'value' in [p.code for p in verify([quote], [result()])]


def test_composed_blocks_verify_in_both_languages():
    from types import SimpleNamespace
    from app.services.mira.compose import compose
    from app.services.mira.verify import verify
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    for language in ['en', 'hi']:
        blocks = compose(SimpleNamespace(language=language),
                         Understood('pattern', 'portfolio.total_value', Slots(), language=language), [result()])
        assert verify(blocks, [result()]) == []
