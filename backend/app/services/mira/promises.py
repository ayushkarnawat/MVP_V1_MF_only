"""Promise Book (package 31): family-scoped promises vs. filed Vault papers."""
from __future__ import annotations

from datetime import date, timedelta
import re
from typing import Literal
from uuid import UUID

import pypdfium2 as pdfium
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.mira import MiraPitch, MiraPromise
from app.models.user import User
from app.models.vault import VaultDocument
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira.numbers import NUMBER_WORDS, words_to_digits
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.resolve import read_amounts
from app.services.mira.pitch.checks import _mask_pitch_text
from app.services.mira.pitch.claims import find_claims
from app.services.mira.schemas import Lang, Strict
from app.services.mira.status import load_status
from app.services.mira.templates import say
from app.services.settings import flag_enabled
from app.services.vault import withdrawal
from app.services.vault.documents import stream_document

PromiseStatus = Literal['differs', 'matches', 'waiting']
_PROMISE_KINDS = frozenset({'double', 'guaranteed', 'tax_free', 'past_returns', 'deadline', 'seller'})
_NEGATED_GUARANTEE_RE = re.compile(
    r'\b(?:not|no|without|never|non)[-\s]+guarant(?:ee|eed)\b|गारंटी\s+नहीं|कोई\s+गारंटी\s+नहीं',
    re.I,
)
_NUM_RE = re.compile(r'\d+(?:\.\d+)?')


class DocumentRef(Strict):
    id: str
    name: str
    page: int


class PromiseOut(Strict):
    id: str
    about: str
    person: str | None
    promised: str
    found: str | None
    status: PromiseStatus
    return_by: str | None
    document: DocumentRef | None


def _out_status(raw: str) -> PromiseStatus:
    if raw in ('differs', 'matches', 'waiting'):
        return raw  # type: ignore[return-value]
    return 'waiting'


def _one_sentence_masked(text: str) -> str:
    masked = _mask_pitch_text(text).strip()
    if not masked:
        return ''
    first = re.split(r'(?<=[.!?।])\s+|\n+', masked, maxsplit=1)[0].strip()
    return first[:240]


def _extract_sentence_around(text: str, needle: str) -> str:
    idx = text.find(needle)
    if idx < 0:
        return _one_sentence_around_fallback(text)
    ends = [m.end() for m in re.finditer(r'\.(?!\d)|[\n!?।]', text)]
    start = max((end for end in ends if end <= idx), default=0)
    end = min((end for end in ends if end > idx), default=len(text))
    return _one_sentence_masked(text[start:end])


def _one_sentence_around_fallback(text: str) -> str:
    return _one_sentence_masked(text)


def _vault_pages(db: Session, user: User, doc_id: UUID) -> list[tuple[int, str]]:
    if withdrawal.on_hold(db, user.id):          # held after a change of the family's head, as on the Vault page
        return []
    try:
        data, mime, _ = stream_document(db, user_id=user.id, document_id=doc_id)
    except Exception:
        return []
    if mime == 'application/pdf':
        try:
            document = pdfium.PdfDocument(data)
        except Exception:
            return []
        pages: list[tuple[int, str]] = []
        try:
            for idx in range(len(document)):
                page = document[idx]
                try:
                    tp = page.get_textpage()
                    try:
                        pages.append((idx + 1, tp.get_text_range()))
                    finally:
                        tp.close()
                finally:
                    page.close()
        finally:
            document.close()
        return pages
    if mime.startswith('text/'):
        return [(1, data.decode('utf-8', errors='replace'))]
    return []


_HOW_OFTEN = (
    ('monthly', r'\bmonthly\b|\b(?:per|a|every|each)\s+month\b|(?:har|प्रति|हर)\s+(?:mahine|माह|महीने)|मासिक'),
    ('quarterly', r'\bquarterly\b|\b(?:per|every)\s+quarter\b|तिमाही'),
    ('yearly', r'\b(?:yearly|annual(?:ly)?|annum|p\.?a)\b|\b(?:per|a|every|each)\s+year\b|(?:har|हर|प्रति)\s+(?:saal|साल|वर्ष)|सालाना|वार्षिक'),
    ('once', r'\b(?:once|one[- ]time|lump\s*sum)\b|एक\s*बार|एकमुश्त'),
)


