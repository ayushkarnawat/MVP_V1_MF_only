from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ReportKind = Literal['tax', 'journal', 'what_if', 'mira_receipt']


class Block(BaseModel):
    model_config = ConfigDict(extra='forbid')


class KvBlock(Block):
    type: Literal['kv'] = 'kv'
    items: list[tuple[str, str]]


class TableBlock(Block):
    type: Literal['table'] = 'table'
    columns: list[str]
    rows: list[list[str]]
    numeric: list[int] = Field(default_factory=list)


class TextBlock(Block):
    type: Literal['text'] = 'text'
    text: str


class NoteBlock(Block):
    type: Literal['note'] = 'note'
    text: str


class PrintPart(Block):
    heading: str
    blocks: list[Annotated[KvBlock | TableBlock | TextBlock | NoteBlock, Field(discriminator='type')]]


class PrintDocument(Block):
    kind: ReportKind
    title: str
    file_name: str
    subtitle: str
    parts: list[PrintPart]
    chips: list[str] = Field(default_factory=list)
    rule_version: str | None = None
