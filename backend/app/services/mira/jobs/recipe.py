"""Jobs are discovered from recipe modules, like the skill packages."""
from collections.abc import Callable
from dataclasses import dataclass, field
from importlib import import_module
from pathlib import Path
from pkgutil import iter_modules
from types import ModuleType
from typing import Protocol

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.mira.schemas import Block, Field, Lang, Need, Paper, Row


@dataclass
class Upload:
    name: str
    data: bytes
    mime: str = 'application/pdf'


@dataclass
class Source:
    kind: str
    files: list[Upload] = field(default_factory=list)
    text: str = ''
    rows: list[dict] = field(default_factory=list)


Draft = dict


@dataclass
class Preview:
    draft: Draft
    fingerprint: str
    person: str | None = None
    steps: list[Row] = field(default_factory=list)
    fields: list[Field] = field(default_factory=list)
    papers: list[Paper] = field(default_factory=list)
    blocks: list[Block] = field(default_factory=list)
    needs: Need | None = None


@dataclass
class StepDone:
    target_kind: str
    target_id: str
    before: dict | None


@dataclass
class Context:
    db: Session
    user: User
    language: Lang
    finish: Callable[[Session, list[StepDone]], None] | None = None
    after_commit: list[Callable[[], None]] = field(default_factory=list)
    after_rollback: list[Callable[[], None]] = field(default_factory=list)
    toast: str | None = None
    undo_targets: set[str] = field(default_factory=set)
    evidence: object | None = None       # where a consent was given from; only the change route has it
    tasks: object | None = None          # the route's BackgroundTasks: slow follow-ups run after the answer


class Recipe(Protocol):
    kind: str

    def read(self, ctx: Context, source: Source) -> Draft: ...
    def preview(self, ctx: Context, draft: Draft) -> Preview: ...
    def do(self, ctx: Context, preview: Preview) -> list[StepDone]: ...
    def undo(self, ctx: Context, step: StepDone) -> None: ...


def all_recipes() -> tuple[Recipe, ...]:
    recipes = []
    for module in sorted(iter_modules([str(Path(__file__).parent)]), key=lambda m: m.name):
        candidate = getattr(import_module(f'{__package__}.{module.name}'), 'recipe', None)
        if candidate is not None and not isinstance(candidate, ModuleType):
            if candidate.kind in {'buy', 'sell', 'pay', 'send'} or not callable(getattr(candidate, 'undo', None)):
                raise ValueError('Invalid job recipe')
            if any(r.kind == candidate.kind for r in recipes):
                raise ValueError('Duplicate job recipe')
            recipes.append(candidate)
    return tuple(recipes)


def for_kind(kind: str) -> Recipe:
    from app.services.mira.errors import MiraError
    for candidate in all_recipes():
        if candidate.kind == kind:
            return candidate
    raise MiraError('not_found')
