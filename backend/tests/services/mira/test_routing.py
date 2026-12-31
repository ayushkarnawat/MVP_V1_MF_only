import importlib

import pytest


@pytest.fixture
def routing(monkeypatch):
    assert importlib.util.find_spec('app.services.mira.skill_prompt'), 'A8 routing is missing'
    module = importlib.import_module('app.services.mira.skill_prompt')
    monkeypatch.setattr(module, 'record_degraded', lambda *args: None)
    return module


TOP = [('portfolio.total_value', .65), ('portfolio.returns', .25), ('sips.list', .1)]


def test_checker_off_shows_did_you_mean(routing):
    result = routing.route(None, 'A')
    assert result.route == 'asked' and result.ask and len(result.options) == 1
    assert result.skill_key is None


def test_model_answer_outside_top_three_asks(routing):
    result = routing.route(TOP, 'Z')
    assert result.route == 'asked' and len(result.options) == 3 and result.skill_key is None


def test_garbage_letter_asks(routing):
    assert routing.route(TOP, 'A because it is best').route == 'asked'


def test_sure_checker_needs_no_model(routing):
    def fail(keys):
        pytest.fail('Sure checker called the model')
    assert routing.route([('portfolio.total_value', .95)], fail).skill_key == 'portfolio.total_value'
    assert routing.route([('portfolio.total_value', .949)], None).route == 'asked'


def test_uncertain_model_must_agree_with_checker(routing):
    result = routing.route(TOP, 'B')
    assert result.route == 'asked' and result.skill_key is None
    assert result.ask.text == 'Did you mean this?'
    assert result.options[0].key == 'portfolio.returns' and len(result.options) == 2


@pytest.mark.parametrize('score,selected,route', [(.59, 'A', 'asked'), (.6, 'A', 'model'), (.8, 'B', 'asked')])
def test_uncertain_choice_needs_yes_unless_first_checker_agrees(routing, score, selected, route):
    result = routing.route([('portfolio.total_value', score), ('portfolio.returns', .2)], selected)
    assert result.route == route


def test_invalid_scores_and_unknown_keys_are_not_executable(routing):
    result = routing.route([('not.a.skill', 1), ('portfolio.total_value', float('nan'))], 'A')
    assert result.route == 'asked' and result.skill_key is None


def test_checker_off_menu_can_include_later_registry_skills(routing):
    from app.services.mira.registry import all_skills
    entry = all_skills()[-1]
    result = routing.route(None, 'A', candidates=[entry.key])
    assert result.options[0].key == entry.key
    assert entry.key in routing.candidates(entry.covers, '/home')
