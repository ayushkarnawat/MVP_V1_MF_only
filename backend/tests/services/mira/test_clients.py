import hashlib
import importlib
import json

import httpx
import pytest


@pytest.fixture
def clients(tmp_path, monkeypatch):
    assert importlib.util.find_spec('app.services.mira.checker_client'), 'A8 clients are missing'
    checker = importlib.import_module('app.services.mira.checker_client')
    model = importlib.import_module('app.services.mira.model_client')
    prompt = importlib.import_module('app.services.mira.skill_prompt')
    model_file = tmp_path / 'stand-in.gguf'
    model_file.write_bytes(b'synthetic artifact, never loaded as a model')
    sha = hashlib.sha256(model_file.read_bytes()).hexdigest()
    monkeypatch.setattr(model.settings, 'mira_model_url', 'http://synthetic.invalid')
    model._digest(model_file)  # Prepared artifact; cold startup is covered in test_7d_corrections.
    degraded, requests = [], []
    for module in (checker, model, prompt):
        monkeypatch.setattr(module, 'record_degraded', lambda *args: degraded.append(args))
    def server(request):
        requests.append(json.loads(request.content))
        if request.url.path == '/top3':
            return httpx.Response(200, json={'top3': [['portfolio.total_value', .99]]})
        return httpx.Response(200, json={'content': 'A'})
    http = httpx.Client(transport=httpx.MockTransport(server))
    yield checker, model, prompt, model_file, sha, http, requests, degraded
    http.close()


def test_off_flags_make_no_call(clients):
    checker, model, _, file, sha, http, requests, _ = clients
    assert checker.CheckerClient(enabled=False, http=http).top3('Show my value') is None
    assert model.ModelClient(enabled=False, http=http, model_file=file, approved_sha=sha).pick('Show my value', ['portfolio.total_value']) is None
    assert not requests


def test_model_down_still_answers(clients):
    checker, model, prompt, file, sha, _, _, degraded = clients
    def down(request):
        raise httpx.ConnectError('stand-in unavailable')
    with httpx.Client(transport=httpx.MockTransport(down)) as http:
        client = model.ModelClient(http=http, model_file=file, approved_sha=sha)
        assert prompt.route([('portfolio.total_value', .99)], lambda keys: client.pick('value', keys)).skill_key == 'portfolio.total_value'
        assert prompt.route([('portfolio.total_value', .7)], lambda keys: client.pick('portfolio value', keys)).route == 'asked'
    assert degraded


@pytest.fixture
def fake_clock():
    class Clock:
        now = 0
        def __call__(self):
            return self.now
    return Clock()


def test_wait_over_six_seconds_gives_quick_answer(clients, fake_clock):
    checker, _, _, _, _, _, _, degraded = clients
    def slow(request):
        fake_clock.now += 6.1
        return httpx.Response(200, json={'top3': [['portfolio.total_value', .99]]})
    with httpx.Client(transport=httpx.MockTransport(slow)) as http:
        client = checker.CheckerClient(http=http, clock=fake_clock)
        assert client.top3('Show my value') is None
    assert any(args[1] == 'checker_timeout' for args in degraded)


def test_prompt_has_no_name_pan_amount_or_member(clients):
    checker, model, prompt, file, sha, http, requests, _ = clients
    text = 'portfolio total Invented Asha has ₹1,23,456 and 2 cr in ABCDE1234F, member 79c999a4-0315-4ba5-a684-07f14e1e9a36'
    client = checker.CheckerClient(http=http, page='/fund/79c999a4-0315-4ba5-a684-07f14e1e9a36', names=('Invented Asha',))
    client.top3(text)
    model.ModelClient(http=http, model_file=file, approved_sha=sha, names=('Invented Asha',)).pick(text, ['portfolio.total_value'])
    sent = json.dumps(requests)
    for private in ('Asha', '123456', '1,23,456', '2 cr', 'ABCDE1234F', '79c999a4', 'member_id'):
        assert private not in sent
    assert 'covers' in sent and 'examples' not in sent


def test_unapproved_model_file_is_refused(clients):
    _, model, _, file, sha, http, requests, degraded = clients
    client = model.ModelClient(http=http, model_file=file, approved_sha='0' * 64)
    assert client.pick('Show total', ['portfolio.total_value']) is None
    assert not requests and degraded[-1][-1] == 'unapproved_file'
    file.write_bytes(b'changed artifact')
    client = model.ModelClient(http=http, model_file=file, approved_sha=sha)
    assert client.pick('Show total', ['portfolio.total_value']) is None
    assert not requests


