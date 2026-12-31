"""Ask the trained checker with the very code the server runs, so a score here is a score there."""
import importlib.util
import json
from pathlib import Path

SERVER = Path(__file__).resolve().parents[2] / 'deploy/leapswitch/mira/checker_server.py'


def load(folder):
    spec = importlib.util.spec_from_file_location('mira_checker_server', SERVER)
    server = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server)
    return server.Checker(Path(folder))


def best(checker, text):
    """The first answer and its share, skills and outcomes (advice, not_in_domain...) alike."""
    return max(checker.scores(text).items(), key=lambda row: row[1])


def write_temperature(folder, temperature):
    path = Path(folder) / 'config.json'
    config = json.loads(path.read_text(encoding='utf-8'))
    config['mira_temperature'] = temperature
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')
