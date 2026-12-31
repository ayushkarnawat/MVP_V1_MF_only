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


LANGUAGES = {'English': 'en', 'Hinglish': 'hi-en', 'Hindi': 'hi'}


def read_exam(path):
    """The locked exam has its own column names. Any other question file is read as it is."""
    try:
        raw = [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]
        if not raw or not all(isinstance(row, dict) and 'expected' in row for row in raw):
            return read_rows(path)
        return [{'text': row['question'], 'skill': row['expected'], 'language': LANGUAGES[row['language']],
                 'source': row.get('batch') or row['source'], 'group': row.get('group', ''),
                 'also_right': row.get('also_right') or []} for row in raw]
    except (OSError, UnicodeError, ValueError, KeyError):
        raise ValueError('Invalid question file') from None