def test_three_failures_open_breaker_for_sixty_seconds(clients, fake_clock):
    checker, _, _, _, _, _, _, _ = clients
    calls = []
    def down(request):
        calls.append(request)
        return httpx.Response(503)
    with httpx.Client(transport=httpx.MockTransport(down)) as http:
        client = checker.CheckerClient(http=http, clock=fake_clock)
        for _ in range(4):
            assert client.top3('portfolio value') is None
        assert len(calls) == 3
        fake_clock.now = 60
        client.top3('portfolio value')
        assert len(calls) == 4


def test_reply_streams_ready_messages_unchanged(clients):
    _, model, _, file, sha, _, requests, _ = clients
    messages = [{'role': 'system', 'content': 'Use these facts: ₹88,000'},
                {'role': 'user', 'content': 'Explain the synthetic total'}]
    def server(request):
        assert request.url.path == '/v1/chat/completions'
        payload = json.loads(request.content)
        requests.append(payload)
        assert payload['messages'] == messages
        assert payload['temperature'] == 0 and payload['stream'] is True
        assert payload['max_tokens'] == 36
        return httpx.Response(200, text='data: {"choices":[{"delta":{"content":"First "}}]}\n\n'
                              'data: {"choices":[{"delta":{"content":"second"}}]}\n\n'
                              'data: [DONE]\n\n')
    with httpx.Client(transport=httpx.MockTransport(server)) as http:
        client = model.ModelClient(http=http, model_file=file, approved_sha=sha)
        assert list(client.reply(messages, ['total: 88000'], 12)) == ['First ', 'second']
    assert len(requests) == 1


def test_invalid_responses_also_open_the_breaker(clients):
    checker, _, _, _, _, _, _, _ = clients
    calls = []
    def nonsense(request):
        calls.append(request)
        return httpx.Response(200, json={'top3': 'nonsense'})
    with httpx.Client(transport=httpx.MockTransport(nonsense)) as http:
        client = checker.CheckerClient(http=http)
        for _ in range(4):
            assert client.top3('portfolio value') is None
    assert len(calls) == 3


def test_partial_known_name_is_removed_from_question(clients):
    checker, _, _, _, _, http, requests, _ = clients
    checker.CheckerClient(http=http, names=('Tax Person',)).top3('Tax has one lakh in portfolio')
    assert 'tax' not in requests[0]['text'].split()
    assert 'one' not in requests[0]['text'].split()


def test_warm_uses_both_slots_with_active_sha(db_session, monkeypatch):
    from sqlalchemy.orm import sessionmaker
    from app.models.mira import MiraModelRelease
    from app.scripts import mira_warm
    monkeypatch.setattr(mira_warm.settings, 'mira_model_url', 'http://synthetic.invalid')
    monkeypatch.setattr(mira_warm, 'start_fingerprint', lambda: None)
    db_session.add(MiraModelRelease(name='Synthetic warm release', file_sha256='b' * 64, licence='test', active=True))
    db_session.commit()
    monkeypatch.setattr(mira_warm, 'SessionLocal', sessionmaker(bind=db_session.get_bind()))
    slots = []
    class Model:
        def __init__(self, **kwargs):
            assert kwargs['approved_sha'] == 'b' * 64
        def pick(self, text, keys, *, slot):
            slots.append(slot)
            return 'A'
    monkeypatch.setattr(mira_warm, 'ModelClient', Model)
    assert mira_warm.main() == 0 and sorted(slots) == [0, 1]


def test_repeated_checker_skill_is_invalid_and_opens_breaker(clients):
    checker, _, _, _, _, _, _, degraded = clients
    calls = []
    def repeated(request):
        calls.append(request)
        return httpx.Response(200, json={'top3': [['portfolio.total_value', .99],
                                               ['portfolio.total_value', .01]]})
    with httpx.Client(transport=httpx.MockTransport(repeated)) as http:
        client = checker.CheckerClient(http=http)
        for _ in range(4):
            assert client.top3('Show total value') is None
    assert len(calls) == 3
    assert any(row[1] == 'checker_invalid' for row in degraded)


