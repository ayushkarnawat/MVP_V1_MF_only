"""The exam on the server: same reader as the app, only totals come out, nothing is saved."""
import json

import pytest

from app.scripts import mira_exam
from app.services.mira.resolve import Slots
from app.services.mira.understand import Understood


def line(question, expected, group='everyday English', previous='', also=()):
    return json.dumps({'question': question, 'expected': expected, 'language': 'English', 'batch': 'first', 'group': group,
                       'previous_question': previous, 'also_right': list(also)})


def run(monkeypatch, capsys, lines, *args, sort=None):
    calls = []
    def stand_in(text, page, **kwargs):
        calls.append(kwargs)
        return sort(text) if sort else Understood('asked', None, Slots(), ask=None)
    monkeypatch.setattr(mira_exam, 'sort_question', stand_in)
    mira_exam.main(list(args), lines=lines)
    out = capsys.readouterr().out
    return json.loads(out), out, calls


def test_right_asked_and_wrong_are_counted_and_no_question_is_printed(monkeypatch, capsys):
    lines = [line('What is my portfolio worth?', 'portfolio.total_value'), line('Should I sell this fund?', 'advice', 'should I'),
             line('Zebra zebra quilt', 'explain.term'), line('List my SIPs', 'tax.lots', also=['sips.list'])]
    result, out, calls = run(monkeypatch, capsys, lines)
    assert result['overall'] == {'questions': 4, 'asked': 1, 'answered': 3, 'right': 3, 'right_pct': '100.0', 'asked_pct': '25.0'}
    assert result['group']['should I']['right'] == 1 and result['seconds_95'] >= 0
    assert 'Zebra' not in out and 'worth' not in out
    assert len(calls) == 1 and calls[0]['checker_on'] is False and calls[0]['model_on'] is False


def test_the_two_files_are_named_by_fingerprint_not_by_a_release(monkeypatch, capsys):
    result, _, calls = run(monkeypatch, capsys, [line('Zebra zebra quilt', 'tax.lots')], '--checker', 'a' * 64, '--model', 'b' * 64,
                           sort=lambda text: Understood('checker', 'tax.lots', Slots()))
    assert calls[0]['checker_sha'] == 'a' * 64 and calls[0]['model_sha'] == 'b' * 64 and calls[0]['checker_on'] and calls[0]['model_on']
    assert result['overall']['right'] == 1 and result['route'] == {'checker': 1}


def test_the_question_before_is_read_first(monkeypatch, capsys):
    result, _, _ = run(monkeypatch, capsys, [line('and for the last 3 months?', 'portfolio.returns', 'follow-up', 'What is my XIRR?')])
    assert result['overall']['asked'] == 0


def test_a_broken_file_shows_no_question(monkeypatch, capsys):
    with pytest.raises(SystemExit) as stop:
        mira_exam.main([], lines=['{"question": "private words"'])
    assert 'private' not in str(stop.value)
