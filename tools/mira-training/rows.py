"""Read and write question files. Errors never show a question."""
import json
from pathlib import Path


def read_rows(path):
    try:
        rows = [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]
    except (OSError, UnicodeError, ValueError):
        raise ValueError('Invalid question file') from None
    if any(not isinstance(row, dict) or not isinstance(row.get('text'), str) or not row['text'].strip() for row in rows):
        raise ValueError('Invalid question file')
    return rows


def write_rows(path, rows):
    Path(path).write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8', newline='\n')