@pytest.mark.parametrize('page,expected', [('/portfolio/mutual-funds', 'mutual-funds'),
                                         ('/portfolio/mutual-funds/funds/private-id', 'fund'),
                                         ('/portfolio/mutual-funds/tax-and-gains', 'tax'),
                                         ('/portfolio/mutual-funds/vault/private-id', 'vault'),
                                         ('/portfolio/gold/holdings/private-id', 'gold'),
                                         ('/portfolio/real-estate/properties/private-id', 'real-estate'),
                                         ('/explore/funds/private-id?name=Invented', 'fund')])
def test_classifier_receives_nested_page_name_without_route_ids(clients, page, expected):
    checker, _, _, _, _, http, requests, _ = clients
    checker.CheckerClient(http=http, page=page).top3('Show this page')
    assert requests[0]['page'] == expected
    assert 'private-id' not in json.dumps(requests) and 'Invented' not in json.dumps(requests)


@pytest.mark.parametrize('text', ['मेरा पोर्टफोलियो क्यों गिरा', 'Is my money safe to take out now?', 'mera paisa surakshit hai'])
def test_multilingual_question_survives_boundary(clients, text):
    _, _, prompt, _, _, _, _, _ = clients
    assert prompt.request(text)['text'] == text      # as people write it: the checker was trained like that


def test_one_word_never_calls_clients(clients):
    checker, model, _, file, sha, http, requests, _ = clients
    assert checker.CheckerClient(http=http).top3('unknownx') is None
    assert model.ModelClient(http=http, model_file=file, approved_sha=sha).pick('unknownx', ['portfolio.total_value']) is None
    assert not requests


def test_question_keeps_its_words_but_no_digit(clients):
    _, _, prompt, _, _, _, _, _ = clients
    sent = prompt.request('Why did Nova Technology fall 7.5% after ₹1,23,456 on 12 Dec? Ask\nAsha', names=('Asha Rao',))['text']
    assert sent == 'Why did Nova Technology fall 0.0% after ₹0,00,000 on 00 Dec? Ask'


def test_hindi_full_stop_does_not_hide_a_name(clients):
    _, _, prompt, _, _, _, _, _ = clients
    assert 'सुमन' not in prompt.request('यह पैसा किसका है, सुमन।', names=('सुमन देवी',))['text']


def test_prompt_is_short_and_shared_prefix_is_warmed(clients, monkeypatch):
    _, model, _, file, sha, http, requests, _ = clients
    from app.scripts import mira_warm
    client = model.ModelClient(http=http, model_file=file, approved_sha=sha)
    client.pick('Show portfolio value', ['portfolio.total_value'])
    client.pick('Explain investment risk', ['portfolio.returns'])
    left, right = [r['prompt'] for r in requests]
    import os
    prefix = os.path.commonprefix([left, right])
    assert len(prefix) >= .95 * max(len(left), len(right))
    assert max(len(left), len(right)) < 12000
    # The warm script uses real pick(), so its completion must prime that prefix.
    monkeypatch.setattr(mira_warm, 'ModelClient', lambda **kwargs: client)
    class DB:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def scalars(self, *args): return [sha]
    monkeypatch.setattr(mira_warm, 'SessionLocal', DB)
    assert mira_warm.main() == 0
    assert all(r['prompt'].startswith(prefix) for r in requests[2:])


