from pathlib import Path

import yaml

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


def test_checker_server_is_offline_and_unprivileged():
    folder = ROOT / 'deploy/leapswitch/mira'
    assert (folder / 'Dockerfile.checker').exists(), 'Checker Dockerfile is missing'
    dockerfile = (folder / 'Dockerfile.checker').read_text(encoding='utf-8')
    assert 'USER checker' in dockerfile and 'HEALTHCHECK ' in dockerfile
    source = (folder / 'checker_server.py').read_text(encoding='utf-8')
    assert 'from app' not in source and 'import app.' not in source
    assert 'from_pretrained' not in source and 'urlopen' not in source
