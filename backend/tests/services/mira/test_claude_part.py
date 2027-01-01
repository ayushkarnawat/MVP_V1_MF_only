"""Order check: a picture that is no order goes on to the holdings check."""
import random

import pytest

from app.services.mira.numbers import counts_to_digits
from app.services.mira.order_check import is_order


def test_holdings_screens_are_no_orders():
    from tests.mira_checks.d_cases import generate_50_screens
    wrong = [n for n, screen in enumerate(generate_50_screens(random.Random(20261231)))
             if is_order([line['text'] for line in screen.lines])]
    assert wrong == []


@pytest.mark.parametrize('lines', [
    ['Redeem', 'Nova Flexi Cap Fund', '₹50,000'], ['Start SIP', 'Nova Flexi Cap Fund', '₹5,000 every month'],
    ['Nova Flexi Cap Fund', 'Order amount ₹50,000', 'Confirm'], ['रिडीम', 'नोवा फंड', '₹50,000'],
    ['Invest now', 'Nova Flexi Cap Fund', 'Amount ₹10,000'], ['Pay using UPI', 'name@bank', '₹500'],
    ['Nova Flexi Cap Fund', 'Units to redeem 120', 'Sell units']])
def test_orders_stay_orders(lines):
    assert is_order(lines)


@pytest.mark.parametrize('lines', [
    ['My investments', 'Nova Flexi Cap Fund', 'Invested ₹50,000', 'Current value ₹60,000'],
    ['Portfolio', 'Nova Flexi Cap Fund SIP', '120.5', '₹60,000', 'Orbit Debt Fund', '20', '₹10,000'],
    ['A photo of a cat'], []])
def test_other_pictures_are_no_orders(lines):
    assert not is_order(lines)


@pytest.mark.parametrize('text,read', [('last teen mahino mein', 'last 3 mahino mein'), ('pichhle do hafton', 'pichhle 2 hafton'),
                                       ('पिछले तीन महीनों में', 'पिछले 3 महीनों में'), ('दो हफ्तों', '2 हफ्तों')])
def test_counts_in_words_before_plural_hindi(text, read):
    assert counts_to_digits(text) == read
