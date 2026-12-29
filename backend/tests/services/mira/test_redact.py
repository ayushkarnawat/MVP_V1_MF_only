import pytest


@pytest.mark.parametrize('text', ['ABCDE1234F', '1234 5678 9012', '9876543210',
    '+91 98765 43210', 'nila@example.invalid', 'folio 123456/78', 'फ़ोलियो 12345678'])
def test_pan_never_leaves_redact(text):
    from app.services.mira.redact import redact
    cleaned = redact(text)
    assert '[removed]' in cleaned and not any(char.isdigit() for char in cleaned)


def test_redact_preserves_amounts():
    from app.services.mira.redact import redact
    assert redact('₹2,00,000 and 1.42 lakh') == '₹2,00,000 and 1.42 lakh'
