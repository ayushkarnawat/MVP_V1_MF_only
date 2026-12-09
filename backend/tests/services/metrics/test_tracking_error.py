from decimal import Decimal as D, localcontext

from app.services.metrics.library import tracking_error


def test_tracking_error_library():
    with localcontext() as ctx:
        ctx.prec = 50
        assert tracking_error([D('.01'), D('.03'), D('.02')], [D(0)] * 3) == D('.01') * D(12).sqrt()
    assert tracking_error([D('.01')] * 3, [D(0)] * 3) == 0
    assert tracking_error([D('.01')], [D(0)]) is None
    assert tracking_error([D('.01'), D('.02')], [D(0)]) is None
