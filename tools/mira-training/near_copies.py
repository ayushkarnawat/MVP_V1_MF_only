"""Remove practice near-copies, preserving the exam. Prints a count and the row numbers, never a question."""
import argparse
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from rows import read_rows, write_rows


def normalized(text):
    return ' '.join(''.join(
        c if (c.isalnum() or unicodedata.category(c).startswith('M')) else ' '
        for c in unicodedata.normalize('NFKC', text).casefold()
    ).split())


def close(a, b):
    size = len(a) + len(b)
    matched = sum(block.size for block in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    return size == 0 or matched * 200 >= size * 85


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--practice', type=Path, required=True)
    parser.add_argument('--exam', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.practice.resolve() == args.exam.resolve():
        raise ValueError('Practice and exam must differ')
    rows = read_rows(args.practice)
    exam = [normalized(row['text']) for row in read_rows(args.exam)]
    dropped = {number for number, row in enumerate(rows, 1)
               if any(close(normalized(row['text']), text) for text in exam)}
    write_rows(args.practice, [row for number, row in enumerate(rows, 1) if number not in dropped])
    print(len(dropped))
    if dropped:
        print('dropped rows:', ', '.join(map(str, sorted(dropped))))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError):
        raise SystemExit('Could not compare the question files') from None
