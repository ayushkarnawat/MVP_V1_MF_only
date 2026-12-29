"""Render approved sentences without loading consent drafts or receipt labels."""
from dataclasses import dataclass
from hashlib import sha256
from importlib import import_module
from pkgutil import iter_modules

from app.services.mira.schemas import Lang


def sentences() -> dict[str, dict[str, tuple[str, ...]]]:
    texts = {}
    for module in sorted(iter_modules(__path__), key=lambda entry: entry.name):
        if module.name in ('working', 'consent'):
            continue
        rows = import_module(f'{__name__}.{module.name}').TEXTS
        if texts.keys() & rows.keys():
            raise ValueError('Duplicate sentence key')
        texts.update(rows)
    return texts


@dataclass(frozen=True)
class PersonWords:
    name: str
    language: Lang

    def __format__(self, form: str) -> str:
        if self.language == 'en':
            if form not in ('', 's', 'S'):
                raise ValueError('Unknown person form')
            value = self.name if not form else 'your' if self.name.casefold() == 'you' else self.name + "'s"
            return value[:1].upper() + value[1:] if form == 'S' else value
        suffix = {'': '', 'ka': 'का', 'ke': 'के', 'ki': 'की', 'ko': 'को'}
        if form not in suffix:
            raise ValueError('Unknown person form')
        if self.name.casefold() in ('you', 'आप'):
            return {'': 'आप', 'ka': 'आपका', 'ke': 'आपके', 'ki': 'आपकी', 'ko': 'आपको'}[form]
        if self.name.casefold() in ('your family', 'आपका परिवार'):
            return 'आपका परिवार' if not form else 'आपके परिवार ' + suffix[form]
        return self.name + (' ' + suffix[form] if form else '')


def say(key: str, language: Lang, **figures) -> str:
    turn_id = figures.pop('turn_id', '')
    versions = sentences()[key][language]
    index = int.from_bytes(sha256(str(turn_id).encode()).digest()[:4], 'big') % len(versions) if turn_id else 0
    if 'who' in figures:
        figures['who'] = PersonWords(str(figures['who']), language)
    return versions[index].format(**figures)
