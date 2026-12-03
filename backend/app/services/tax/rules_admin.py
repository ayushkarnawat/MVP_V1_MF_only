"""Tax-owned implementations of the admin module's registered seams."""
import re
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.reference import Scheme
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.admin import reference, tax_admin
from app.services.admin.audit import audit
from app.services.admin.settings_admin import SettingsError, _change
from app.services.tax.case_suite import CaseResult, run_case_suite
from app.services.tax.classes import TaxClass
from app.services.tax.rules import NoTaxRule, TaxRule


class OwnDraft(tax_admin.TaxAdminError):
    def __init__(self):
        super().__init__(403, 'own_draft')


class VersionLocked(tax_admin.TaxAdminError):
    def __init__(self):
        super().__init__(409, 'version_locked')


class CaseSuiteFails(tax_admin.TaxAdminError):
    def __init__(self):
        super().__init__(422, 'case_suite_fails')


class _RuleInput(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    tax_class: str
    bought_from: date | None = None
    bought_before: date | None = None
    long_term_after_months: int | None = Field(default=None, gt=0, strict=True)
    stcg_rate: Decimal | None = Field(default=None, ge=0, le=1)
    ltcg_rate: Decimal | None = Field(default=None, ge=0, le=1)
    exemption_amount: Decimal | None = Field(default=None, ge=0)
    grandfather_date: date | None = None
    surcharge_cap: Decimal | None = Field(default=None, ge=0, le=1)
    cess: Decimal | None = Field(default=None, ge=0, le=1)
    stt_rate: Decimal | None = Field(default=None, ge=0, le=1)
    stamp_duty_rate: Decimal | None = Field(default=None, ge=0, le=1)
    elss_lock_in_years: int | None = Field(default=None, gt=0, strict=True)
    stcg_section: str | None = Field(default=None, max_length=32)
    ltcg_section: str | None = Field(default=None, max_length=32)
    surcharge_bands: dict[str, list[Decimal]] | None = None
    slab_choices: dict[str, list[Decimal]] | None = None

    @model_validator(mode='before')
    @classmethod
    def decimal_inputs(cls, data):
        def contains_float(value):
            if isinstance(value, float):
                return True
            if isinstance(value, dict):
                return any(contains_float(v) for v in value.values())
            if isinstance(value, (list, tuple)):
                return any(contains_float(v) for v in value)
            return False
        if contains_float(data):
            raise ValueError('rates must be decimal strings')
        return data

    @model_validator(mode='after')
    def valid_rule(self):
        if self.tax_class not in {*TaxClass, 'income'}:
            raise ValueError('invalid tax class')
        if self.bought_from and self.bought_before and self.bought_before <= self.bought_from:
            raise ValueError('invalid purchase window')
        for choices in (self.surcharge_bands, self.slab_choices):
            if choices is not None and any(not x.is_finite() or not 0 <= x <= 1
                                           for rates in choices.values() for x in rates):
                raise ValueError('invalid rate')
        if self.surcharge_bands is not None and any(len(r) != 2 for r in self.surcharge_bands.values()):
            raise ValueError('invalid surcharge bands')
        return self


_FIELDS = tuple(_RuleInput.model_fields)
_LABELS = {'equity_oriented': 'Equity-oriented', 'specified': 'Specified mutual fund',
           'other_debt': 'Other debt', 'hybrid': 'Hybrid', 'fof': 'Fund of funds',
           'gold': 'Gold ETF', 'international': 'International', 'other': 'Other', 'income': 'Income'}


@dataclass(frozen=True)
class RuleDiffRow:
    label: str
    field: str
    old: Any
    new: Any
    same: bool


def _identity(row):
    return row.tax_class, row.bought_from, row.bought_before


def _values(row):
    return _wire({key: getattr(row, key) for key in _FIELDS})


def _wire(value):
    return jsonable_encoder(value, custom_encoder={Decimal: str})


@contextmanager
def _write(db, actor, permission, reason):
    if not reason.strip():
        raise tax_admin.TaxAdminError(422, 'reason_required')
    try:
        with _change(db, actor, permission, reason) as current:
            yield current
    except SettingsError as exc:
        raise tax_admin.TaxAdminError(exc.status_code, exc.detail) from None


def _version(db, tax_year, version_no, *, lock=False):
    query = select(TaxRuleRow).where(TaxRuleRow.tax_year == tax_year,
        TaxRuleRow.version_no == version_no).order_by(TaxRuleRow.tax_class, TaxRuleRow.bought_from)
    if lock:
        query = query.with_for_update()
    rows = db.scalars(query).all()
    if not rows:
        raise tax_admin.TaxAdminError(404, 'not_found')
    return rows


def _mutable(rows):
    if any(r.status in (TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED) for r in rows):
        raise VersionLocked()


def _validate_snapshot(db, rows):
    required = set(db.scalars(select(TaxRuleRow.tax_class).where(
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED))))) | {'income'}
    if not required <= {r.tax_class for r in rows}:
        raise ValueError('incomplete snapshot')
    for cls in {r.tax_class for r in rows}:
        variants = sorted((r for r in rows if r.tax_class == cls), key=lambda r: r.bought_from or date.min)
        if variants[0].bought_from is not None or variants[-1].bought_before is not None:
            raise ValueError('incomplete purchase windows')
        if any(a.bought_before is None or a.bought_before != b.bought_from
               for a, b in zip(variants, variants[1:])):
            raise ValueError('overlapping or missing purchase windows')
    income = next(r for r in rows if r.tax_class == 'income')
    if not income.slab_choices or set(income.slab_choices) != {'new', 'old'} or not all(income.slab_choices.values()):
        raise ValueError('missing slab choices')
    if not income.surcharge_bands or set(income.surcharge_bands) != {
            'up_to_50l', '50l_1cr', '1cr_2cr', '2cr_5cr', 'above_5cr'}:
        raise ValueError('missing surcharge bands')


