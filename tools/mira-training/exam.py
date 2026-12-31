"""Score a supplied external exam. Only aggregate counters leave this process."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

from rows import read_exam


def _right(row, reply):
    return reply.get('asked') is not True and reply.get('skill') in (row['skill'], *row.get('also_right', ()))


def _counts(pairs):
    asked = sum(reply.get('asked') is True for _, reply in pairs)
    answered = len(pairs) - asked
    correct = sum(_right(row, reply) for row, reply in pairs)
    return {'total': len(pairs), 'asked': asked, 'answered': answered, 'correct': correct,
            'accuracy': str(Decimal(correct) * 100 / answered) if answered else None,
            'ask_rate': str(Decimal(asked) * 100 / len(pairs)) if pairs else None}


def score(rows, replies):
    if len(rows) != len(replies):
        raise ValueError('Incomplete exam')
    pairs = list(zip(rows, replies))
    result = {'overall': _counts(pairs)}
    for field in ('language', 'skill', 'source', 'group'):
        result[field] = {key: _counts([(row, reply) for row, reply in pairs if row.get(field, '') == key])
                         for key in sorted({row.get(field, '') for row in rows})}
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


def local(folder):
    """The trained checker alone, on this computer: it answers from 0.95 and asks below it, as the app does."""
    import checker as trained
    from tune import SURE
    checker = trained.load(folder)

    def predict(row):
        key, share = trained.best(checker, row['text'])
        return {'skill': key, 'asked': share < SURE}
    return predict


def main(argv=None, *, predict=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exam', type=Path, required=True)
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument('--address')
    where.add_argument('--checker', type=Path)
    parser.add_argument('--model', type=Path, default=None)
    parser.add_argument('--out', type=Path, default=Path('exam-scores.json'))
    args = parser.parse_args(argv)
    rows = read_exam(args.exam)
    if not rows:
        raise ValueError('Empty exam')
    if args.checker and args.model is None:
        args.model = args.checker / 'model.onnx'
    predict = predict or (local(args.checker) if args.checker else lambda row: remote(args.address, row))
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
