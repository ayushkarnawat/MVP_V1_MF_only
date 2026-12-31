import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def module(name):
    spec = importlib.util.spec_from_file_location('mira_training_' + name, ROOT / (name + '.py'))
    assert spec and spec.loader
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def write(path, rows):
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    return path


def test_exam_text_is_never_printed(tmp_path, capsys):
    exam = module('exam')
    questions = write(tmp_path / 'exam.jsonl', [{'text': 'Invented private test phrase', 'skill': 'explain.term', 'language': 'en', 'source': 'tester'}])
    output = tmp_path / 'scores.json'
    exam.main(['--exam', str(questions), '--address', 'http://invalid.test', '--out', str(output)],
              predict=lambda row: {'skill': row['skill'], 'asked': False})
    captured = capsys.readouterr()
    assert 'Invented private test phrase' not in captured.out + captured.err + output.read_text()
    assert json.loads(output.read_text())['overall']['correct'] == 1


def test_near_copy_is_removed_and_a_different_question_stays(tmp_path, capsys):
    tool = module('near_copies')
    practice = write(tmp_path / 'practice.jsonl', [{'text': 'Explain the cost of this invented mutual fund'}, {'text': 'Show my property records'}])
    exam = write(tmp_path / 'exam.jsonl', [{'text': 'Explain the costs of this invented mutual fund'}])
    tool.main(['--practice', str(practice), '--exam', str(exam)])
    assert capsys.readouterr().out.splitlines() == ['1', 'dropped rows: 1']
    assert [r['text'] for r in map(json.loads, practice.read_text().splitlines())] == ['Show my property records']


def test_claude_lines_can_be_left_out_with_one_flag(tmp_path):
    tool = module('make_set')
    source = tmp_path / 'sources'
    source.mkdir()
    rows = [{'text': 'Explain NAV', 'skill': 'explain.term', 'language': 'en', 'source': origin} for origin in ('public', 'claude')]
    write(source / 'made_up.jsonl', rows)
    book = tmp_path / 'rules.json'
    book.write_text(json.dumps([{'key': 'explain.term', 'covers': 'terms', 'examples': [['en', 'Explain units']]}]))
    out = tmp_path / 'set.jsonl'
    tool.main(['--in', str(source), '--rulebook', str(book), '--out', str(out), '--exclude-claude'])
    data = [json.loads(line) for line in out.read_text().splitlines()]
    assert {r['source'] for r in data} == {'public', 'pattern'}
    assert all(set(r) == {'text', 'skill', 'language', 'source'} for r in data)


def test_score_counts_asked_and_answered_apart():
    tool = module('exam')
    rows = [{'skill': 'explain.term', 'language': lang, 'source': 'tester'} for lang in ('en', 'en', 'hi-en')]
    replies = [{'skill': 'explain.term', 'asked': False}, {'asked': True}, {'skill': 'wrong', 'asked': False}]
    result = tool.score(rows, replies)
    assert result['overall'] == {'total': 3, 'asked': 1, 'answered': 2, 'correct': 1, 'accuracy': '50', 'ask_rate': '33.33333333333333333333333333'}
    assert result['language']['en']['accuracy'] == '100'
    assert result['skill']['explain.term']['answered'] == 2
    assert result['source']['tester']['correct'] == 1


def test_failed_gate_and_missing_evidence_fail_report():
    tool = module('report')
    gates = {name: True for name in tool.GATES}
    assert tool.passed({'gates': gates})
    gates['exam'] = False
    assert not tool.passed({'gates': gates})
    assert not tool.passed({'gates': {}})


def test_training_uses_local_model_and_fixed_recipe(tmp_path):
    tool = module('train_checker')
    rows = [{'text': 'Explain a made up term', 'skill': 'explain.term', 'language': 'en', 'source': 'public'}]
    seen = {}
    class Tokenizer:
        @classmethod
        def from_pretrained(cls, path, **kw):
            assert kw == {'local_files_only': True}
            return cls()
        def __call__(self, text, **kw):
            return {'input_ids': [1, 2], 'attention_mask': [1, 1]}
        def save_pretrained(self, path):
            seen['tokenizer_saved'] = True
    class Model:
        @classmethod
        def from_pretrained(cls, path, **kw):
            assert kw['local_files_only'] is True
            return cls()
        def save_pretrained(self, path):
            seen['model_saved'] = True
    class Trainer:
        def __init__(self, **kw):
            seen.update(kw)
        def train(self):
            seen['trained'] = True
    from types import SimpleNamespace
    standin = SimpleNamespace(AutoTokenizer=Tokenizer, AutoModelForSequenceClassification=Model,
        TrainingArguments=lambda **kw: kw, Trainer=Trainer, set_seed=lambda seed: seen.update(seed=seed),
        DataCollatorWithPadding=lambda tokenizer: tokenizer)
    tool.train(rows, tmp_path, tmp_path / 'out', 1, transformers_module=standin, optimizer=lambda model: 'made up',
               graphics_card=True)
    assert seen['args']['num_train_epochs'] == 6
    assert seen['args']['learning_rate'] == 0.00003
    assert seen['args']['per_device_train_batch_size'] == 32
    assert seen['args']['bf16'] and not seen['args']['use_cpu'] and seen['optimizers'] == ('made up', None)
    assert seen['trained'] and seen['model_saved'] and seen['tokenizer_saved']


