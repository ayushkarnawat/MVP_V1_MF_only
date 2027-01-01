import importlib.util
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[4]


def test_compose_limits_network_and_no_ports():
    data = yaml.safe_load((ROOT / 'deploy/leapswitch/docker-compose.yml').read_text(encoding='utf-8'))
    for name, memory, cpu in [('mira-llm', '4500m', '4.0'), ('mira-checker', '1g', '1.0')]:
        assert name in data['services'], f'{name} is missing'
        service = data['services'][name]
        assert service['mem_limit'] == memory and str(service['cpus']) == cpu
        assert service['networks'] == ['mira_internal'] and data['networks']['mira_internal']['internal']
        assert not service.get('ports') and not service.get('env_file') and not service.get('secrets')
        assert service['read_only'] and service['user']
        assert all('/models:ro' in value for value in service['volumes'])
        assert service.get('healthcheck')
    llm = data['services']['mira-llm']
    assert llm['cpu_shares'] == 128
    assert '--parallel' in llm['command'] and '2' in llm['command']
    assert '--cache-ram' in llm['command'] and '256' in llm['command']
    # Without a size the program reserves room for the model's longest text, far more than this server has.
    assert llm['command'][llm['command'].index('--ctx-size') + 1] == '8192'
    assert '@sha256:' in llm['image'], 'a moving version would change under us'


def test_checker_server_is_offline_and_unprivileged():
    folder = ROOT / 'deploy/leapswitch/mira'
    assert (folder / 'Dockerfile.checker').exists(), 'Checker Dockerfile is missing'
    dockerfile = (folder / 'Dockerfile.checker').read_text(encoding='utf-8')
    assert 'USER checker' in dockerfile and 'HEALTHCHECK ' in dockerfile
    source = (folder / 'checker_server.py').read_text(encoding='utf-8')
    assert 'from app' not in source and 'import app.' not in source
    assert 'from_pretrained' not in source and 'urlopen' not in source


def _server(tmp_path, monkeypatch, *, logits, labels, temperature=None):
    """The real server file, with stand-ins for the two libraries only its container has."""
    folder = tmp_path / 'checker'
    folder.mkdir()
    config = {'id2label': {str(i): label for i, label in enumerate(labels)}}
    if temperature is not None:
        config['mira_temperature'] = temperature
    (folder / 'config.json').write_text(json.dumps(config), encoding='utf-8')
    (folder / 'model.onnx').write_bytes(b'made up')

    class Session:
        def __init__(self, path, options, providers):
            assert providers == ['CPUExecutionProvider'] and options.intra_op_num_threads == 1

        def run(self, names, inputs):
            assert inputs['input_ids'].tolist() == [[0, 5, 2]] and inputs['attention_mask'].tolist() == [[1, 1, 1]]
            return [[logits]]

    tokenizer = SimpleNamespace(no_padding=lambda: None, enable_truncation=lambda size: None,
                                encode=lambda text: SimpleNamespace(ids=[0, 5, 2], attention_mask=[1, 1, 1]))
    monkeypatch.setitem(sys.modules, 'onnxruntime', SimpleNamespace(SessionOptions=SimpleNamespace, InferenceSession=Session))
    monkeypatch.setitem(sys.modules, 'tokenizers', SimpleNamespace(Tokenizer=SimpleNamespace(from_file=lambda path: tokenizer)))
    monkeypatch.setenv('MIRA_CHECKER_DIR', str(folder))
    spec = importlib.util.spec_from_file_location('mira_checker_server', ROOT / 'deploy/leapswitch/mira/checker_server.py')
    server = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server)
    return TestClient(server.app), folder


def _ask(client, *keys):
    return client.post('/top3', json={'text': 'made up', 'page': 'home', 'skills': [{'key': key} for key in keys]})


def test_checker_gives_three_offered_skills_and_never_stretches_their_shares(tmp_path, monkeypatch):
    labels = ['advice', 'fund.risk', 'not_in_domain', 'sips.list', 'tax.lots', 'costs.expense']
    client, folder = _server(tmp_path, monkeypatch, logits=[1, 2, 9, 1.5, 0.5, 0], labels=labels)
    data = _ask(client, 'fund.risk', 'sips.list', 'tax.lots').json()
    assert [key for key, _ in data['top3']] == ['fund.risk', 'sips.list', 'tax.lots']
    assert sum(share for _, share in data['top3']) < 0.01      # it is not about the portfolio: the app must ask
    assert data['outcome'][0] == 'not_in_domain' and data['outcome'][1] > 0.99
    import hashlib
    assert client.get('/health').json()['file_sha256'] == hashlib.sha256((folder / 'model.onnx').read_bytes()).hexdigest()


def test_checker_uses_the_temperature_from_the_tuning_questions(tmp_path, monkeypatch):
    client, _ = _server(tmp_path, monkeypatch, logits=[4, 0], labels=['fund.risk', 'tax.lots'], temperature=2)
    assert _ask(client, 'fund.risk').json()['top3'] == [['fund.risk', pytest.approx(1 / (1 + math.exp(-2)))]]


@pytest.mark.parametrize('break_it', ['missing', 'temperature', 'not_a_number', 'nothing_offered'])
def test_an_unusable_checker_says_unavailable(tmp_path, monkeypatch, break_it):
    client, folder = _server(tmp_path, monkeypatch, labels=['fund.risk', 'tax.lots'],
                             logits=[float('nan') if break_it == 'not_a_number' else 1, 0],
                             temperature=0 if break_it == 'temperature' else None)
    if break_it == 'missing':
        (folder / 'model.onnx').unlink()
    assert _ask(client, 'none.of.ours' if break_it == 'nothing_offered' else 'fund.risk').status_code == 503
    if break_it in ('missing', 'temperature'):
        assert client.get('/health').status_code == 503
