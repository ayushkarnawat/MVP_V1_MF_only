"""Offline question checker: one trained model, read from the mounted folder, nothing downloaded."""
import hashlib
import json
import math
import os
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

FOLDER = Path(os.environ.get('MIRA_CHECKER_DIR', '/models/checker'))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
_lock = threading.Lock()
_loaded = None


class Question(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(max_length=500)
    page: str = Field(max_length=40)
    skills: list[dict] = Field(max_length=300)


class Checker:
    """`model.onnx`, `tokenizer.json` and `config.json` as `shrink.py` writes them."""

    def __init__(self, folder):
        import onnxruntime
        from tokenizers import Tokenizer
        config = json.loads((folder / 'config.json').read_text(encoding='utf-8'))
        self.labels = [config['id2label'][str(i)] for i in range(len(config['id2label']))]
        # Set on the tuning questions, so that the app's 0.95 means "right 95 times in 100".
        self.temperature = float(config.get('mira_temperature', 1))
        if not self.labels or not math.isfinite(self.temperature) or self.temperature <= 0:
            raise ValueError('Unusable checker configuration')
        self.tokenizer = Tokenizer.from_file(str(folder / 'tokenizer.json'))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(128)
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1
        options.log_severity_level = 4
        # Read once: the file is about 280 MB and the container has 1 GB.
        self.file_sha256 = _fingerprint(folder / 'model.onnx')
        self.session = onnxruntime.InferenceSession(str(folder / 'model.onnx'), options, providers=['CPUExecutionProvider'])

    def scores(self, text):
        encoded = self.tokenizer.encode(text)
        logits = self.session.run(None, {'input_ids': _batch(encoded.ids), 'attention_mask': _batch(encoded.attention_mask)})[0][0]
        logits = [float(value) / self.temperature for value in logits]
        if len(logits) != len(self.labels) or not all(map(math.isfinite, logits)):
            raise ValueError('Unusable checker answer')
        peak = max(logits)
        weights = [math.exp(value - peak) for value in logits]
        total = sum(weights)
        return {label: weight / total for label, weight in zip(self.labels, weights)}


def _batch(values):
    import numpy
    return numpy.array([values], dtype=numpy.int64)


def _fingerprint(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        while part := file.read(1 << 20):
            digest.update(part)
    return digest.hexdigest()


def checker():
    global _loaded
    with _lock:
        if _loaded is None:
            _loaded = Checker(FOLDER)
        return _loaded


@app.get('/health')
def health():
    try:
        return {'ok': True, 'file_sha256': checker().file_sha256}
    except Exception:
        raise HTTPException(503, 'unavailable') from None


@app.post('/top3')
def top3(body: Question):
    """The best three skills the app offers, each with its share of ALL answers.

    The shares are not stretched to add up to 1: for "what is the weather" every skill stays low, so the app asks.
    `outcome` is the best answer that is not a skill (advice, not_in_domain and the like)."""
    try:
        offered = {skill['key'] for skill in body.skills}
        scores = checker().scores(body.text)
    except Exception:
        raise HTTPException(503, 'unavailable') from None
    ranked = sorted(scores.items(), key=lambda row: -row[1])
    skills = [row for row in ranked if row[0] in offered]
    if not skills:
        raise HTTPException(503, 'unavailable')
    return {'file_sha256': checker().file_sha256, 'top3': skills[:3], 'outcome': next((row for row in ranked if '.' not in row[0]), None)}