def _compare_with_vault(
    db: Session,
    user: User,
    doc_id: UUID,
    claim_key: str,
    promised_text: str,
) -> tuple[dict | None, PromiseStatus | None]:
    pages = _vault_pages(db, user, doc_id)
    if not pages:
        return None, None
    def figures(text):
        normalized = text.translate(str.maketrans('०१२३४५६७८९', '0123456789'))
        normalized = re.sub(r'per\s+cent|percent|प्रतिशत', '%', normalized, flags=re.I)
        normalized = words_to_digits(normalized.casefold(), scale=r'(?:%|(?:years?|yrs?|months?|times|saal|साल|महीने|गुना|guna)(?![\w\u0900-\u097f]))')
        for word, times in (('doubled?|dugna|दोगुना|दुगना', 2), ('tripled?|tiguna|तिगुना', 3), ('quadrupled?|chauguna|चौगुना', 4)):
            normalized = re.sub(r'(?<![\w\u0900-\u097f])(?:' + word + r')(?![\w\u0900-\u097f])', f'{times} times', normalized)
        number = r'\d+(?:,\d+)*(?:\.\d+)?'
        span = r'(?P<low>' + number + r')(?:\s*%?\s*[-–]\s*(?P<high>' + number + r'))?'
        money_span = span + r'\s*(?P<scale>lakhs?|lacs?|crores?|cr|k|l|thousand|hazaa?r|hundred|sau|लाख|करोड़|हजार|हज़ार|सौ)?'
        result, covered = {}, []
        for unit, pattern in (
            ('pct', span + r'\s*%'),
            ('years', span + r'\s*(?:years?|yrs?|saal|साल)(?!\w)'),
            ('months', span + r'\s*(?:months?|महीने)(?!\w)'),
            ('times', span + r'\s*(?:times|guna|गुना)(?!\w)'),
            ('money', r'(?:₹|\brs\.?|\binr)\s*' + money_span + r'|'
             + re.sub(r'\?P<(\w+)>', r'?P<suffix_\1>', money_span) + r'\s*(?:rupees?|रुपये)(?!\w)'),
        ):
            values = []
            for match in re.finditer(pattern, normalized, re.I):
                groups = match.groupdict()
                low = groups.get('low') or groups.get('suffix_low')
                high = groups.get('high') or groups.get('suffix_high')
                scale = groups.get('scale') or groups.get('suffix_scale') or ''
                lo = read_amounts('₹' + low + ' ' + scale)
                hi = read_amounts('₹' + high + ' ' + scale) if high else []
                if len(lo) != 1 or high and len(hi) != 1:
                    continue
                values.append((lo[0].value, hi[0].value if hi else None))
                covered.append(match.span())
            if values:
                result[unit] = sorted(values, key=str)
        unread = any(not any(start <= m.start() and m.end() <= end for start, end in covered)
                     for m in re.finditer(number + r'|[-−](?=\s*\d)', normalized))
        # "twelve" that stands before nothing we compare is still a figure. "one" and "do" are everyday words.
        words = re.findall(r'[^\W\d_][\w\u0900-\u097f]*', normalized)
        unread = unread or any(w in NUMBER_WORDS for w in words)
        how_often = {name for name, pattern in _HOW_OFTEN if re.search(pattern, normalized)}
        if not how_often and 'pct' in result:
            how_often = {'yearly'}                       # a rate without a period is a yearly one
        return result, unread, how_often
    promised_figures, promised_unread, promised_often = figures(promised_text)
    for page_num, page_text in pages:
        if claim_key == 'guaranteed':
            neg = _NEGATED_GUARANTEE_RE.search(page_text)
            if neg:
                sent = _extract_sentence_around(page_text, neg.group(0))
                return {'text': sent, 'page': page_num}, 'differs'
        sentences = [_extract_sentence_around(page_text, c.words) for c in find_claims(page_text)
                     if c.kind == claim_key and (claim_key != 'seller' or c.words.casefold() in promised_text.casefold())]
        bare = re.sub(r'\b(?:per\s+cent|percent|monthly|returns?|per\s+annum|rupees?|rs|inr|years?|lakhs?|lacs?|crores?|thousand)\b|प्रतिशत|रुपये|लाख|करोड़|साल',
                      '', page_text, flags=re.I)
        if not sentences and figures(page_text)[0] and re.fullmatch(r'[\d\s,.:₹%–!।-]+', bare):
            sentences = [_one_sentence_masked(page_text)]
        for sent in sentences:
            found_figures, found_unread, found_often = figures(sent)
            # Rates compare with rates; a duration elsewhere cannot turn a rate into a mismatch.
            same_kind = promised_figures.keys() & found_figures.keys()
            status: PromiseStatus = ('differs' if any(promised_figures[u] != found_figures[u] for u in same_kind)
                                     else 'matches') if same_kind else 'waiting'
            incomplete = promised_figures.keys() != found_figures.keys() or any(
                len(promised_figures[u]) != len(found_figures[u])
                or sum(high is not None for _, high in promised_figures[u]) != sum(high is not None for _, high in found_figures[u])
                for u in same_kind)
            if incomplete or promised_unread or found_unread or promised_often != found_often:
                status = 'waiting'
            elif not promised_figures and not found_figures and not promised_unread and not found_unread:
                status = 'matches'
            return {'text': sent, 'page': page_num}, status
    return None, None


