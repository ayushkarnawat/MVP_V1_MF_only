import pytest


@pytest.mark.parametrize('text', ['You should sell', 'best fund', 'band kar do', "Papa's money is safe", 'guaranteed'])
def test_blocked_words(text):
    from app.services.mira.guards import guard
    assert guard(text, allowed=None) is False


def test_blocked_word_allowed_only_in_a_rule_made_suggestion():
    from app.services.mira.guards import guard, Suggestion
    assert not guard('You should sell', allowed='You should sell')
    with pytest.raises(ValueError):
        Suggestion.from_rule('invented', 'en')


def test_guard_checks_only_mira_sentences():
    from app.services.mira.guards import guard_blocks
    from app.services.mira.schemas import QuoteBlock, SentenceBlock
    from app.services.mira.templates import say
    quote = QuoteBlock(type='quote', kind='note', plain='best fund', text='best fund', small='Note')
    fixed = say('guard.no_advice', 'en')
    assert guard_blocks([quote, SentenceBlock(type='sentence', plain=fixed, text=fixed)])
    assert not guard_blocks([SentenceBlock(type='sentence', plain='best fund', text='best fund')])


@pytest.mark.parametrize('text', ['I recommend buying this fund', 'आपको यह फंड बेचना चाहिए', 'यह सबसे अच्छा फंड है'])
def test_generated_recommendations_in_both_languages_are_blocked(text):
    from app.services.mira.guards import guard
    assert not guard(text, allowed=None)
