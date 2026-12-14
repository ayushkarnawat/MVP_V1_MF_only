"""Read the owner-approved methodology as plain text sections."""
import re
from pathlib import Path

from pydantic import BaseModel

METHODOLOGY_PATH = Path(__file__).resolve().parents[2] / "content" / "explore_score_methodology.md"


class MethodologySection(BaseModel):
    key: str
    title: str
    paragraphs: list[str]


def methodology_sections(path: Path | None = None) -> list[MethodologySection] | None:
    path = METHODOLOGY_PATH if path is None else path
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    sections: list[MethodologySection] = []
    pending: list[str] = []

    def flush() -> None:
        if pending:
            sections[-1].paragraphs.append(" ".join(pending))
            pending.clear()

    for line in text.splitlines():
        if line.startswith("## "):
            flush()
            title = line[3:].strip()
            sections.append(MethodologySection(
                key=re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_"), title=title, paragraphs=[]))
        elif sections:
            if not line.strip():
                flush()
            elif line.startswith("- "):
                flush()
                sections[-1].paragraphs.append(line.strip())
            else:
                pending.append(line.strip())
    flush()
    return sections