def test_training_tools_stay_out_of_app_image():
    # Resolve every COPY source against the app's build context, including broad copies.
    import shlex
    repo = ROOT.parents[1]
    context = repo / 'backend'
    tools = ROOT.resolve()
    for line in (context / 'Dockerfile').read_text().splitlines():
        if line.startswith(('COPY ', 'ADD ')):
            for source in shlex.split(line)[1:-1]:
                if source.startswith('--'):
                    continue
                resolved = (context / source).resolve()
                assert resolved != tools and resolved not in tools.parents


def test_shrink_exports_and_quantizes_without_model_downloads(tmp_path):
    tool = module('shrink')
    from types import SimpleNamespace
    seen = []
    model_dir = tmp_path / 'trained'
    model_dir.mkdir()
    (model_dir / 'config.json').write_text('{"id2label": {"0": "fund.risk"}}')
    class Tokenizer:
        @classmethod
        def from_pretrained(cls, path, **kwargs):
            assert kwargs == {'local_files_only': True}
            return cls()
        def __call__(self, text, **kwargs):
            return {'input_ids': 'ids', 'attention_mask': 'mask'}
        def save_pretrained(self, path):
            pass
    class Model:
        @classmethod
        def from_pretrained(cls, path, **kwargs):
            assert kwargs == {'local_files_only': True}
            return cls()
        def eval(self):
            return self
    def export(model, inputs, path, **kwargs):
        seen.append(('export', inputs))
        Path(path).write_bytes(b'fake onnx')
    def quantize(src, dst, **kwargs):
        seen.append(('quantize', kwargs['weight_type']))
        Path(dst).write_bytes(b'fake int8 onnx')
    tool.shrink(model_dir, tmp_path / 'small.onnx',
        transformers_module=SimpleNamespace(AutoTokenizer=Tokenizer, AutoModelForSequenceClassification=Model),
        torch_module=SimpleNamespace(onnx=SimpleNamespace(export=export)),
        onnx_module=SimpleNamespace(checker=SimpleNamespace(check_model=lambda path: None)),
        quantization_module=SimpleNamespace(quantize_dynamic=quantize, QuantType=SimpleNamespace(QInt8='int8')))
    assert seen == [('export', ('ids', 'mask')), ('quantize', 'int8')]
    assert (tmp_path / 'small.onnx').read_bytes() == b'fake int8 onnx'
    assert 'fund.risk' in (tmp_path / 'config.json').read_text()


def test_training_command_accepts_the_documented_set_and_seed(tmp_path, monkeypatch):
    tool = module('train_checker')
    dataset = write(tmp_path / 'practice.jsonl', [{'text': 'Explain units', 'skill': 'explain.term', 'language': 'en', 'source': 'public'}])
    local = tmp_path / 'hing-roberta'
    local.mkdir()
    seen = []
    monkeypatch.setattr(tool, 'train', lambda rows, model, out, seed: seen.append((model, out, seed)))
    tool.main(['--set', str(dataset), '--seed', '1'])
    assert seen == [(local, tmp_path / 'checker', 1)]


def test_exam_writes_model_fingerprint_and_report_refuses_mismatch(tmp_path):
    import hashlib
    import pytest
    exam = module('exam')
    report = module('report')
    model = tmp_path / 'model.onnx'
    model.write_bytes(b'fake model bytes')
    other = tmp_path / 'other.onnx'
    other.write_bytes(b'different model bytes')
    questions = write(tmp_path / 'exam.jsonl', [{'text': 'Explain NAV', 'skill': 'explain.term', 'language': 'en', 'source': 'tester'}])
    scores_path = tmp_path / 'scores.json'
    exam.main(['--exam', str(questions), '--address', 'http://invalid.test', '--model', str(model), '--out', str(scores_path)],
              predict=lambda row: {'skill': row['skill'], 'asked': False})
    scores = json.loads(scores_path.read_text())
    assert scores['file_sha256'] == hashlib.sha256(model.read_bytes()).hexdigest()
    scores['gates'] = {key: True for key in report.GATES}
    scores_path.write_text(json.dumps(scores))
    out = tmp_path / 'report.md'
    report.main(['--scores', str(scores_path), '--model', str(model), '--out', str(out)])
    assert 'PASS' in out.read_text()
    with pytest.raises(ValueError):
        report.main(['--scores', str(scores_path), '--model', str(other), '--out', str(out)])


