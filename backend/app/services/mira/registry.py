from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import BaseModel

from app.services.mira.schemas import ConsentKey

if TYPE_CHECKING:
    from app.services.mira.skills.base import SkillContext, SkillResult


@dataclass(frozen=True)
class Skill:
    key: str
    pack: str
    version: int
    inputs: type[BaseModel]
    consent: ConsentKey
    card: str | None
    examples: tuple[tuple[str, str], ...]
    covers: str
    execute: Callable[['SkillContext', BaseModel], 'SkillResult']

    def model_description(self) -> dict:
        return {'key': self.key, 'pack': self.pack, 'version': self.version,
                'covers': self.covers, 'inputs': self.inputs.model_json_schema()}


_skills: dict[str, Skill] = {}


def skill(*, key: str, pack: str, version: int, inputs: type[BaseModel],
          consent: ConsentKey, card: str | None, examples: tuple[tuple[str, str], ...], covers: str):
    if not covers.strip() or {'user_id', 'account_id'} & inputs.model_fields.keys():
        raise ValueError('Invalid skill contract')

    def register(handler):
        if key in _skills:
            raise ValueError('Duplicate skill')
        _skills[key] = Skill(key, pack, version, inputs, consent, card, examples, covers, handler)
        return handler
    return register


def all_skills() -> tuple[Skill, ...]:
    from app.services.mira.skills import load_skills
    load_skills()
    return tuple(_skills[key] for key in sorted(_skills))
