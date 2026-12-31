"""Join explicitly provided, external question sources. Never prints their text."""
import argparse
import json
from pathlib import Path

from near_copies import close, normalized

SOURCES = {'public', 'tester', 'open_model', 'pattern', 'claude'}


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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--in', dest='folder', required=True, type=Path)
    parser.add_argument('--rulebook', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--exam', type=Path, default=None)
    parser.add_argument('--exclude-claude', action='store_true')
    args = parser.parse_args(argv)
    input_files = sorted(args.folder.glob('*.jsonl'))
    exam_texts = []
    if args.exam is not None:
        exam_path = args.exam.resolve()
        if exam_path == args.out.resolve() or exam_path == args.rulebook.resolve() or any(
            file.resolve() == exam_path for file in input_files
        ):
            raise ValueError('Exam file cannot be used as input')
        exam_texts = [normalized(row['text']) for row in read_rows(args.exam)]
    book = json.loads(args.rulebook.read_text(encoding='utf-8'))
    keys = {entry['key'] for entry in book}
    rows = [row for file in input_files for row in read_rows(file)]
    rows.extend({'text': text, 'skill': entry['key'], 'language': lang, 'source': 'pattern'}
                for entry in book for lang, text in entry['examples'])
    selected, seen = [], set()
    for row in rows:
        if row.get('skill') not in keys or row.get('language') not in {'en', 'hi', 'hi-en'} or row.get('source') not in SOURCES:
            raise ValueError('Invalid training row')
        if args.exclude_claude and row['source'] == 'claude':
            continue
        clean = {key: row[key] for key in ('text', 'skill', 'language', 'source')}
        identity = tuple(clean.values())
        if identity not in seen:
            selected.append(clean)
            seen.add(identity)
    if exam_texts:
        selected = [row for row in selected if not any(close(normalized(row['text']), text) for text in exam_texts)]
    write_rows(args.out, selected)
    print(len(selected))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError):
        raise SystemExit('Could not build the practice set') from None
