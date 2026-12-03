import re
from dataclasses import dataclass
from datetime import date, datetime
from io import BytesIO
from pathlib import PurePath
from typing import Literal

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.errors import PdfReadError
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

from app.models.folio import normalise_folio_key
from app.services.import_.crypto import hash_pan
from app.services.import_.parser import mask_pan

DocClass = Literal["cas", "soa", "gains", "confirmation", "other", "unreadable"]


@dataclass(frozen=True)
class Reading:
    doc_class: DocClass
    issuer: str | None
    folio_numbers: tuple[str, ...]
    pan_hash: str | None
    pan_masked: str | None
    investor_name: str | None
    scheme_hint: str | None
    period_from: date | None
    period_to: date | None
    pages: int | None
    locked: bool


class WrongPassword(Exception):
    pass


def _active(root) -> bool:
    seen = set()
    stack = [root]
    forbidden = {"/JS", "/JavaScript", "/AA", "/OpenAction", "/EmbeddedFiles", "/EF", "/XFA", "/RichMedia"}
    actions = {"/JavaScript", "/Launch", "/SubmitForm", "/ImportData", "/GoToR", "/URI"}
    while stack:
        node = stack.pop()
        if isinstance(node, IndirectObject):
            node = node.get_object()
        if id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, DictionaryObject):
            if forbidden.intersection(node) or node.get("/S") in actions:
                return True
            stack.extend(node.values())
        elif isinstance(node, ArrayObject):
            stack.extend(node)
    return False


def safety_check(data: bytes, name: str, mime: str, *, max_bytes: int) -> str | None:
    if len(data) > max_bytes:
        return "too_large"
    extension = PurePath(name).suffix.lower()
    if mime == "image/png" and extension == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    if mime == "image/jpeg" and extension in (".jpg", ".jpeg") and data.startswith(b"\xff\xd8\xff"):
        return None
    if mime != "application/pdf" or extension != ".pdf" or not data.startswith(b"%PDF-"):
        return "not_pdf_or_image"
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            return None  # The caller repeats the check on unlock's plaintext bytes.
        if len(reader.pages) > 200:
            return "too_many_pages"
        if _active(reader.trailer):
            return "active_content"
    except (PdfReadError, ValueError, TypeError, KeyError, RecursionError):
        return "not_pdf_or_image"
    return None


def unlock(data: bytes, password: str) -> bytes:
    reader = PdfReader(BytesIO(data))
    if reader.is_encrypted and not reader.decrypt(password):
        raise WrongPassword("Wrong PDF password")
    writer = PdfWriter(clone_from=reader)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def is_cas_text(text: str) -> bool:
    normalized = " ".join(text.lower().split())
    return bool(re.search(r"consolidated\s+(?:(?:mutual\s+fund|account)\s+){0,2}statement", normalized)
                or re.search(r"\be[\s-]?cas\b", normalized)
                or re.search(r"\b(?:nsdl|cdsl)\b.*\bcas\b", normalized))


def _date(value: str) -> date | None:
    for fmt in ("%d-%b-%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            pass
    return None


def _field(text: str, label: str) -> str | None:
    match = re.search(rf"(?im)^\s*(?:{label})\s*[:\-]\s*([^\r\n]+)", text)
    return match[1].strip() if match else None


def read_document(data: bytes, mime: str, *, password: str | None = None) -> Reading:
    def empty(locked=False, pages=None):
        return Reading("unreadable", None, (), None, None, None, None, None, None, pages, locked)

    if mime != "application/pdf":
        return empty()
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            if reader.decrypt(""):
                data = unlock(data, "")
            elif password is None:
                return empty(locked=True)
            else:
                data = unlock(data, password)
        document = pdfium.PdfDocument(data)
        try:
            pages = len(document)
            if pages > 200:
                return empty(pages=pages)
            chunks = []
            for index in range(pages):
                page = document[index]
                try:
                    text_page = page.get_textpage()
                    try:
                        chunks.append(text_page.get_text_range())
                    finally:
                        text_page.close()
                finally:
                    page.close()
            text = "\n".join(chunks)
        finally:
            document.close()
    except (PdfReadError, pdfium.PdfiumError, ValueError, KeyError):
        return empty()
    if not text.strip():
        return empty(pages=pages)
    lower = text.lower()
    classification: DocClass = "other"
    if is_cas_text(text):
        classification = "cas"
    elif re.search(r"capital[ -]?gains?", lower):
        classification = "gains"
    elif re.search(r"statement\s+of\s+account|account\s+statement", lower):
        classification = "soa"
    elif "confirmation" in lower:
        classification = "confirmation"
    issuer = "CAMS" if re.search(r"\bcams\b|camsonline", lower) else "KFintech" if re.search(r"kfin(?:tech)?|karvy", lower) else None
    folios = tuple(dict.fromkeys(normalise_folio_key(m) for m in re.findall(r"(?im)\bfolio\s*(?:no\.?|number)?\s*[:#\-]?\s*(\d+(?:\s*/\s*\d+)?)", text)))
    pans = set(re.findall(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", text.upper()))
    pan = next(iter(pans)) if len(pans) == 1 else None
    period = re.search(r"(?im)(?:statement\s+)?period\s*[:\-]?\s*(.+?)\s+(?:to|through)\s+([^\r\n]+)", text)
    start, end = (_date(period[1]), _date(period[2])) if period else (None, None)
    return Reading(classification, issuer, folios, hash_pan(pan) if pan else None, mask_pan(pan),
                   _field(text, "investor(?: name)?|name"), _field(text, "scheme(?: name)?"), start, end, pages, False)
