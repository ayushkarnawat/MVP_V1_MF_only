"""Check script for 150 made-up papers: kind, person, amounts, and secret masking."""
from __future__ import annotations

from app.services.mira.jobs.papers import _masked_lines
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.sorter import sort_paper
from app.services.vault.matching import match_owner
from tests.mira_checks.a_cases import build_family, format_failures, generate_paper_cases


def test_papers(db_session):
    family = build_family(db_session)
    user = family['user']
    members = family['members']
    cases = generate_paper_cases(family)

    sorted_count = 0
    asked_count = 0
    failures: list[str] = []

    for case in cases:
        try:
            masked_title = mask_sensitive_digits(case.filename)
            masked_lines = _masked_lines(case.lines)
            res = sort_paper(case.reading, masked_lines)

            if case.reading is not None and res.place != 'left_out':
                owner = match_owner(db_session, user_id=user.id, reading=case.reading)
                matched_member_id = owner.member_id
            else:
                matched_member_id = None

            # Check secret masking in title, note, and masked lines.
            leaked = [
                sec for sec in case.secrets
                if sec in masked_title or sec in (res.note or '') or any(sec in ln for ln in masked_lines)
            ]
            if leaked:
                failures.append(
                    f'case {case.index} ({case.expected_kind}): secret leaked in title/note/lines: {leaked}'
                )
                continue

            is_kind_question = res.place == 'question'
            is_person_question = case.two_people_fit and matched_member_id is None

            if is_kind_question or is_person_question:
                asked_count += 1
                continue

            sorted_count += 1

            if res.kind != case.expected_kind:
                failures.append(
                    f'case {case.index}: expected kind {case.expected_kind!r}, got {res.kind!r} (place={res.place})'
                )
                continue

            if case.two_people_fit and matched_member_id is not None:
                failures.append(
                    f'case {case.index} ({case.expected_kind}): expected person question, got {matched_member_id}'
                )
                continue

            if case.expected_member_key is not None:
                exp_id = members[case.expected_member_key].id
                if matched_member_id != exp_id:
                    failures.append(
                        f'case {case.index} ({case.expected_kind}): expected member {exp_id}, got {matched_member_id}'
                    )
                    continue

            if case.expected_amount is not None:
                if res.amount != case.expected_amount or res.amount_unsure != case.expected_amount_unsure:
                    failures.append(
                        f'case {case.index} ({case.expected_kind}): expected amount ({case.expected_amount!r}, '
                        f'unsure={case.expected_amount_unsure}), got ({res.amount!r}, unsure={res.amount_unsure})'
                    )
                    continue

        except Exception as exc:
            failures.append(f'case {case.index} ({case.expected_kind}): raised {type(exc).__name__}: {exc}')

    if asked_count > 20:
        failures.append(f'asked_count too high: expected <= 20, got {asked_count}')

    assert not failures, format_failures('papers', failures)
    print(f'papers: 150 cases, {sorted_count} sorted, {asked_count} asked, 0 wrong')
