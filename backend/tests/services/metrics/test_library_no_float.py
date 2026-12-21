"""Tokenizer guard scoped only to the new pure metric library."""
import ast
import io
import tokenize
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[3]
METRIC_FILES = sorted((BACKEND_ROOT / "app/services/metrics").rglob("*.py"))


def _violations(path: Path) -> list[str]:
    tokens = tokenize.generate_tokens(io.StringIO(path.read_text()).readline)
    violations = []
    for tok in tokens:
        if tok.type == tokenize.NAME and tok.string == "float":
            violations.append(f"{path.name}:{tok.start[0]}: bare `float`")
        elif tok.type == tokenize.NUMBER and isinstance(ast.literal_eval(tok.string), float):
            violations.append(f"{path.name}:{tok.start[0]}: float literal {tok.string!r}")
    return violations


def test_no_float_anywhere():
    assert METRIC_FILES
    assert [v for path in METRIC_FILES for v in _violations(path)] == []
