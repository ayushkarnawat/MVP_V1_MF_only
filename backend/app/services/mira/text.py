"""One spelling for matching: people write ज़/ज, फाँसी/फांसी and ँ/ं as they like."""
import unicodedata


def fold(text: str) -> str:
    """Same length is not kept, so use this only to match, never to cut a text."""
    parts = unicodedata.normalize('NFKD', text.replace('’', "'"))
    return ' '.join(unicodedata.normalize('NFC', parts.replace('\u093c', '').replace('\u0901', '\u0902')).split())
