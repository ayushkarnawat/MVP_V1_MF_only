"""Bounded internal HTTP calls. A circuit breaker stores failures, never answers."""
import threading
import time
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from queue import Empty, Queue

import httpx

from app.config import settings
from app.services.admin.degraded import record_degraded
from app.services.mira.skill_prompt import _outcome, request

_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix='mira-http')
_slots = threading.BoundedSemaphore(2)
_breakers = {}
_lock = threading.Lock()
_ANY_FILE = object()     # only for callers that do not know the approved file


class InternalClient:
    kind = 'checker'

    def __init__(self, *, enabled=True, http=None, base_url=None, page='', names=(), clock=time.monotonic,
                 deadline=None, fingerprint=''):
        self.enabled, self.http = enabled, http
        self.base_url = (base_url or settings.mira_checker_url).rstrip('/')
        self.page, self.names, self.clock, self.deadline = page, names, clock, deadline
        # Stand-in transports are isolated; real workers share the breaker per endpoint and release.
        self.breaker_key = (self.kind, self.base_url, fingerprint, http)

    def degraded(self, code):
        record_degraded('mira', self.kind + '_' + code, self.kind, code)

    def failed(self, code):
        with _lock:
            failures = _breakers.get(self.breaker_key, (0, 0))[0] + 1
            _breakers[self.breaker_key] = (failures, self.clock() + 60 if failures >= 3 else 0)
        self.degraded(code)

    def succeeded(self):
        with _lock:
            _breakers[self.breaker_key] = (0, 0)

    def post(self, path, payload):
        if not self.enabled:
            return None
        started = self.clock()
        budget = min(6, self.deadline - started) if self.deadline is not None else 6
        with _lock:
            failures, until = _breakers.get(self.breaker_key, (0, 0))
        if started < until:
            self.degraded('breaker')
            return None
        if budget <= 0 or not _slots.acquire(blocking=False):
            self.degraded('timeout')
            return None
        def send():
            if self.http is not None:
                response = self.http.post(self.base_url + path, json=payload, timeout=budget)
            else:
                with httpx.Client(timeout=budget, trust_env=False) as http:
                    response = http.post(self.base_url + path, json=payload)
            response.raise_for_status()
            return response.json()
        task = _pool.submit(send)
        task.add_done_callback(lambda done: _slots.release())
        try:
            data = task.result(timeout=budget)
            if self.clock() - started > budget:
                raise FutureTimeout()
            return data
        except (FutureTimeout, httpx.TimeoutException):
            code = 'timeout'
        except Exception:
            code = 'failed'
        self.failed(code)
        return None

    def stream_lines(self, path, payload):
        if not self.enabled:
            return
        started = self.clock()
        budget = min(6, self.deadline - started) if self.deadline is not None else 6
        with _lock:
            _, until = _breakers.get(self.breaker_key, (0, 0))
        if started < until:
            self.degraded('breaker')
            return
        if budget <= 0 or not _slots.acquire(blocking=False):
            self.degraded('timeout')
            return
        queue = Queue()
        stopped = threading.Event()
        def send():
            try:
                with ExitStack() as stack:
                    http = self.http or stack.enter_context(httpx.Client(timeout=budget, trust_env=False))
                    response = stack.enter_context(http.stream('POST', self.base_url + path, json=payload, timeout=budget))
                    response.raise_for_status()
                    for line in response.iter_lines():
                        if stopped.is_set():
                            break
                        queue.put(('line', line, self.clock()))
                    queue.put(('done', None, self.clock()))
            except httpx.TimeoutException:
                queue.put(('timeout', None, self.clock()))
            except Exception:
                queue.put(('failed', None, self.clock()))
            finally:
                _slots.release()
        _pool.submit(send)
        try:
            while True:
                try:
                    kind, value, received = queue.get(timeout=max(0, started + budget - self.clock()))
                except Empty:
                    self.failed('timeout')
                    return
                if received >= started + budget:
                    self.failed('timeout')
                    return
                if kind == 'done':
                    self.succeeded()
                    return
                if kind != 'line':
                    self.failed(kind)
                    return
                yield value
                if self.clock() >= started + budget:
                    self.failed('timeout')
                    return
        finally:
            stopped.set()


class CheckerClient(InternalClient):
    outcome = None      # its best answer that is not a skill, of the last question

    def __init__(self, *, approved_sha=_ANY_FILE, **kwargs):
        super().__init__(fingerprint='' if approved_sha is _ANY_FILE else approved_sha or '', **kwargs)
        self.approved_sha = approved_sha

    def top3(self, text):
        self.outcome = None
        if not self.enabled:
            return None
        payload = request(text, self.page, names=self.names)
        if len(payload['text'].split()) < 2:
            self.degraded('empty')
            return None
        data = self.post('/top3', payload)
        try:
            if data is not None and self.approved_sha is not _ANY_FILE and (
                    not self.approved_sha or data.get('file_sha256') != self.approved_sha):
                record_degraded('mira', 'model_release', 'checker', 'unapproved_file')
                return None     # a file nobody approved does not answer; Mira goes on without the checker
            rows = data['top3'] if data is not None else None
            if rows is None:
                return None
            from app.services.mira.registry import all_skills
            known = {entry.key for entry in all_skills()}
            if not isinstance(rows, list) or len(rows) > 3:
                raise ValueError()
            choices = []
            for key, score in rows:
                if (key not in known or key in {choice[0] for choice in choices} or isinstance(score, bool)
                        or not isinstance(score, (int, float)) or not 0 <= score <= 1):
                    raise ValueError()
                choices.append((key, score))
            self.succeeded()
            self.outcome = _outcome(data.get('outcome'))
            return choices
        except (KeyError, TypeError, ValueError):
            self.failed('invalid')
            return None
