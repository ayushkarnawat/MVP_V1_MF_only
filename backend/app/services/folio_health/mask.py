def mask_folio(folio_number: str) -> str:
    return '••••' + folio_number[-4:]


def mask_email(value: str) -> str:
    if '@' not in value:
        return '••••'
    local, domain = value.rsplit('@', 1)
    return (local[:1] if local else '') + '••••@' + domain


def mask_mobile(value: str) -> str:
    digits = ''.join(c for c in value if c.isdigit())
    if len(digits) < 10:
        return '••••'
    country = '+' + digits[:-10] + ' ' if len(digits) > 10 else ''
    return country + digits[-10:-8] + '•••••' + digits[-3:]