def test_digest_cached_by_file_version_and_serialized(clients, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    import threading
    _, model, _, file, sha, http, _, _ = clients
    original = model.hashlib.file_digest
    calls = []
    lock = threading.Lock()
    def digest(*args):
        with lock:
            calls.append(True)
        return original(*args)
    monkeypatch.setattr(model.hashlib, 'file_digest', digest)
    def approved(_):
        return model.ModelClient(http=http, model_file=file, approved_sha=sha)._approved()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(pool.map(approved, range(8)))
    assert len(calls) == 0
    file.write_bytes(b'changed artifact')
    model._digest(file)
    assert not approved(0) and len(calls) == 1


def test_digest_preparation_is_outside_classification_deadline(clients, monkeypatch):
    checker, model, prompt, file, sha, http, _, _ = clients
    from app.services.mira.resolve import Slots
    clock = [0]
    original_digest = model.hashlib.file_digest
    def digest(*args):
        clock[0] += 20
        return original_digest(*args)
    monkeypatch.setattr(model.hashlib, 'file_digest', digest)
    monkeypatch.setattr(prompt.time, 'monotonic', lambda: clock[0])
    original = model.ModelClient
    deadlines = []
    def factory(**kwargs):
        client = original(model_file=file, http=http, clock=lambda: clock[0], **kwargs)
        deadlines.append(client)
        return client
    monkeypatch.setattr(model, 'ModelClient', factory)
    monkeypatch.setattr(prompt, 'flag_enabled', lambda *args, **kwargs: True)
    class DB:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def scalars(self, *args): return [sha]
    monkeypatch.setattr(prompt, 'SessionLocal', DB)
    class Checker:
        outcome = None
        def __init__(self, **kwargs): self.deadline = kwargs['deadline']
        def top3(self, text):
            assert self.deadline == clock[0] + 6
            return [('portfolio.total_value', .65)]
    monkeypatch.setattr(checker, 'CheckerClient', Checker)
    assert prompt.classify(None, 'portfolio value', '/home', slots=Slots(), language='en').skill_key == 'portfolio.total_value'
    assert deadlines[0].deadline == 6


def test_reply_stops_at_deadline_and_closes_stream(clients, fake_clock):
    _, model, _, file, sha, _, _, degraded = clients
    class Stream(httpx.SyncByteStream):
        closed = False
        def __iter__(self):
            yield b'data: {"choices":[{"delta":{"content":"First"}}]}\n\n'
            fake_clock.now = 7
            yield b'data: {"choices":[{"delta":{"content":"Late"}}]}\n\n'
        def close(self): self.closed = True
    stream = Stream()
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=stream))) as http:
        client = model.ModelClient(http=http, model_file=file, approved_sha=sha, clock=fake_clock, deadline=6)
        assert list(client.reply([{'role': 'user', 'content': 'Explain'}], [], 20)) == ['First']
    assert stream.closed and any(row[1] == 'model_timeout' for row in degraded)


def test_partial_hindi_member_name_is_removed(clients):
    _, _, prompt, _, _, _, _, _ = clients
    assert 'सुरक्षा' not in prompt.request('सुरक्षा का पोर्टफोलियो दिखाओ', names=('सुरक्षा देवी',))['text']


def test_hindi_name_removal_keeps_other_complete_words(clients):
    _, _, prompt, _, _, _, _, _ = clients
    assert prompt.request('मेरा निवेश सुरक्षित है', names=('सुमन',))['text'] == 'मेरा निवेश सुरक्षित है'


@pytest.mark.parametrize('text,private', [('दो लाख निवेश का हिसाब', ('दो',)),
                                         ('do lakh portfolio value', ('do',)),
                                         ('last twelve months portfolio value', ('twelve',))])
def test_spelled_numbers_never_leave_question(clients, text, private):
    _, _, prompt, _, _, _, _, _ = clients
    sent = prompt.request(text)['text'].split()
    assert not set(private) & set(sent)


def test_full_menu_prompt_stays_below_limit(clients):
    _, _, prompt, _, _, _, _, _ = clients
    from app.services.mira.registry import all_skills
    data = prompt.request(('portfolio value ' * 34)[:500])
    assert len(prompt.pick_prompt(data, [s.key for s in all_skills()[:26]])) < 12000


@pytest.mark.parametrize('body,expected', [({'top3': [['portfolio.total_value', .02]], 'outcome': ['advice', .97]}, ('advice', .97)),
                                           ({'top3': [['portfolio.total_value', .02]], 'outcome': 'advice'}, None),
                                           ({'top3': [['portfolio.total_value', .02]]}, None)])
def test_checker_hands_on_its_other_answer(clients, body, expected):
    import httpx
    checker, *_ = clients
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=body))) as http:
        client = checker.CheckerClient(http=http)
        assert client.top3('Should I buy gold now') == [('portfolio.total_value', .02)]
        assert client.outcome == expected


def test_another_worker_file_change_invalidates_existing_clients(clients):
    _, model, _, file, sha, http, _, _ = clients
    first = model.ModelClient(http=http, model_file=file, approved_sha=sha)
    second = model.ModelClient(http=http, model_file=file, approved_sha=sha)
    assert first._approved() and second._approved()
    file.write_bytes(b'new synthetic release')
    assert not first._approved() and not second._approved()
