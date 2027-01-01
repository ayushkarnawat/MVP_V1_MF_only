"""One-letter selection and bounded prose from the approved local model file."""
import hashlib
import json
import threading
from pathlib import Path

from app.config import settings
from app.services.admin.degraded import record_degraded
from app.services.mira.checker_client import InternalClient
from app.services.mira.registry import all_skills
from app.services.mira.skill_prompt import pick_prompt, request

MODEL_FILE = Path('/srv/data/mira-models/mira.gguf')
_digests = {}
_digest_lock = threading.Lock()
_hashing = {}


def _version(path):
    stat = path.stat()
    return str(path.resolve()), stat.st_size, stat.st_mtime_ns


def _digest(path):
    version = _version(path)
    with _digest_lock:
        cached = _digests.get(version)
    if cached is not None:
        return version, cached
    with path.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    if _version(path) != version:
        raise ValueError()
    with _digest_lock:
        for old in list(_digests):
            if old[0] == version[0]:
                del _digests[old]
        _digests[version] = digest
    return version, digest


def start_fingerprint(path=MODEL_FILE):
    path = Path(path)
    try:
        version = _version(path)
    except OSError:
        return None     # no file on this server: told when a question wants the model, not at every start
    def prepare():
        try:
            _digest(path)
        except (OSError, ValueError):
            record_degraded('mira', 'model_release', 'model', 'unapproved_file')
        finally:
            with _digest_lock:
                _hashing.pop(version, None)
    with _digest_lock:
        if version in _digests:
            return None
        if version in _hashing:
            return _hashing[version]
        worker = threading.Thread(target=prepare, name='mira-fingerprint', daemon=True)
        _hashing[version] = worker
        worker.start()
        return worker


class ModelClient(InternalClient):
    kind = 'model'

    def __init__(self, *, approved_sha=None, model_file=MODEL_FILE, **kwargs):
        address = kwargs.pop('base_url', None) or settings.mira_model_url
        super().__init__(base_url=address,
                         fingerprint=approved_sha or '', **kwargs)
        self.enabled = self.enabled and bool(address)
        self.approved_sha, self.model_file = approved_sha, Path(model_file)
        self.version, self.digest = None, None
        if self.enabled and approved_sha:
            start_fingerprint(self.model_file)

    def _approved(self):
        if not self.enabled:
            return False
        try:
            version = _version(self.model_file)
            with _digest_lock:
                digest = _digests.get(version)
            if digest is None:
                start_fingerprint(self.model_file)
                return False
            self.version, self.digest = version, digest
            if not self.approved_sha or digest != self.approved_sha:
                raise ValueError()
        except (OSError, ValueError):
            record_degraded('mira', 'model_release', 'model', 'unapproved_file')
            return False
        return True

    def pick(self, text, keys, *, slot=None):
        if not self._approved():
            return None
        known = {entry.key for entry in all_skills()}
        if not keys or any(key not in known for key in keys):
            self.degraded('invalid')
            return None
        # The menu, including its letters, is generated from the registry on every call.
        keys = keys[:26]
        data = request(text, self.page, keys=keys, names=self.names)
        if len(data['text'].split()) < 2:
            self.degraded('empty')
            return None
        menu = {chr(65 + i): key for i, key in enumerate(keys)}
        prompt = pick_prompt(data, keys)
        payload = {'prompt': prompt, 'n_predict': 1, 'temperature': 0, 'cache_prompt': True}
        if slot is not None:
            payload['id_slot'] = slot
        response = self.post('/completion', payload)
        value = response.get('content') if isinstance(response, dict) else None
        if isinstance(value, str) and value.strip() in menu:
            self.succeeded()
            return value.strip()
        if response is not None:
            self.failed('invalid')
        return None

    def reply(self, messages, facts, max_words):
        if not self._approved():
            return
        limit = max(1, min(int(max_words), 150))
        lines = self.stream_lines('/v1/chat/completions', {
            'messages': messages, 'max_tokens': limit * 3, 'temperature': 0, 'stream': True})
        try:
            for line in lines:
                if not line.startswith('data:'):
                    continue
                data = line[5:].strip()
                if data == '[DONE]':
                    self.succeeded()
                    return
                try:
                    choices = json.loads(data)['choices']
                    if not choices:
                        continue
                    piece = choices[0].get('delta', {}).get('content')
                    if piece is not None:
                        if not isinstance(piece, str):
                            raise ValueError()
                        yield piece
                except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                    self.failed('invalid')
                    return
        finally:
            lines.close()


if settings.mira_model_url:
    start_fingerprint()
