"""Wire check (debt master plan, Task M5): every API path the front end calls must exist in the
FastAPI route table. Reads each ``frontend/src/**/api.ts`` (and ``lib/apiClient.ts``), pulls out
the string literals that look like API paths and compares them with ``app.openapi()``.

Why: MF release problems 4 and 7: the Admin "Send code" button called a path the API never had,
and Journal screens expected response shapes the API never sent. Run at every merge:

    python scripts/check_wire.py            # exit 1 and a list when a path is unknown
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "frontend" / "src"
# A string literal that begins with "/" then a letter: "/scenarios", `/scenarios/${id}/results`.
LITERAL = re.compile(r"""(["'`])(/[A-Za-z][^"'`\s]*)\1""")
# Not API paths: browser routes or asset paths that live in api.ts files. Keep this list short
# and give each entry a reason.
ALLOW: set[str] = {"/file"}  # a suffix test in export/api.ts (path.endsWith("/file")), not a call


# Files that build URLs by string concatenation (`assetGet("/real-estate/properties/" + id + "/growth")`), so the
# scanner only sees the pieces. A piece from these files is accepted when some route ends with it or starts with it
# at a segment boundary ("/growth" -> .../properties/{id}/growth; "/places/pin" -> /places/pin/{pin}).
CONCAT_FILES = {"frontend/src/features/gold/api.ts", "frontend/src/features/real-estate/api.ts"}


def normalise(raw: str) -> str:
    """'/scenarios/${id}/results${query}?x=1' -> '/scenarios/{p}/results'."""
    path = raw.split("?", 1)[0]
    # A placeholder glued to the end of a segment (query-string builders) is not a path part.
    path = re.sub(r"(?<=[A-Za-z0-9_-])\$\{[^}]*\}$", "", path)
    path = re.sub(r"\$\{[^}]*\}", "{p}", path)
    return path.rstrip("/") or "/"


def find_unknown(literals: dict[str, list[str]], openapi_paths: list[str]) -> list[str]:
    """literals: normalised path -> files using it. Returns 'path (file, ...)' lines.

    A '{p}' in the front-end path is a variable the checker cannot see, so it may stand for a
    literal segment or a '{param}' of the route: the route is compared with every '{param}'
    replaced by 'x' and the front-end path turned into a pattern (so '/household/aggregate/{p}'
    accepts '/household/aggregate/holdings')."""
    samples = [re.sub(r"\{[^}]+\}", "x", p).rstrip("/") for p in openapi_paths]
    bad = []
    for path, files in sorted(literals.items()):
        if path in ALLOW:
            continue
        if set(files) <= CONCAT_FILES and any(
                sample.endswith(path) or sample.startswith(path + "/") or sample == path for sample in samples):
            continue
        pattern = re.compile("^" + re.escape(path).replace(re.escape("{p}"), "[^/]+") + "$")
        if not any(pattern.match(sample) for sample in samples):
            bad.append(f"{path}  ({', '.join(sorted(set(files)))})")
    return bad


# A file that builds every URL as `${API_BASE_URL}/journal${path}` calls its literals relative to that
# prefix ("/notes" means "/journal/notes"); the prefix is read from the file, not guessed.
PREFIX = re.compile(r"API_BASE_URL\}(/[A-Za-z][\w-]*)\$\{[A-Za-z_]+\}")


def scan(files: list[Path]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for f in files:
        text = f.read_text(encoding="utf-8")
        prefix = PREFIX.search(text)
        for m in LITERAL.finditer(text):
            path = normalise(m.group(2))
            if prefix and not path.startswith(prefix.group(1) + "/") and path != prefix.group(1):
                path = prefix.group(1) + path
            found.setdefault(path, []).append(str(f.relative_to(ROOT)).replace("\\", "/"))
    return found


def front_end_files() -> list[Path]:
    files = [p for p in FRONT.rglob("api.ts")]
    client = FRONT / "lib" / "apiClient.ts"
    return files + ([client] if client.exists() else [])


def main() -> int:
    sys.path.insert(0, str(ROOT / "backend"))
    from app.main import app  # imported late: needs the backend environment

    bad = find_unknown(scan(front_end_files()), list(app.openapi()["paths"]))
    if bad:
        print("Front-end API paths with no matching backend route:")
        print("\n".join("  " + b for b in bad))
        return 1
    print("check_wire: every front-end API path exists in the route table")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
