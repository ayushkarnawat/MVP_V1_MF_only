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
        assert prompt.route([('portfolio.total_value', .7)], lambda keys: client.pick('value', keys)).route == 'asked'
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
    text = 'Invented Asha has ₹1,23,456 and 2 cr in ABCDE1234F, member 79c999a4-0315-4ba5-a684-07f14e1e9a36'
    client = checker.CheckerClient(http=http, page='/fund/79c999a4-0315-4ba5-a684-07f14e1e9a36', names=('Invented Asha',))
    client.top3(text)
    model.ModelClient(http=http, model_file=file, approved_sha=sha, names=('Invented Asha',)).pick(text, ['portfolio.total_value'])
    sent = json.dumps(requests)
    for private in ('Asha', '123456', '1,23,456', '2 cr', 'ABCDE1234F', '79c999a4', 'member_id'):
        assert private not in sent
    assert 'covers' in sent and 'examples' in sent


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
            assert client.top3('value') is None
        assert len(calls) == 3
        fake_clock.now = 60
        client.top3('value')
        assert len(calls) == 4


def test_reply_is_bounded_iterator_and_sanitizes_facts(clients):
    _, model, _, file, sha, http, requests, _ = clients
    client = model.ModelClient(http=http, model_file=file, approved_sha=sha, names=('Invented Asha',))
    assert list(client.reply([{'role': 'user', 'content': 'Invented Asha total ₹88,000'}], {'total': '88000'}, 12)) == ['A']
    assert '88000' not in json.dumps(requests)


def test_invalid_responses_also_open_the_breaker(clients):
    checker, _, _, _, _, _, _, _ = clients
    calls = []
    def nonsense(request):
        calls.append(request)
        return httpx.Response(200, json={'top3': 'nonsense'})
    with httpx.Client(transport=httpx.MockTransport(nonsense)) as http:
        client = checker.CheckerClient(http=http)
        for _ in range(4):
            assert client.top3('value') is None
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
