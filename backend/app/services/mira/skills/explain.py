"""Explanations read only reviewed and published library sections."""
from typing import Literal
from app.services.admin.degraded import record_degraded
from app.services.mira.library import find_section
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, SkillResult, scope_for
from app.services.mira.skills.shared import line
from app.services.mira.templates.explain import TEXTS


class TermIn(MemberIn):
    topic: str


@skill(key='explain.term', pack='explain', version=1, inputs=TermIn, consent='mira', card=None,
       covers='Explains an approved library term; no unreviewed text, current tax limits or predictions.',
       examples=(('en', 'What does NAV mean?'), ('en', 'Explain a mutual fund'), ('en', 'What is SIP?'),
                 ('en', 'What is a folio?'), ('en', 'Explain XIRR'), ('en', 'What is an exit load?'),
                 ('en', 'What is TER?'), ('en', 'How do units work?'), ('en', 'Explain a switch'),
                 ('en', 'What is an SWP?'), ('hi-en', 'NAV kya hai?'), ('hi-en', 'SIP samjhao'),
                 ('hi-en', 'Folio ka matlab?'), ('hi-en', 'XIRR kya hota hai?'), ('hi-en', 'TER batao')))
def term(ctx, q):
    return _section(ctx, q, 'explain.term')


def _section(ctx, q, key):
    scope = scope_for(ctx, q)
    section = find_section(ctx.db, q.topic, ctx.language)
    if section is None:
        record_degraded('mira', 'explanation_unavailable', key, 'Approved explanation unavailable')
        return SkillResult((), {}, (line(ctx, TEXTS, 'explain.term.none'),), key, {}, None)
    return SkillResult((Figure('heading', section.heading, 'text', scope.member_name, None, None),
                        Figure('explanation', section.body, 'text', scope.member_name, None, None)),
                       {'sections': ({'name': Figure('name', section.heading, 'text', scope.member_name, None, None),
                                      'explanation': Figure('explanation', section.body, 'text', scope.member_name, None, None)},)},
                       (), key, {}, None)


class CalculationIn(MemberIn):
    topic: Literal['xirr', 'xirr_differs', 'cagr', 'fifo_lots', 'nav', 'ter'] = 'xirr'


class HelpIn(MemberIn):
    page: Literal['statement', 'vault', 'journal', 'gold', 'property', 'contacts']


@skill(key='explain.how_calculated', pack='explain', version=1, inputs=CalculationIn, consent='mira', card=None,
       covers='Explains approved calculation methods, including dates, folios and flows that can make two XIRRs differ; does not assert an unverified cause.',
       examples=(('en', 'How is XIRR calculated?'), ('en', 'Why does my statement show another return?'),
           ('en', 'Why are these two XIRRs different?'), ('en', 'Explain the return working'),
           ('en', 'How is TER worked out?'), ('en', 'How does FIFO work?'), ('en', 'How is CAGR calculated?'),
           ('en', 'Does the price date affect XIRR?'), ('en', 'Do missing folios change the return?'),
           ('en', 'Do payouts change my return?'), ('hi-en', 'XIRR ka hisaab kaise hai?'),
           ('hi-en', 'Statement ka return alag kyun hai?'), ('hi-en', 'CAGR kaise nikalta hai?'),
           ('hi-en', 'FIFO ka hisaab samjhao'), ('hi-en', 'Dono return mein farak kyun hai?')))
def how_calculated(ctx, q):
    return _section(ctx, q, 'explain.how_calculated')


@skill(key='explain.app_help', pack='explain', version=1, inputs=HelpIn, consent='mira', card=None,
       covers='Points to fixed Unifolio pages. Opens a page only and never performs a write or follows an external address.',
       examples=(('en', 'Where do I add a statement?'), ('en', 'Open the Vault'), ('en', 'Where is Journal?'),
           ('en', 'Show the gold page'), ('en', 'Where do I add property?'), ('en', 'Open contacts'),
           ('en', 'Help me find my documents'), ('en', 'Where can I upload a CAS?'), ('en', 'Take me to notes'),
           ('en', 'Where can I track gold?'), ('hi-en', 'Vault kahan hai?'), ('hi-en', 'Statement kahan daalun?'),
           ('hi-en', 'Gold ka page dikhao'), ('hi-en', 'Journal kholo'), ('hi-en', 'Contacts kahan hain?')))
def app_help(ctx, q):
    scope = scope_for(ctx, q)
    routes = {'statement': '/import', 'vault': '/portfolio/mutual-funds/vault',
              'journal': '/portfolio/mutual-funds/journal', 'gold': '/portfolio/gold',
              'property': '/portfolio/real-estate', 'contacts': '/contacts'}
    return SkillResult((), {'links': ({'href': Figure('href', routes[q.page], 'text', scope.member_name, None, None)},)},
                       (), 'explain.app_help', {}, None)
