"""Set "sure" and "ask" on the tuning questions. The app answers alone from 0.95, a fixed number.

So the checker's own scale moves instead: the temperature is chosen so that everything at 0.95 or more is right
often enough, while as few questions as possible are asked back. Only counts are printed."""
import argparse
import json
import math
from pathlib import Path

import checker as trained
from rows import read_rows

SURE = 0.95


def counts(replies, temperature):
    """`replies`: (is it right, log shares of every answer) per question."""
    answered = right = 0
    for correct, logs in replies:
        scaled = [value / temperature for value in logs]
        peak = max(scaled)
        if 1 / sum(math.exp(value - peak) for value in scaled) >= SURE:
            answered += 1
            right += correct
    return answered, right


def choose(replies, right_share=0.95):
    """The temperature that answers most while still right often enough, or None when none is."""
    found = None
    for step in range(5, 401):
        temperature = step / 100
        answered, right = counts(replies, temperature)
        if answered and right >= right_share * answered and (found is None or answered > found[1]):
            found = (temperature, answered, right)
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path, required=True)
    parser.add_argument('--set', dest='dataset', type=Path, required=True)
    parser.add_argument('--right', type=float, default=0.95)
    args = parser.parse_args(argv)
    trained.write_temperature(args.checker, 1)
    checker = trained.load(args.checker)
    replies = []
    for row in read_rows(args.dataset):
        shares = checker.scores(row['text'])
        replies.append((max(shares, key=shares.get) == row['skill'], [math.log(max(share, 1e-30)) for share in shares.values()]))
    found = choose(replies, args.right)
    result = {'questions': len(replies), 'right_first': sum(right for right, _ in replies), 'temperature': None}
    if found:
        trained.write_temperature(args.checker, found[0])
        result.update(temperature=found[0], answered=found[1], right_when_answered=found[2])
    print(json.dumps(result))
    return result


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit('Tuning failed; no question text was printed') from None