class TaxRulesAdminImpl:
    def versions(self, db: Session, tax_year: str) -> list[dict[str, Any]]:
        grouped = {}
        for row in db.scalars(select(TaxRuleRow).where(TaxRuleRow.tax_year == tax_year)
                              .order_by(TaxRuleRow.version_no.desc(), TaxRuleRow.tax_class)):
            if row.version_no not in grouped:
                grouped[row.version_no] = {key: getattr(row, key) for key in (
                    'tax_year', 'version_no', 'version_label', 'effective_from', 'effective_to',
                    'status', 'drafted_by', 'approved_by', 'approved_on', 'approval_note',
                    'send_back_note', 'activated_by', 'activated_on')}
                grouped[row.version_no]['rows'] = []
            grouped[row.version_no]['rows'].append(_values(row))
        return list(grouped.values())

    def drafted_by(self, db, tax_year, version_no):
        return _version(db, tax_year, version_no)[0].drafted_by

    def diff(self, db, tax_year, a, b) -> list[RuleDiffRow]:
        old = {_identity(r): r for r in _version(db, tax_year, a)}
        new = {_identity(r): r for r in _version(db, tax_year, b)}
        result = []
        for key in sorted(old.keys() | new.keys(), key=lambda k: tuple(str(x) for x in k)):
            cls, start, end = key
            label = _LABELS[cls]
            if start:
                label += f' (bought from {start})'
            if end:
                label += f' (bought before {end})'
            for field in _FIELDS:
                if field == 'tax_class':
                    continue
                x, y = getattr(old.get(key), field, None), getattr(new.get(key), field, None)
                result.append(RuleDiffRow(label, field, _wire(x), _wire(y), x == y and key in old and key in new))
        return result

    def case_suite(self, db, tax_year, version_no) -> list[CaseResult]:
        rows = _version(db, tax_year, version_no)
        # Exercise this version's snapshot even when its publication date is later
        # than the fixed CA examples. Preserve the unsupported-year case (D3).
        first_date = db.scalar(select(func.min(TaxRuleRow.effective_from)).where(
            TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED))))
        first_date = first_date or date(int(tax_year[:4]), 4, 1)

        def lookup(cls, on, bought_on=None):
            bought = bought_on or on
            row = next((r for r in rows if r.tax_class == cls
                        and (r.bought_from is None or r.bought_from <= bought)
                        and (r.bought_before is None or bought < r.bought_before)), None)
            if on < first_date or row is None:
                raise NoTaxRule(cls)
            return TaxRule(TaxClass(row.tax_class), row.version_label, row.version_no, row.tax_year,
                row.effective_from, row.effective_to, row.bought_from, row.bought_before,
                row.long_term_after_months, row.stcg_rate, row.ltcg_rate, row.long_term_after_months is None,
                row.exemption_amount, row.grandfather_date, row.surcharge_cap, row.cess,
                row.stt_rate, row.stamp_duty_rate, row.elss_lock_in_years, row.stcg_section, row.ltcg_section)

        return [CaseResult(r.id, r.title, r.passed, _wire(r.got)) for r in run_case_suite(lookup)]

    def draft(self, db, actor, tax_year, rows, *, effective_from, reason) -> int:
        with _write(db, actor, 'taxrules.draft', reason) as actor:
            try:
                if not re.fullmatch(r'\d{4}-\d{2}', tax_year) or not rows:
                    raise ValueError('invalid draft')
                parsed = [_RuleInput.model_validate(r) for r in rows]
                keys = [_identity(r) for r in parsed]
                if len(set(keys)) != len(keys):
                    raise ValueError('duplicate rule')
                for i, a in enumerate(parsed):
                    for b in parsed[i + 1:]:
                        if a.tax_class == b.tax_class and max(a.bought_from or date.min, b.bought_from or date.min) < min(a.bought_before or date.max, b.bought_before or date.max):
                            raise ValueError('overlapping purchase windows')
                _validate_snapshot(db, parsed)
            except (ValueError, ValidationError):
                raise tax_admin.TaxAdminError(422, 'invalid_rules') from None
            version = (db.scalar(select(func.max(TaxRuleRow.version_no)).where(TaxRuleRow.tax_year == tax_year)) or 0) + 1
            for row in parsed:
                data = row.model_dump()
                for field in ('slab_choices', 'surcharge_bands'):
                    if data[field] is not None:
                        data[field] = {k: [str(x) for x in rates] for k, rates in data[field].items()}
                db.add(TaxRuleRow(**data, tax_year=tax_year, version_no=version,
                    version_label=f'v{tax_year[:4]}.{version}', effective_from=effective_from,
                    status=TaxRuleStatus.DRAFT, drafted_by=actor.id))
            db.flush()
            audit(db, actor, 'tax_rules.draft', f'{tax_year}/{version}',
                  after=_wire({'rows': rows, 'effective_from': effective_from}), reason=reason)
        return version

    def approve(self, db, actor, tax_year, version_no, *, reason):
        with _write(db, actor, 'taxrules.approve', reason) as actor:
            rows = _version(db, tax_year, version_no, lock=True)
            _mutable(rows)
            if rows[0].drafted_by == actor.id:
                raise OwnDraft()
            if any(r.status != TaxRuleStatus.DRAFT for r in rows):
                raise tax_admin.TaxAdminError(409, 'not_draft')
            try:
                _validate_snapshot(db, rows)
            except ValueError:
                raise tax_admin.TaxAdminError(422, 'invalid_rules') from None
            if any(r.passed is False for r in self.case_suite(db, tax_year, version_no)):
                raise CaseSuiteFails()
            for r in rows:
                r.status, r.approved_by = TaxRuleStatus.APPROVED, actor.id
                r.approved_on, r.approval_note = datetime.now(timezone.utc), reason
            audit(db, actor, 'tax_rules.approve', f'{tax_year}/{version_no}',
                  before={'status': 'draft'}, after={'status': 'approved'}, reason=reason)
        return {'status': 'approved'}

    def send_back(self, db, actor, tax_year, version_no, *, note):
        with _write(db, actor, 'taxrules.approve', note) as actor:
            rows = _version(db, tax_year, version_no, lock=True)
            _mutable(rows)
            before = rows[0].status
            for r in rows:
                r.status, r.send_back_note = TaxRuleStatus.DRAFT, note
                r.approved_by = r.approved_on = r.approval_note = None
            audit(db, actor, 'tax_rules.send_back', f'{tax_year}/{version_no}',
                  before={'status': before}, after={'status': 'draft'}, reason=note)
        return {'status': 'draft'}

    def activate(self, db, actor, tax_year, version_no, *, reason):
        with _write(db, actor, 'taxrules.activate', reason) as actor:
            rows = _version(db, tax_year, version_no, lock=True)
            _mutable(rows)
            if any(r.status != TaxRuleStatus.APPROVED for r in rows):
                raise tax_admin.TaxAdminError(409, 'not_approved')
            old = db.scalars(select(TaxRuleRow).where(
                TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED))).with_for_update()).all()
            if any(r.effective_from >= rows[0].effective_from for r in old):
                raise tax_admin.TaxAdminError(422, 'invalid_effective_from')
            retired = []
            for r in old:
                if r.status == TaxRuleStatus.ACTIVE:
                    r.status = TaxRuleStatus.RETIRED
                    r.effective_to = rows[0].effective_from - timedelta(days=1)
                    retired.append(r.version_no)
            for r in rows:
                r.status, r.activated_by = TaxRuleStatus.ACTIVE, actor.id
                r.activated_on = datetime.now(timezone.utc)
            audit(db, actor, 'tax_rules.activate', f'{tax_year}/{version_no}',
                  before={'status': 'approved'}, after={'status': 'active', 'retired': sorted(set(retired))}, reason=reason)
        return {'status': 'active'}


