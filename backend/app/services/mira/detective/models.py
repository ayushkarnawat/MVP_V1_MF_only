from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from app.services.mira.detective.checks import Verdict
from app.services.mira.skills.base import MemberIn

Fact = Decimal | str | date | int


class Subject(MemberIn):
    kind: Literal['fund', 'total', 'sector', 'sip'] = 'fund'
    scheme_id: UUID | None = None
    sector: str | None = None
    usual_date: date | None = None


@dataclass(frozen=True)
class Guess:
    text: str
    verdict: Verdict
    evidence: dict[str, Fact]


@dataclass(frozen=True)
class Correction:
    text: str
    old: str
    on: date
    evidence: dict[str, Fact]


@dataclass(frozen=True)
class Investigation:
    noticed: str
    guesses: tuple[Guess, ...]
    sure_pct: int
    open_points: tuple[str, ...]
    facts: dict[str, Fact]
    as_of: date | None
    news_as_of: date | None
    event_before: bool
    subject: Subject
    member_ids: tuple[UUID, ...]
    corrections: tuple[Correction, ...] = ()

    def storage(self) -> dict:
        """B3 may save this snapshot. Creating an investigation never saves it."""
        def plain(value):
            return value.isoformat() if isinstance(value, date) else str(value) if isinstance(value, Decimal) else value
        return dict(recipe=self.subject.kind,
            guesses_json=[dict(text=g.text, verdict=g.verdict, evidence={k: plain(v) for k, v in g.evidence.items()})
                          for g in self.guesses],
            checks_json=[dict(subject=self.subject.model_dump(mode='json'),
                              member_ids=[str(mid) for mid in self.member_ids],
                              since=plain(self.facts.get('since')),
                              as_of=self.as_of.isoformat() if self.as_of else None)],
            open_points=list(self.open_points))
