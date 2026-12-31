"""Offline, exported linear text checker. The artifact supplies classes and weights."""
import hashlib
import json
import math
import os
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

MODEL = Path(os.environ.get('MIRA_CHECKER_FILE', '/models/checker.json'))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Question(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(max_length=500)
    page: str = Field(max_length=40)
    skills: list[dict] = Field(max_length=300)


@app.get('/health')
def health():
    if not MODEL.is_file():
        raise HTTPException(503, 'unavailable')
    return {'ok': True, 'file_sha256': hashlib.sha256(MODEL.read_bytes()).hexdigest()}


@app.post('/top3')
def top3(body: Question):
    try:
        artifact = json.loads(MODEL.read_text(encoding='utf-8'))
        keys = {s['key'] for s in body.skills}
        words = set(re.findall(r'\w+', body.text.casefold()))
        rows = [(row['key'], sum(row['weights'].get(w, 0) for w in words) + row.get('bias', 0))
                for row in artifact['classes'] if row['key'] in keys]
        if not rows or not all(math.isfinite(score) for _, score in rows):
            raise ValueError()
        peak = max(score for _, score in rows)
        total = sum(math.exp(score - peak) for _, score in rows)
        return {'top3': sorted([(key, math.exp(score - peak) / total) for key, score in rows],
                               key=lambda row: -row[1])[:3]}
    except (OSError, KeyError, TypeError, ValueError):
        raise HTTPException(503, 'unavailable') from None
