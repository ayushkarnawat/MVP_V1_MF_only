"""The storage boundary for TipTap JSON. No HTML is accepted or produced."""
import json
import re
from urllib.parse import unquote, urlsplit

ALLOWED_NODES = frozenset({
    "doc", "paragraph", "text", "heading", "blockquote", "bulletList", "orderedList",
    "listItem", "codeBlock", "hardBreak", "horizontalRule", "taskList", "taskItem",
    "table", "tableRow", "tableCell", "tableHeader", "mention", "fundBlock", "factsBlock", "attachment",
})
ALLOWED_MARKS = frozenset({"bold", "italic", "underline", "link", "code"})
MENTION_KINDS = frozenset({"scheme", "member", "goal", "contact", "folio", "transaction", "vault_document", "event", "tax_year"})
_ATTRS = {
    "heading": {"level"}, "orderedList": {"start"}, "codeBlock": {"language"},
    "taskItem": {"checked"}, "tableCell": {"colspan", "rowspan", "colwidth"},
    "tableHeader": {"colspan", "rowspan", "colwidth"},
    "mention": {"kind", "id", "target_id", "label"},
    "fundBlock": {"scheme_id", "captured_on", "nav", "value", "units"},
    "factsBlock": {"title", "facts"}, "attachment": {"stored_object_id", "kind", "name", "bytes"},
    "link": {"href", "title"},
}


class UnsafeDoc(ValueError):
    pass


def _href(value: object) -> bool:
    if not isinstance(value, str) or any(ord(c) < 33 or c == "\\" for c in value):
        return False
    try:
        url = urlsplit(value)
        path = url.path
        for _ in range(len(path)):
            decoded = unquote(path)
            if decoded == path:
                break
            path = decoded
        if any(part in {".", ".."} for part in path.split("/")) or "\\" in path or any(ord(c) < 32 for c in path):
            return False
        return (url.scheme == "https" and bool(url.hostname) or
                url.scheme == "mailto" and bool(url.path) or
                not url.scheme and not url.netloc and value.startswith("/portfolio/"))
    except ValueError:
        return False


def _attrs(kind: str, attrs: object) -> dict:
    if not isinstance(attrs, dict):
        raise UnsafeDoc("Attributes must be an object")
    clean = {key: value for key, value in attrs.items() if key in _ATTRS.get(kind, ())
             and not (value is None and (kind, key) in {("codeBlock", "language"), ("link", "title")})}
    for key, value in clean.items():
        if key in {"level", "start", "colspan", "rowspan", "bytes"}:
            if type(value) is not int or value < (0 if key == "bytes" else 1):
                raise UnsafeDoc("Invalid numeric attribute")
        elif key == "checked":
            if type(value) is not bool:
                raise UnsafeDoc("Invalid checkbox")
        elif key == "colwidth":
            if value is not None and (not isinstance(value, list) or any(type(v) is not int or v < 1 for v in value)):
                raise UnsafeDoc("Invalid column widths")
        elif key == "facts":
            if not isinstance(value, list):
                raise UnsafeDoc("Facts must be a list")
            clean[key] = []
            for fact in value:
                if isinstance(fact, str):
                    clean[key].append(fact)
                elif isinstance(fact, dict) and all(isinstance(v, str) for k, v in fact.items() if k in {"label", "value"}):
                    clean[key].append({k: v for k, v in fact.items() if k in {"label", "value"}})
                else:
                    raise UnsafeDoc("Invalid fact")
        elif not isinstance(value, str):
            raise UnsafeDoc("Attribute must be text")
    if kind == "heading" and (type(clean.get("level", 1)) is not int or clean.get("level", 1) not in (1, 2, 3)):
        raise UnsafeDoc("Only headings 1 to 3 are supported")
    if kind == "link" and not _href(clean.get("href")):
        raise UnsafeDoc("Unsafe link")
    if kind == "mention":
        target = clean.get("target_id", clean.get("id"))
        if clean.get("kind") not in MENTION_KINDS or not target or len(target) > 64:
            raise UnsafeDoc("Invalid mention")
    return clean


def validate_doc(doc: dict) -> dict:
    try:
        encoded = json.dumps(doc, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError, UnicodeError) as exc:
        raise UnsafeDoc("Invalid JSON document") from exc
    if len(encoded) > 512 * 1024:
        raise UnsafeDoc("Document exceeds 512 KB")
    decoded = json.loads(encoded)
    pending = [decoded]
    while pending:
        value = pending.pop()
        if isinstance(value, str) and "\x00" in value:
            raise UnsafeDoc("NUL is not allowed")
        if isinstance(value, dict):
            pending.extend(value.keys())
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    if not isinstance(doc, dict) or doc.get("type") != "doc":
        raise UnsafeDoc("Document root required")

    def clean_node(node: object, depth: int) -> dict:
        if depth > 40 or not isinstance(node, dict):
            raise UnsafeDoc("Invalid document depth or node")
        kind = node.get("type")
        if not isinstance(kind, str) or kind not in ALLOWED_NODES or kind == "doc" and depth != 0:
            raise UnsafeDoc("Unknown node")
        result = {"type": kind}
        attrs = _attrs(kind, node.get("attrs", {}))
        if attrs:
            result["attrs"] = attrs
        if kind == "text":
            if not isinstance(node.get("text"), str):
                raise UnsafeDoc("Text node requires text")
            result["text"] = node["text"]
        if "marks" in node:
            if not isinstance(node["marks"], list):
                raise UnsafeDoc("Marks must be a list")
            result["marks"] = []
            for mark in node["marks"]:
                if not isinstance(mark, dict) or not isinstance(mark.get("type"), str) or mark["type"] not in ALLOWED_MARKS:
                    raise UnsafeDoc("Unknown mark")
                cleaned = {"type": mark["type"]}
                attrs = _attrs(mark["type"], mark.get("attrs", {}))
                if attrs:
                    cleaned["attrs"] = attrs
                result["marks"].append(cleaned)
        if "content" in node:
            if not isinstance(node["content"], list) or kind in {"text", "mention", "hardBreak", "horizontalRule", "attachment", "fundBlock", "factsBlock"}:
                raise UnsafeDoc("Invalid node content")
            result["content"] = [clean_node(child, depth + 1) for child in node["content"]]
        return result

    return clean_node(decoded, 0)


def _walk(doc: dict):
    yield doc
    for child in doc.get("content", []):
        yield from _walk(child)


def doc_text(doc: dict) -> str:
    def extract(node: dict) -> str:
        kind = node["type"]
        if kind == "text":
            return node["text"]
        if kind == "mention":
            return node["attrs"].get("label", node["attrs"].get("target_id", node["attrs"].get("id", "")))
        if kind == "hardBreak":
            return "\n"
        if kind == "factsBlock":
            attrs = node.get("attrs", {})
            return "\n".join([attrs.get("title", "")] + [
                fact if isinstance(fact, str) else " ".join(fact.values()) for fact in attrs.get("facts", [])]) + "\n"
        result = "".join(extract(child) for child in node.get("content", []))
        return result + ("\n" if kind not in {"doc"} else "")

    return extract(validate_doc(doc)).strip()


def mention_links(doc: dict) -> set[tuple[str, str]]:
    return {(node["attrs"]["kind"], node["attrs"].get("target_id", node["attrs"].get("id")))
            for node in _walk(validate_doc(doc)) if node["type"] == "mention"}


def word_count(doc: dict) -> int:
    return len(re.findall(r"\S+", doc_text(doc)))
