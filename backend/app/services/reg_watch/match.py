import re

WORDS = re.compile(r'mutual fund|\bAMC|asset management|scheme|nominat|nominee|KYC|know your client|systematic|\bSIP|\bSWP|folio|registrar|\bRTA|investment advis|research analyst|advertis|stamp|risk-o-meter|net settlement|registered name|price data|past risk|PaRRVA|transmission|ease of doing invest|investor|gold|specialized investment|digital accessib|persons with disabilities', re.I)
NOT_WORDS = re.compile(r'\bREIT|InvIT|real estate investment trust|infrastructure investment trust|alternative investment fund|\bAIF|\bFPI|foreign portfolio|commodity|stock broker|clearing corp|depositor(?:y|ies) part|portfolio manager', re.I)
_TAX = re.compile(r'capital gain|mutual fund|securities transaction|section 112A|cost inflation|surcharge|stamp duty|Finance Act|gold bond', re.I)


def match_words(source: str, title: str) -> list[str]:
    if source == 'sebi_regulations':
        bracket = re.search(r'\(([^)]+)\)', title)
        return [(bracket[1] if bracket else title).lower()]
    if source != 'incometax_news' and NOT_WORDS.search(title):
        return []
    result = []
    for match in (_TAX if source == 'incometax_news' else WORDS).finditer(title):
        start, end = match.span()
        while start and (title[start - 1].isalnum() or title[start - 1] == '_'):
            start -= 1
        while end < len(title) and (title[end].isalnum() or title[end] == '_'):
            end += 1
        word = title[start:end].lower()
        if word not in result:
            result.append(word)
    return result
