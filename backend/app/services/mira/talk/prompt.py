"""Prompt builder for Mira's language model."""
from pathlib import Path

from app.services.mira.redact import model_text
from app.services.mira.schemas import Lang
from app.services.mira.talk.facts import FactSheet, scrub_names

_INSTRUCTIONS_PATH = Path(__file__).with_name('instructions.md')


def _strip_angle_brackets(text: str) -> str:
    return text.replace('<', '‹').replace('>', '›')


def build_prompt(
    question: str,
    sheet: FactSheet,
    language: Lang,
    *,
    retry_problem: str | None = None,
) -> tuple[list[dict[str, str]], list[str]]:
    """Build the system + single user message and sanitized fact lines for `Writer.reply`."""
    instructions = _INSTRUCTIONS_PATH.read_text(encoding='utf-8')
    scrubbed_question = scrub_names(model_text(question), sheet.child_names, sheet.surnames, language)
    clean_question = _strip_angle_brackets(scrubbed_question)
    fact_lines = [_strip_angle_brackets(model_text(fact.text)) for fact in sheet.facts]

    blocks = [
        f'<language>{language}</language>',
        '<facts>',
        *fact_lines,
        '</facts>',
        f'<user>{clean_question}</user>',
    ]
    if retry_problem:
        blocks.append(f'<retry>{_strip_angle_brackets(retry_problem)}</retry>')

    messages = [
        {'role': 'system', 'content': instructions},
        {'role': 'user', 'content': '\n'.join(blocks)},
    ]
    return messages, fact_lines
