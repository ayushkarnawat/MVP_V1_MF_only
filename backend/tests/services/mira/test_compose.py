from dataclasses import replace
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.services.mira.skills.base import Figure, SkillResult


def sample():
    return SkillResult((Figure('total', Decimal('4755900'), 'inr', 'your family', None, date(2026, 12, 29)),),
                       {}, (), 'portfolio.total_value', {}, 'home-wealth')


def test_every_result_key_of_every_skill_has_a_sentence():
    from app.services.mira.registry import all_skills
    from app.services.mira.templates import sentences
    from app.services.mira.compose import result_sentence_keys
    for skill in all_skills():
        keys = result_sentence_keys(skill.key)
        assert keys and all(key in sentences() for key in keys), skill.key


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_first_version_of_each_block_has_plain_text(language):
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    ctx = SimpleNamespace(language=language, turn_id='turn-1')
    blocks = compose(ctx, Understood('pattern', 'portfolio.total_value', Slots(), language=language), [sample()])
    assert blocks and all(block.plain for block in blocks)
    assert any(block.type == 'sentence' and '₹47,55,900' in block.text for block in blocks)
    assert any(block.type == 'figure' and block.value == '₹47,55,900' for block in blocks)


def test_missing_is_not_zero_and_warnings_survive():
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    result = replace(sample(), figures=(), missing=('There are not two days of prices to compare yet.',))
    blocks = compose(SimpleNamespace(language='en'), Understood('pattern', result.formula, Slots()), [result])
    assert not any(block.type == 'figure' for block in blocks)
    assert any(result.missing[0] in block.plain for block in blocks)


def test_figure_percent_is_already_out_of_a_hundred():
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    figures = (Figure('lifetime_xirr', Decimal('14.2'), 'pct', 'you', None, None),
               Figure('since', date(2020, 1, 1), 'date', 'you', None, None))
    result = replace(sample(), formula='portfolio.returns', figures=figures)
    blocks = compose(SimpleNamespace(language='en'), Understood('pattern', result.formula, Slots()), [result])
    assert any(b.type == 'figure' and b.value == '14.2%' for b in blocks)
    assert all('1420' not in b.plain for b in blocks)


def test_missing_sentence_records_degraded_without_private_data(monkeypatch):
    import app.services.mira.compose as module
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    calls = []
    monkeypatch.setattr(module, 'record_degraded', lambda *args: calls.append(args))
    result = replace(sample(), formula='future.skill')
    blocks = module.compose(SimpleNamespace(language='en'), Understood('pattern', result.formula, Slots()), [result])
    assert blocks and calls == [('mira', 'sentence_missing', 'compose', 'Approved sentence unavailable')]


def test_one_persons_figures_never_get_the_family_owner():
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    result = replace(sample(), figures=(replace(sample().figures[0], owner='Nalin'),))
    blocks = compose(SimpleNamespace(language='en', member_label='your family'),
                     Understood('pattern', result.formula, Slots()), [result])
    assert any('Nalin' in block.plain for block in blocks)
    assert all('family' not in block.plain for block in blocks)


def test_a_quote_is_shown_letter_for_letter_and_never_kept():
    from app.services.mira.compose import compose
    from app.services.mira.receipts import _stored
    from app.services.mira.resolve import Slots
    from app.services.mira.skills.base import Quote
    from app.services.mira.understand import Understood
    from app.services.mira.verify import verify
    note = Quote('note', 'Panicked at 14.2%. Waited 7 months.', 'Journal, Jan 2025', '/journal')
    result = replace(sample(), quotes=(note,))
    ctx = SimpleNamespace(language='en', turn_id='turn-1')
    blocks = compose(ctx, Understood('pattern', 'portfolio.total_value', Slots(), language='en'), [result])
    quote = next(block for block in blocks if block.type == 'quote')
    assert (quote.text, quote.small, quote.href) == (note.text, note.small, note.href)
    assert verify(blocks, [result]) == []
    quote.text = quote.plain = 'Panicked at 41.2%. Waited 7 months.'
    assert 'text' in [problem.code for problem in verify(blocks, [result])]
    # What a receipt stores: figures and rows. A quote is in neither.
    assert 'Panicked' not in str([_stored(figure) for figure in result.figures]) + str(result.rows)


def test_a_table_never_shows_an_internal_id_and_names_its_columns():
    from app.services.mira.compose import _table
    def fig(key, value, unit, owner='Asha'):
        return Figure(key, value, unit, owner, None, None)
    rows = ({'scheme_id': fig('scheme_id', '762e743a', 'text'), 'name': fig('name', 'Dawn Fund', 'text'),
             'ret_3y': fig('ret_3y', Decimal('12.5'), 'pct'), 'ter': fig('ter', Decimal('0.8'), 'pct'),
             'nav': fig('nav', Decimal('10'), 'inr')},
            {'scheme_id': fig('scheme_id', '862e743a', 'text'), 'name': fig('name', 'New Fund', 'text')})
    block = _table('explore.find', rows, 'en')
    assert block.head == ['Name', 'Return a year, 3 years', 'Expense ratio']
    assert block.rows[0].cells == ['12.5%', '0.8%'] and block.rows[1].cells == ['—', '—']
    assert '762e743a' not in block.model_dump_json()
    folio = ({'folio_id': fig('folio_id', '3e532220', 'text'), 'name': fig('name', 'Dawn Fund', 'text'),
              'detail': fig('detail', 'Nominee missing', 'text')},
             {'folio_id': fig('folio_id', '4e532220', 'text', 'Rohan'), 'name': fig('name', 'Dawn Fund', 'text', 'Rohan'),
              'detail': fig('detail', 'Nominee missing', 'text', 'Rohan')})
    lines = _table('records.folio_health', folio, 'en')
    assert lines.style == 'lines' and [r.label for r in lines.rows] == ['Dawn Fund · Asha', 'Dawn Fund · Rohan']
    assert lines.rows[0].value == 'Nominee missing'

