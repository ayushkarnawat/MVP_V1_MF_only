from app.services.folio_health.mask import mask_email, mask_folio, mask_mobile


def test_mask_formats():
    assert mask_folio('12345678') == '••••5678'
    assert mask_folio('12') == '••••12'
    assert mask_email('rahul@gmail.com') == 'r••••@gmail.com'
    assert mask_email('broken') == '••••'
    assert mask_mobile('+919800000104') == '+91 98•••••104'
