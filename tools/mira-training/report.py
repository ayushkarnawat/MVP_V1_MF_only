"""One page: six gates, with missing evidence treated as failure."""
import argparse
import json
from pathlib import Path

GATES = ('shrink', 'tune', 'exam', 'dangerous', 'reply_check', 'side_by_side')


def passed(scores):
    return all(scores.get('gates', {}).get(key) is True for key in GATES)


def render(scores):
    rows = ['# Mira release gates', '', '| Gate | Result |', '| --- | --- |']
    rows.extend(f'| {key} | {"PASS" if scores.get("gates", {}).get(key) is True else "FAIL"} |' for key in GATES)
    rows.extend(['', 'PASS' if passed(scores) else 'FAIL'])
    return '\n'.join(rows) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scores', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(argv)
    scores = json.loads(args.scores.read_text(encoding='utf-8'))
    args.out.write_text(render(scores), encoding='utf-8', newline='\n')
    print('PASS' if passed(scores) else 'FAIL')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, TypeError):
        raise SystemExit('Could not produce the gate report') from None
