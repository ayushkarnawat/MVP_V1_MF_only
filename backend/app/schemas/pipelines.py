"""Data shapes of the AMC pipelines page and the Collector (frozen 22 Dec 2026; master plan, "Contracts").

The browser has the same shapes in frontend/src/admin/features/pipelines/panel/types.ts. The fixtures in
tests/fixtures/pipelines are read by both sides, so a change on one side alone fails a test.
"""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, StringConstraints

Kind = Literal["holdings", "factsheet"]
Source = Literal["extension", "admin_collect", "admin_drop"]
AlertKind = Literal["refused", "no_file_found", "date_not_readable", "could_not_read", "weights_do_not_add_up", "due_by_hand"]
DueStatus = Literal["due", "late", "auto_failed", "needs_look", "saved"]
FileResult = Literal["received", "ok", "wrong_month", "wrong_house", "no_table", "unreadable"]
IntakeStatus = Literal["open", "checking", "ready", "needs_look", "saved", "removed", "cancelled"]
DateFrom = Literal["sheet", "file_name"]
# Why a house is not saved by the rules alone (Q19). The browser never shows these codes.
Blocker = Literal["wrong_house", "wrong_month", "date_from_file_name", "unreadable", "few_matched", "weight_failure",
                  "replaces_other_source"]
Percent = Annotated[str, StringConstraints(pattern=r"^\d{1,4}\.\d$")]  # one decimal, never a float
Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]


class _Shape(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HouseHint(_Shape):
    pick: str
    avoid: str | None


class DueItem(_Shape):
    kind: Kind
    amc_name: str
    short_name: str
    by_hand: bool
    status: DueStatus
    problem_count: int
    newest_period: date | None
    last_month_files: list[str]
    page_url: str
    allowed_hosts: list[str]
    hint: HouseHint
    held_by_users: int
    failure: AlertKind | None
    intake_id: int | None
    saved_at: AwareDatetime | None


class DueList(_Shape):
    period: date
    environment: Literal["staging", "production"]
    auto_save: bool
    total: int
    done: int
    needs_look: int
    to_do: int
    items: list[DueItem]


class IntakeFile(_Shape):
    name: str
    sha256: Sha256
    size: int
    page_url: str | None
    received_at: AwareDatetime
    device_id: UUID | None
    label: str
    date_found: date | None
    date_from: DateFrom | None
    result: FileResult
    reason: str | None
    other_house: str | None


class WeightFailure(_Shape):
    scheme: str
    our_total: Percent
    file_total: Percent | None
    is_new: bool


class SheetRow(_Shape):
    file: str
    sheet: str
    scheme: str | None
    rows: int
    our_total: Percent | None


class UnmatchedSheet(_Shape):
    file: str
    sheet: str


class CheckResult(_Shape):
    checked_at: AwareDatetime
    matched: int
    last_month_matched: int | None
    date_found: date | None
    date_from: DateFrom | None
    weight_failures: list[WeightFailure]
    sheets: list[SheetRow]
    unmatched: list[UnmatchedSheet]
    can_auto_save: bool
    blockers: list[Blocker]


class Intake(_Shape):
    id: int
    kind: Kind
    amc_name: str
    short_name: str
    period: date
    source: Source
    status: IntakeStatus
    waiting: bool
    error: Literal["check_stopped"] | None
    files: list[IntakeFile]
    expected_labels: list[str]
    missing_labels: list[str]
    result: CheckResult | None
    created_by_name: str
    created_at: AwareDatetime
    saved_at: AwareDatetime | None
    saved_by_name: str | None
    saved_count: int | None
    removed_at: AwareDatetime | None
    removed_reason: str | None


class UploadResult(_Shape):
    duplicate: bool
    file: IntakeFile
    intake: Intake


class CollectorDevice(_Shape):
    id: UUID
    name: str
    connected_at: AwareDatetime
    last_used_at: AwareDatetime | None
    files_this_month: int
    expires_at: AwareDatetime
    revoked_at: AwareDatetime | None
