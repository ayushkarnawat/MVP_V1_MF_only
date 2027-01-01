"""Strict wire contracts shared with features/mira/types.ts."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field as PField

Lang = Literal['en', 'hi']
Tone = Literal['plain', 'up', 'down', 'warn']
Sheet = Literal['pitch', 'drawer', 'order', 'month', 'compare', 'second_you', 'lives', 'promises', 'activity']
ConsentKey = Literal['mira', 'mira_journal', 'mira_vault', 'mira_voice', 'mira_pictures', 'mira_training']
RowStyle = Literal['facts', 'lines', 'bars', 'overlap', 'table', 'checks', 'steps', 'timeline', 'cards', 'fields', 'opposite']
GoalKind = Literal['college', 'home', 'car', 'wedding', 'trip', 'business', 'own', 'retirement', 'career_break', 'job_loss', 'parents']


class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Ask(Strict):
    kind: Literal['ask']
    text: str


class Open(Strict):
    kind: Literal['open']
    href: str
    card: str | None = None


class ReceiptAction(Strict):
    kind: Literal['receipt']
    id: str


class JobAction(Strict):
    kind: Literal['job']
    id: str
    act: Literal['confirm', 'undo', 'cancel']


class React(Strict):
    kind: Literal['react']
    target: Literal['briefing', 'suggestion', 'turn', 'memory']
    id: str
    value: str


class SheetAction(Strict):
    kind: Literal['sheet']
    sheet: Sheet
    id: str | None = None


class Focus(Strict):
    kind: Literal['focus']


class DraftAction(Strict):
    kind: Literal['draft']                          # a text to copy; Mira sends nothing
    title: str
    text: str


Do = Annotated[Ask | Open | ReceiptAction | JobAction | React | SheetAction | Focus | DraftAction, PField(discriminator='kind')]


class Next(Strict):
    label: str
    primary: bool | None = None
    do: Do


class OpenCell(Strict):
    """A cell of a check table that the reader was not sure of, and the field a correction is sent under."""
    cell: Annotated[int, PField(ge=0, le=20)]
    field: Annotated[str, PField(max_length=120)]


class Row(Strict):
    label: str
    value: str | None = None
    sub: str | None = None
    tone: Tone | None = None
    total: bool | None = None
    warn: bool | None = None
    mark: Literal['ok', 'x', 'q', 'nn', 'ask', 'skip'] | None = None
    mark_text: str | None = None
    bar: Annotated[float, PField(ge=0, le=100)] | None = None
    cells: list[str] | None = None
    field: str | None = None
    open_cells: list[OpenCell] | None = None
    actions: list[Next] | None = None


class Point(Strict):
    x: str
    y: str
    y2: str | None = None
    label: str | None = None
    tone: Tone | None = None
    amount: str | None = None


class Slider(Strict):
    key: str
    label: str
    min: str
    max: str
    step: str
    value: str
    shown: str
    unit: Literal['inr', 'years'] | None = None


class SentenceBlock(Strict):
    plain: str
    type: Literal['sentence']
    text: str
    small: bool | None = None


class FigureBlock(Strict):
    plain: str
    type: Literal['figure']
    value: str
    tone: Tone
    caption: str | None = None
    receipt_id: str | None = None


class RowsBlock(Strict):
    plain: str
    type: Literal['rows']
    style: RowStyle
    head: list[str] | None = None
    rows: list[Row]


class Tab(Strict):
    key: str
    label: str
    on: bool


class ChartBlock(Strict):
    plain: str
    type: Literal['chart']
    chart: Literal['waterfall', 'split', 'lots', 'compare', 'line', 'month', 'sure']
    points: list[Point]
    tabs: list[Tab] | None = None
    sliders: list[Slider] | None = None


class QuoteBlock(Strict):
    plain: str
    type: Literal['quote']
    kind: Literal['note', 'paper']
    text: str
    small: str
    rows: list[Row] | None = None
    href: str | None = None


class MissingBlock(Strict):
    plain: str
    type: Literal['missing']
    title: str
    text: str
    action: Next | None = None


class ActionBlock(Strict):
    plain: str
    type: Literal['action']
    job: 'Job'


class NextBlock(Strict):
    plain: str
    type: Literal['next']
    style: Literal['foot', 'pills']
    check: str | None = None
    items: list[Next]


Block = Annotated[SentenceBlock | FigureBlock | RowsBlock | ChartBlock | QuoteBlock | MissingBlock | ActionBlock | NextBlock, PField(discriminator='type')]


class Option(Strict):
    key: str
    label: str


class Chip(Strict):
    kind: Literal['person', 'fund', 'period', 'page']
    key: str
    label: str
    options: list[Option] | None = None


class PageContext(Strict):
    route: str
    member_id: str | None
    scheme_id: str | None = None
    card: str | None = None
    period: str | None = None


class Turn(Strict):
    id: str
    thread_id: str
    language: Lang
    question: str
    route: Literal['advice_rule', 'pattern', 'checker', 'model', 'asked', 'quick', 'button']
    chips: list[Chip]
    blocks: list[Block]
    highlight: str | None
    test_version: bool
    heard: bool | None = None


class TurnIn(Strict):
    text: Annotated[str, PField(max_length=1000)]
    thread_id: str | None = None
    chips: list[Chip] | None = None
    page: PageContext
    language: Lang
    source: Literal['typed', 'voice', 'button']
    sliders: Annotated[dict[str, Annotated[str, PField(max_length=40)]], PField(max_length=5)] | None = None


class MiraStatus(Strict):
    enabled: bool
    mode: Literal['full', 'quick']
    language: Lang
    consent: dict[ConsentKey, str | None]
    suggestions: bool
    voice: bool
    pictures: bool
    questions_left: Annotated[int, PField(ge=0, le=500)]
    popup: bool
    name: str
    saved_chats_days: Literal[30, 90, 365] | None   # None: chats are not saved
    remember_facts: bool
    offer: list[ConsentKey]                         # parts that are switched on and still need this person's yes


class ConsentText(Strict):
    """The published text of one permission, word for word. `version` goes back with the yes."""
    key: ConsentKey
    version: str
    title: str
    body: str


class Receipt(Strict):
    id: str
    title: str
    formula: str
    inputs: list[Row]
    figures: list[Row]
    data_dates: list[Row]
    left_out: list[str]
    rule_version: str
    newer_data: bool


class Briefing(Strict):
    id: str
    since: str
    sentence: str
    rows: list[Row]
    items: list[Next]
    footer: str


class Field(Strict):
    key: str
    label: str
    value: str | None
    kind: Literal['text', 'money', 'date', 'person', 'choice']
    options: list[Option] | None = None
    unsure: bool


class Paper(Strict):
    id: str
    name: str
    kind: str
    place: Literal['portfolio', 'vault', 'gold', 'property', 'left_out', 'question']
    person: str | None
    note: str


class Need(Strict):
    kind: Literal['password', 'person', 'field']
    text: str
    key: str | None = None
    paper_id: str | None = None
    options: list[Option] | None = None


class Job(Strict):
    id: str
    kind: Literal['statement', 'papers', 'gold', 'property', 'member', 'contact', 'note', 'reminder', 'watchlist', 'watch', 'report', 'holdings']
    status: Literal['reading', 'needs', 'ready', 'done', 'undone', 'expired', 'failed']
    title: str
    person: str | None
    steps: list[Row]
    fields: list[Field]
    papers: list[Paper]
    blocks: list[Block]
    needs: Need | None
    toast: str | None
    can_undo: bool


class TextMark(Strict):
    """A claim in the text of the first sentence on the left: [start, end) in characters."""
    start: Annotated[int, PField(ge=0)]
    end: Annotated[int, PField(ge=1)]
    number: Annotated[int, PField(ge=1)]


class WideSheet(Strict):
    sheet: Sheet
    id: str
    title: str
    subtitle: str
    left: list[Block]
    right: list[Block]
    fields: list[Field] | None = None
    sliders: list[Slider] | None = None
    marks: list[TextMark] | None = None


class Goal(Strict):
    id: str
    kind: GoalKind
    name: str
    amount_today: str | None
    target_date: str | None
    movable: bool
    on: bool


class LivesIn(Strict):
    mode: Literal['save', 'spend', 'all']
    goal_ids: list[str]
    pot: str
    monthly: str
    amount: str | None = None
    target_date: str | None = None
    spend_monthly: str | None = None
    years: int | None = None
    moves: dict[str, int] | None = None             # goal id -> years sooner (minus) or later
    member_id: str | None


class LifeColumn(Strict):
    model_config = ConfigDict(extra='forbid', serialize_by_alias=True)
    from_: str = PField(alias='from')
    to: str
    ok: bool
    life_ids: list[int]


class Marker(Strict):
    label: str
    at: str


class PerGoal(Strict):
    goal_id: str
    name: str
    when: str
    note: str
    alone: int
    together: int
    on: bool
    movable: bool
    can_sooner: bool
    can_later: bool


class TryThat(Strict):
    monthly: str | None = None
    move: str | None = None


class LivesOut(Strict):
    total: Literal[1000]
    reached: int
    columns: list[LifeColumn]
    markers: list[Marker]
    tiles: list[Row]
    per_goal: list[PerGoal]
    sentence: str
    help: str | None
    try_that: TryThat | None
    sliders: list[Slider]
    note: str | None
    missing: Block | None
    months_of_history: int


class OneLife(Strict):
    life: int
    reached: bool
    sentence: str
    big: str
    tail: str | None
    target: str | None
    points: list[Point]


class GoalAsk(Strict):
    text: str
    options: list[str]


class LivesAll(Strict):
    """All goals together: a LivesGoal without goal_id, mode and ask."""
    label: str
    movable: bool
    on: bool
    looking_at: str
    title: str
    question: str
    subtitle: str
    note: str | None
    pot: str
    sliders: list[Slider]


class LivesGoal(LivesAll):
    goal_id: str
    mode: Literal['save', 'spend']
    ask: GoalAsk | None


class LivesSetup(Strict):
    goals: list[LivesGoal]
    all: LivesAll | None
    examples: list[str]
    missing: Block | None


class GoalDraft(Strict):
    kind: GoalKind
    name: str
    amount_today: str | None
    target_date: str | None
    rows: list[Row]
    ask: GoalAsk | None


ActionBlock.model_rebuild()
