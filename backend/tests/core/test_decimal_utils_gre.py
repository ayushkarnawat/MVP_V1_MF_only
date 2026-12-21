from decimal import Decimal

import pytest

from app.core import decimal_utils


@pytest.mark.parametrize("helper,places", [
    ("quantize_grams", "GRAMS_PLACES"), ("quantize_area", "AREA_PLACES"),
])
@pytest.mark.parametrize("value,expected", [
    ("1.23445", "1.2345"), ("-1.23445", "-1.2345"),
    ("0.00004", "0.0000"), ("123456789.12344", "123456789.1234"),
])
def test_grams_and_area_helpers_round_half_up(helper, places, value, expected):
    assert getattr(decimal_utils, places) == Decimal("0.0001")
    result = getattr(decimal_utils, helper)(Decimal(value))
    assert isinstance(result, Decimal)
    assert str(result) == expected
