"""Score a supplied external exam. Only aggregate counters leave this process."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

from make_set import read_rows


def _counts(pairs):
    asked = sum(reply.get('asked') is True for _, reply in pairs)
    answered = len(pairs) - asked
    correct = sum(reply.get('asked') is not True and reply.get('skill') == row['skill'] for row, reply in pairs)
    return {'total': len(pairs), 'asked': asked, 'answered': answered, 'correct': correct,
            'accuracy': str(Decimal(correct) * 100 / answered) if answered else None,
            'ask_rate': str(Decimal(asked) * 100 / len(pairs)) if pairs else None}


def score(rows, replies):
    if len(rows) != len(replies):
        raise ValueError('Incomplete exam')
    pairs = list(zip(rows, replies))
    result = {'overall': _counts(pairs)}
    for field in ('language', 'skill', 'source'):
        result[field] = {key: _counts([(row, reply) for row, reply in pairs if row[field] == key])
                         for key in sorted({row[field] for row in rows})}
    return result


def remote(address, row):
    request = Request(address, json.dumps({'text': row['text'], 'language': row['language']}).encode(),
                      {'Content-Type': 'application/json'}, method='POST')
    # Do not echo response bodies, URLs, questions or an exception's text on failures.
    with urlopen(request, timeout=6) as response:
        result = json.loads(response.read(65536))
    if not isinstance(result, dict) or type(result.get('asked')) is not bool:
        raise ValueError('Invalid exam reply')
    if not result['asked'] and not isinstance(result.get('skill'), str):
        raise ValueError('Invalid exam reply')
    return result


def main(argv=None, *, predict=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exam', type=Path, required=True)
    parser.add_argument('--address', required=True)
    parser.add_argument('--model', type=Path, default=None)
    parser.add_argument('--out', type=Path, default=Path('exam-scores.json'))
    args = parser.parse_args(argv)
    rows = read_rows(args.exam)
    if not rows:
        raise ValueError('Empty exam')
    predict = predict or (lambda row: remote(args.address, row))
    replies = [predict(row) for row in rows]
    result = score(rows, replies)
    result['exam_sha256'] = hashlib.sha256(args.exam.read_bytes()).hexdigest()
    if args.model is not None:
        result['file_sha256'] = hashlib.sha256(args.model.read_bytes()).hexdigest()
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
    print(json.dumps(result['overall']))
    return result


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit('Exam failed; no question text was printed') from None
