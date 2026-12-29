from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest


@pytest.mark.parametrize('text,value', [
    ('1.42 lakh', '142000'), ('2 lakh', '200000'), ('₹१,००,०००', '100000'),
    ('1.5 cr', '15000000'), ('10k', '10000'), ('₹2,00,000', '200000'),
    ('dedh lakh', '150000'), ('pachas hazaar', '50000'),
])
def test_amounts(text, value):
    from app.services.mira.resolve import read_amounts
    assert read_amounts(text)[0].value == Decimal(value)


def test_pichhle_saal_says_which_year():
    from app.services.mira.resolve import read_periods
    period = read_periods('pichhle saal', date(2026, 12, 29))[0]
    assert (period.start, period.end, period.label) == (date(2025, 4, 1), date(2026, 3, 31), 'FY 2025-26')


def test_typed_name_of_unseen_relative_reads_as_not_found():
    from app.services.mira.resolve import read_people
    from app.services.mira.errors import MiraError
    members = [SimpleNamespace(id=uuid4(), name='Nila', relationship='self')]
    messages = []
    for text in ["Papa's portfolio", "Unknown's portfolio"]:
        with pytest.raises(MiraError) as error:
            read_people(text, members, {})
        messages.append((error.value.code, error.value.message))
    assert messages == [('not_found', "I couldn't find that.")] * 2


def test_memories_cannot_resolve_an_unseen_person():
    from app.services.mira.resolve import read_people
    from app.services.mira.errors import MiraError
    with pytest.raises(MiraError, match='not_found'):
        read_people('papa', [], {'papa': uuid4()})


def fund(name):
    return SimpleNamespace(id=uuid4(), name=name)


def test_two_close_funds_always_ask(monkeypatch):
    import app.services.mira.resolve as resolve
    funds = [fund('Dawn Equity Direct Growth'), fund('Dawn Equity Regular Growth')]
    monkeypatch.setattr(resolve, '_held_funds', lambda db, user: funds)
    result = resolve.find_funds(None, SimpleNamespace(id=uuid4()), 'Dawn Equity')
    assert result.kind == 'choose' and len(result.options) == 2


def test_held_funds_first(monkeypatch):
    import app.services.mira.resolve as resolve
    held = fund('Dawn Equity Direct Growth')
    monkeypatch.setattr(resolve, '_held_funds', lambda db, user: [held])
    def no_search(*args, **kwargs):
        pytest.fail('held match must be resolved before market search')
    monkeypatch.setattr(resolve, 'search_funds', no_search)
    assert resolve.find_funds(None, SimpleNamespace(id=uuid4()), 'Dawn Equity Direct Growth').options[0].key == str(held.id)


def test_regular_and_direct_differ(monkeypatch):
    import app.services.mira.resolve as resolve
    direct, regular = fund('Dawn Equity Direct Growth'), fund('Dawn Equity Regular Growth')
    monkeypatch.setattr(resolve, '_held_funds', lambda db, user: [direct, regular])
    result = resolve.find_funds(None, SimpleNamespace(id=uuid4()), 'Dawn Equity Regular Growth')
    assert result.kind == 'one' and result.options[0].key == str(regular.id)


def test_market_search_is_local_and_preserves_plan_choices(monkeypatch):
    import app.services.mira.resolve as resolve
    user = SimpleNamespace(id=uuid4())
    monkeypatch.setattr(resolve, '_held_funds', lambda db, user: [])
    def search(db, user_id, q, limit):
        assert user_id == user.id and q == 'Dawn Equity' and limit == 8
        return SimpleNamespace(your_funds=[], all_funds=[SimpleNamespace(scheme_id='f1', name='Dawn Equity')])
    monkeypatch.setattr(resolve, 'search_funds', search)
    assert resolve.find_funds(None, user, 'Dawn Equity').kind == 'one'


@pytest.mark.parametrize('text', ['₹1,2', '₹1,234,56', '₹1,00000'])
def test_malformed_grouping_is_not_guessed(text):
    from app.services.mira.resolve import read_amounts
    assert read_amounts(text) == []


def test_negative_amount_keeps_its_sign():
    from app.services.mira.resolve import read_amounts
    assert read_amounts('-₹2 lakh')[0].value == Decimal('-200000')


def test_explicit_financial_year_and_calendar_date_range():
    from app.services.mira.resolve import read_periods
    period = read_periods('FY 2024-25', date(2026, 12, 29))[0]
    assert (period.start, period.end) == (date(2024, 4, 1), date(2025, 3, 31))
    period = read_periods('2025-01-01 to 2025-12-31', date(2026, 12, 29))[0]
    assert (period.start, period.end) == (date(2025, 1, 1), date(2025, 12, 31))


def test_parent_relationship_does_not_guess_father_or_mother():
    from app.models.enums import Relationship
    from app.services.mira.resolve import read_people
    from app.services.mira.errors import MiraError
    parent = SimpleNamespace(id=uuid4(), name='Nila', relationship=Relationship.PARENT)
    with pytest.raises(MiraError, match='not_found'):
        read_people('papa', [parent], {})


def test_typed_unknown_name_in_hindi_uses_not_found():
    from app.services.mira.resolve import read_people
    from app.services.mira.errors import MiraError
    with pytest.raises(MiraError, match='not_found'):
        read_people('Nalin ka portfolio', [], {})