class TaxClassAdminImpl:
    def list_overrides(self, db: Session) -> list[dict[str, Any]]:
        return [self._view(r) for r in db.scalars(select(Scheme).where(
            Scheme.tax_class_override.is_not(None)).order_by(Scheme.name, Scheme.id))]

    @staticmethod
    def _view(row):
        return {'scheme_id': row.id, 'name': row.name, 'tax_class': row.tax_class,
                'tax_class_override': row.tax_class_override}

    def set_override(self, db: Session, actor: AdminUser, scheme_id: uuid.UUID, *,
                     value: dict[str, Any], effective_from: date, reason: str) -> Any:
        # The reference service owns the transaction and the single audit entry.
        reference._access(db, actor, 'refdata.taxclass')
        if not reason.strip():
            raise reference.ReferenceError(422, 'reason_required')
        if effective_from > date.today():
            raise reference.ReferenceError(422, 'future_effective_from')
        if set(value) != {'tax_class'} or (value['tax_class'] is not None and
                (not isinstance(value['tax_class'], str) or value['tax_class'] not in set(TaxClass))):
            raise reference.ReferenceError(422, 'invalid_tax_class')
        row = db.scalar(select(Scheme).where(Scheme.id == scheme_id).with_for_update())
        if row is None:
            raise reference.ReferenceError(404, 'not_found')
        row.tax_class_override = value['tax_class']
        db.flush()
        return self._view(row)


def register() -> None:
    tax_admin.register_tax_rules_admin(TaxRulesAdminImpl())
    reference.register_tax_class_admin(TaxClassAdminImpl())
