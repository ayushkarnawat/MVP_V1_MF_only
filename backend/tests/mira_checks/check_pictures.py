"""T6 check (6d): 50 made-up OCR screens for picture_rows.rows_to_table."""
from __future__ import annotations

import json
import random

from app.services.mira.picture_rows import rows_to_table
from tests.mira_checks.d_cases import SEED, generate_50_screens


def _digits_of(val_str: str) -> str:
    return ''.join(ch for ch in val_str if ch.isdigit())


def test_pictures() -> None:
    rng = random.Random(SEED)
    screens = generate_50_screens(rng)

    failures: list[str] = []
    total_digits = 0
    right_digits = 0
    wrong_unmarked = 0

    for screen in screens:
        table = rows_to_table(screen.lines)
        dumped = json.dumps({'rows': table.rows, 'unclear': table.unclear}, ensure_ascii=False)
        screen_errors: list[str] = []

        for token in screen.sensitive_tokens:
            if token in dumped:
                screen_errors.append(f'sensitive token leaked: {token}')

        if len(table.rows) != len(screen.expected_rows):
            screen_errors.append(f'expected {len(screen.expected_rows)} rows, got {len(table.rows)}')
        else:
            for r_idx, (exp, got) in enumerate(zip(screen.expected_rows, table.rows)):
                if got.get('fund') != exp.fund:
                    screen_errors.append(f'row {r_idx} fund expected {exp.fund!r}, got {got.get("fund")!r}')

                if exp.expect_unsure:
                    is_marked = bool(got.get('unsure')) and (f'row_{r_idx}' in table.unclear) and bool(got.get('unsure_value'))
                    if not is_marked:
                        wrong_unmarked += 1
                        screen_errors.append(f'row {r_idx} wrong/unsure value was not marked unsure')
                    if exp.value is None and got.get('value') is not None:
                        screen_errors.append(f'row {r_idx} has no value on the screen, got {got.get("value")!r}')
                elif exp.value is not None:
                    exp_str = f'{exp.value:.2f}'
                    got_str = got.get('value') or ''
                    if screen.has_profit_col and got_str == '12345.00':
                        screen_errors.append(f'row {r_idx} took profit for value')
                    if screen.has_invested_col and got_str == '80000.00':
                        screen_errors.append(f'row {r_idx} took invested for value')

                    exp_digits = _digits_of(exp_str)
                    got_digits = _digits_of(got_str)
                    total_digits += len(exp_digits)
                    matched = sum(1 for a, b in zip(exp_digits, got_digits) if a == b)
                    right_digits += matched
                    if got_str != exp_str:
                        screen_errors.append(f'row {r_idx} value expected {exp_str!r}, got {got_str!r}')

        if screen_errors:
            failures.append(f'screen {screen.idx}: ' + '; '.join(screen_errors))

    if total_digits == 0 or right_digits * 100 < total_digits * 99:
        failures.append(f'digit accuracy {right_digits}/{total_digits} below 99%')
    if wrong_unmarked > 0:
        failures.append(f'{wrong_unmarked} wrong digits were unmarked')

    assert not failures, f'{len(failures)} failures (showing up to 10):\n' + '\n'.join(failures[:10])
    print(f'pictures: 50 screens, {right_digits} of {total_digits} digits right, {wrong_unmarked} wrong ones unmarked')