def _to_out(db: Session, row: MiraPromise, user: User, language: Lang = 'en') -> PromiseOut:
    person = decrypt_bytes(row.told_by_encrypted).decode('utf-8') if row.told_by_encrypted else None
    found_dict = row.found if isinstance(row.found, dict) else {}
    found_text = found_dict.get('text')
    doc_ref: DocumentRef | None = None
    if row.vault_document_id is not None and withdrawal.on_hold(db, user.id):
        found_text = None
    elif row.vault_document_id is not None:
        doc = db.scalar(
            select(VaultDocument).where(
                VaultDocument.id == row.vault_document_id,
                VaultDocument.user_id == user.id,
                VaultDocument.deleted_at.is_(None),
            )
        )
        if doc is not None:
            doc_ref = DocumentRef(id=str(doc.id), name=doc.title, page=int(found_dict.get('page') or 1))

    countdown_on = flag_enabled(db, 'mira_promise_countdown', account_id=user.id)
    return_by = row.return_by.isoformat() if countdown_on and row.return_by is not None else None
    about = say(f'promise.title.{row.claim_key}', language) if row.claim_key in _PROMISE_KINDS else row.claim_key

    return PromiseOut(
        id=str(row.id),
        about=about,
        person=person,
        promised=row.promised or '',
        found=found_text,
        status=_out_status(row.status),
        return_by=return_by,
        document=doc_ref,
    )


def list_promises(db: Session, user: User) -> list[PromiseOut]:
    language = load_status(db, user).language
    rows = db.scalars(
        select(MiraPromise).where(MiraPromise.user_id == user.id).order_by(MiraPromise.id.desc())
    ).all()
    return [_to_out(db, r, user, language) for r in rows]