def test_make_set_refuses_exam_as_input_and_drops_near_copies(tmp_path, capsys):
    import pytest
    tool = module('make_set')
    source = tmp_path / 'sources'
    source.mkdir()
    exam = write(source / 'exam.jsonl', [{'text': 'Secret exam question about SIP', 'skill': 'explain.term', 'language': 'en', 'source': 'tester'}])
    book = tmp_path / 'rules.json'
    book.write_text(json.dumps([{'key': 'explain.term', 'covers': 'terms', 'examples': [['en', 'Explain units']]}]))
    out = tmp_path / 'set.jsonl'
    with pytest.raises(ValueError):
        tool.main(['--in', str(source), '--rulebook', str(book), '--out', str(out), '--exam', str(exam)])
    exam_outside = write(tmp_path / 'exam.jsonl', [{'text': 'Secret exam question about SIP', 'skill': 'explain.term', 'language': 'en', 'source': 'tester'}])
    write(source / 'exam.jsonl', [
        {'text': 'Secret exam question about SIPS', 'skill': 'explain.term', 'language': 'en', 'source': 'public'},
        {'text': 'Unrelated practice question', 'skill': 'explain.term', 'language': 'en', 'source': 'public'},
    ])
    tool.main(['--in', str(source), '--rulebook', str(book), '--out', str(out), '--exam', str(exam_outside)])
    captured = capsys.readouterr()
    assert captured.out.splitlines() == ['2', 'dropped rows: 1']
    assert 'Secret exam question' not in captured.out + captured.err
    texts = [json.loads(line)['text'] for line in out.read_text().splitlines()]
    assert texts == ['Unrelated practice question', 'Explain units']


def test_near_copies_keeps_hindi_vowel_signs():
    tool = module('near_copies')
    assert tool.normalized('किताब') == 'किताब'
    assert tool.normalized('किताब') != tool.normalized('कताब')
    assert ' ' not in tool.normalized('किताब')


def test_every_tool_starts():
    """The tools import each other; a circle between them stopped all of them once."""
    import subprocess
    import sys
    for name in ('make_set', 'near_copies', 'exam', 'report', 'train_checker', 'shrink', 'tune'):
        run = subprocess.run([sys.executable, '-X', 'utf8', str(Path(__file__).parents[1] / f'{name}.py'), '--help'],
                             capture_output=True, text=True, timeout=30)
        assert run.returncode == 0, name + run.stderr[-300:]


def test_the_locked_exams_own_columns_and_two_right_answers(tmp_path):
    from rows import read_exam
    exam = module('exam')
    path = write(tmp_path / 'exam.jsonl', [
        {'question': 'Made up one', 'expected': 'fund.risk', 'language': 'English', 'batch': 'first', 'source': 'claude', 'group': 'outside', 'also_right': ['tax.lots']},
        {'question': 'Made up two', 'expected': 'sips.list', 'language': 'Hinglish', 'batch': 'public', 'source': 'public: x', 'group': 'outside', 'also_right': []}])
    result = exam.score(read_exam(path), [{'skill': 'tax.lots', 'asked': False}, {'skill': 'tax.lots', 'asked': False}])
    assert result['overall']['correct'] == 1 and set(result['source']) == {'first', 'public'}
    assert result['language']['hi-en']['correct'] == 0 and result['group']['outside']['total'] == 2


def test_tuning_answers_as_much_as_it_can_while_still_right_often_enough():
    import math
    tool = module('tune')
    def reply(right, share):
        return right, [math.log(share), math.log(1 - share)]
    # Two clear right answers, and one wrong one that must stay a question back.
    replies = [reply(True, 0.93), reply(True, 0.92), reply(False, 0.60)]
    assert tool.counts(replies, 1) == (0, 0)                 # unscaled it would always ask
    temperature, answered, right = tool.choose(replies)
    assert (answered, right) == (2, 2) and temperature < 1
    assert tool.choose([reply(False, 0.99)]) is None         # nothing is right often enough: no number is invented


def test_tuning_writes_the_scale_the_server_reads(tmp_path, monkeypatch, capsys):
    from types import SimpleNamespace
    tool = module('tune')
    (tmp_path / 'config.json').write_text('{"id2label": {"0": "fund.risk", "1": "tax.lots"}}', encoding='utf-8')
    dataset = write(tmp_path / 'tuning.jsonl', [{'text': 'Secret words', 'skill': 'fund.risk', 'language': 'en', 'source': 'public'}])
    monkeypatch.setattr(tool.trained, 'load', lambda folder: SimpleNamespace(scores=lambda text: {'fund.risk': 0.8, 'tax.lots': 0.2}))
    result = tool.main(['--checker', str(tmp_path), '--set', str(dataset)])
    config = json.loads((tmp_path / 'config.json').read_text(encoding='utf-8'))
    assert config['mira_temperature'] == result['temperature'] < 1 and result['answered'] == 1
    assert 'Secret words' not in capsys.readouterr().out