def save_promise(
    db: Session,
    user: User,
    *,
    pitch_id: str | None = None,
    about: str | None = None,
    person: str | None = None,
    promised: str | None = None,
    found: str | None = None,
    status: PromiseStatus | None = None,
    return_by: date | None = None,
    vault_document_id: str | None = None,
    page: int = 1,
) -> PromiseOut:
    user_status = load_status(db, user)
    language = user_status.language
    vault_consented = bool(user_status.consent.get('mira_vault'))
    if pitch_id is None:
        raise MiraError('not_found', language)
    try:
        pid = UUID(str(pitch_id))
    except ValueError:
        raise MiraError('not_found', language) from None

    pitch = db.scalar(
        select(MiraPitch).where(MiraPitch.id == pid, MiraPitch.user_id == user.id).with_for_update()
    )
    if pitch is None:
        raise MiraError('not_found', language)

    existing = db.scalar(
        select(MiraPromise).where(MiraPromise.user_id == user.id, MiraPromise.pitch_id == pitch.id)
    )
    if existing is not None:
        return _to_out(db, existing, user, language)

    if about == 'payment_id':
        raise MiraError('failed', language)

    non_payment_claims = [c for c in (pitch.claims or []) if c.get('kind') != 'payment_id']
    if about is None and not non_payment_claims:
        raise MiraError('failed', language)

    doc_uuid: UUID | None = None
    if vault_document_id is not None:
        try:
            doc_uuid = UUID(str(vault_document_id))
        except ValueError:
            raise MiraError('not_found', language) from None
        doc = db.scalar(
            select(VaultDocument).where(
                VaultDocument.id == doc_uuid,
                VaultDocument.user_id == user.id,
                VaultDocument.deleted_at.is_(None),
            )
        )
        if doc is None:
            raise MiraError('not_found', language)

    pitch_text = decrypt_bytes(pitch.text_encrypted).decode('utf-8')
    first_claim = (non_payment_claims or [{}])[0]
    claim_about = about or first_claim.get('kind') or 'pitch'
    if promised is None:
        # The sentence that makes this promise, not the greeting at the top.
        told = next((c for c in find_claims(pitch_text) if c.kind == claim_about), None)
        promised_text = _extract_sentence_around(pitch_text, told.words) if told else _one_sentence_masked(pitch_text)
    else:
        promised_text = _one_sentence_masked(promised)
    found_payload = {'text': _one_sentence_masked(found), 'page': page} if found is not None else None
    resolved_status: PromiseStatus = status or ('differs' if found is not None else 'waiting')

    if doc_uuid is not None and found is None and vault_consented:
        vault_found, vault_status = _compare_with_vault(db, user, doc_uuid, claim_about, promised_text)
        if vault_found is not None:
            found_payload = vault_found
            if status is None and vault_status is not None:
                resolved_status = vault_status

    row = MiraPromise(
        user_id=user.id,
        pitch_id=pitch.id,
        claim_key=claim_about,
        promised=promised_text,
        told_on=today_ist(),
        told_by_encrypted=encrypt_bytes(person.encode('utf-8')) if person else None,
        vault_document_id=doc_uuid,
        found=found_payload,
        status=resolved_status,
        return_by=return_by or (today_ist() + timedelta(days=30)),
    )
    db.add(row)
    db.flush()
    return _to_out(db, row, user, language)


def update_promise(
    db: Session,
    user: User,
    promise_id: str,
    *,
    about: str | None = None,
    person: str | None = None,
    promised: str | None = None,
    found: str | None = None,
    status: PromiseStatus | None = None,
    return_by: date | None = None,
    vault_document_id: str | None = None,
    page: int | None = None,
) -> PromiseOut:
    user_status = load_status(db, user)
    language = user_status.language
    vault_consented = bool(user_status.consent.get('mira_vault'))
    try:
        pid = UUID(str(promise_id))
    except ValueError:
        raise MiraError('not_found', language) from None

    row = db.scalar(select(MiraPromise).where(MiraPromise.id == pid, MiraPromise.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)

    if about == 'payment_id':
        raise MiraError('failed', language)
    if about is not None:
        row.claim_key = about
    if person is not None:
        row.told_by_encrypted = encrypt_bytes(person.encode('utf-8')) if person else None
    if promised is not None:
        row.promised = _one_sentence_masked(promised)
    if found is not None or page is not None:
        current = dict(row.found or {})
        if found is not None:
            current['text'] = _one_sentence_masked(found)
        if page is not None:
            current['page'] = page
        row.found = current
    if status is not None:
        row.status = status
    if return_by is not None:
        row.return_by = return_by
    if vault_document_id is not None:
        try:
            doc_uuid = UUID(str(vault_document_id))
        except ValueError:
            raise MiraError('not_found', language) from None
        doc = db.scalar(
            select(VaultDocument).where(
                VaultDocument.id == doc_uuid,
                VaultDocument.user_id == user.id,
                VaultDocument.deleted_at.is_(None),
            )
        )
        if doc is None:
            raise MiraError('not_found', language)
        row.vault_document_id = doc_uuid
        if found is None and vault_consented:
            vault_found, vault_status = _compare_with_vault(db, user, doc_uuid, row.claim_key, row.promised or '')
            if vault_found is not None:
                row.found = vault_found
                if status is None and vault_status is not None:
                    row.status = vault_status

    db.flush()
    return _to_out(db, row, user, language)


def delete_promise(db: Session, user: User, promise_id: str) -> None:
    language = load_status(db, user).language
    try:
        pid = UUID(str(promise_id))
    except ValueError:
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraPromise).where(MiraPromise.id == pid, MiraPromise.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    db.delete(row)
    db.flush()
