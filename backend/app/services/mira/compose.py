"""Render service figures and approved sentences. No calculation or model prose here."""
from collections import defaultdict
from string import Formatter

from app.services.admin.degraded import record_degraded
from app.services.mira.money_text import show
from app.services.mira.schemas import Block, FigureBlock, MissingBlock, QuoteBlock, SentenceBlock, Row, RowsBlock
from app.services.mira.sentence_slots import SLOTS
from app.services.mira.skills.base import TECHNICAL, Figure, SkillResult
from app.services.mira.templates import say, sentences
from app.services.mira.templates.working import TEXTS as LABELS
from app.services.mira.understand import Understood


def result_sentence_keys(key: str) -> tuple[str, ...]:
    texts = sentences()
    if key in texts:
        return (key,)
    return tuple(k for k in texts if k.startswith(key + '.') and k.rsplit('.', 1)[-1] in
                 ('up', 'down', 'flat', 'ahead', 'behind', 'noticed', 'together', 'none', 'own_case'))


def all_figures(result: SkillResult) -> tuple[Figure, ...]:
    return (*result.figures, *(figure for rows in result.rows.values() for row in rows for figure in row.values()))


def result_sentences(result: SkillResult, language: str, turn_id: str = '') -> list[str]:
    selector = SLOTS.get(result.formula)
    if selector is not None:
        facts = all_figures(result)
        if not facts:
            return []
        return [say(key, language, turn_id=turn_id, **{
                    name: show(value.value, value.unit, language) if isinstance(value, Figure) else value
                    for name, value in slots.items()})
                for key, slots in selector(result, language, facts[0].owner)]
    grouped = defaultdict(list)
    for figure in result.figures:
        grouped[(figure.owner, figure.period)].append(figure)
    texts = sentences()
    rendered = []
    for (owner, period), figures in grouped.items():
        raw = {f.key: f for f in figures}
        slots = {f.key: show(f.value, f.unit, language) for f in figures}
        slots.update(who=owner, period=period or '')
        key = result.formula
        if key == 'portfolio.change_explained' and 'total_change' in raw:
            change = raw['total_change']
            key += '.up' if change.value > 0 else '.down' if change.value < 0 else '.flat'
            slots['change'] = show(abs(change.value), change.unit, language)
        if key == 'portfolio.returns' and 'lifetime_xirr' in slots:
            slots['xirr'] = slots['lifetime_xirr']
        if key not in texts:
            continue
        required = {name for _, name, _, _ in Formatter().parse(texts[key][language][0]) if name}
        if required <= slots.keys():
            rendered.append(say(key, language, turn_id=turn_id, **slots))
    return rendered


def _sentence(text: str) -> SentenceBlock:
    return SentenceBlock(type='sentence', text=text, plain=text.replace('**', ''))


# The two columns a table has room for. Everything else is one tap away, in the receipt.
_COLUMNS = {
    'explore.find': ('ret_3y', 'ter'), 'explore.filter': ('ret_3y', 'ter'), 'explore.compare': ('ret_3y', 'ter'),
    'explore.similar': ('ret_3y', 'ter'), 'explore.category': ('ret_3y', 'ter'), 'explore.holds_stock': ('weight', 'ter'),
    'records.freshness': ('statement_date',), 'records.folio_health': ('detail',),
}
_UNIT_ORDER = {'inr': 0, 'pct': 0, 'units': 0, 'count': 0, 'date': 1}


def _table(formula: str, group, language: str) -> RowsBlock | None:
    found = {}
    for row in group:
        for key, figure in row.items():
            if key not in ('name', 'fund_name') and figure.key not in TECHNICAL:
                found.setdefault(key, figure)
    if not found:
        return None
    wanted = [key for key in _COLUMNS.get(formula, ()) if key in found]
    keys = (wanted or sorted(found, key=lambda key: _UNIT_ORDER.get(found[key].unit, 2)))[:2]
    names = [row.get('name') or row.get('fund_name') for row in group]
    owners = [next(iter(row.values())).owner for row in group]
    several = len(set(owners)) > 1

    def label(name, owner):
        text = show(name.value, name.unit, language) if name else owner
        return text + ' · ' + owner if several and name and text != owner else text

    rows = []
    for row, name, owner in zip(group, names, owners):
        cells = [show(row[key].value, row[key].unit, language) if key in row else '—' for key in keys]
        main = next((row[key] for key in (*keys, *found) if key in row), None)
        period = main.period if main else None
        # The last check (verify.py) reads value and owner here; the screen draws only the label and the cells.
        rows.append(Row(label=label(name, owner), value=show(main.value, main.unit, language) if main else None,
                        sub=owner + (' · ' + period if period else ''), cells=cells))
    heads = [LABELS.get('figure.' + found[key].key) for key in keys]
    plain = '\n'.join(row.label + ': ' + ', '.join(row.cells) for row in rows)
    if len(keys) == 1:
        return RowsBlock(type='rows', style='lines', rows=rows, plain=plain)
    if None in heads:
        record_degraded('mira', 'figure_label_missing', 'compose', 'Approved figure label unavailable')
    head = [LABELS['figure.name'][language][0], *(head[language][0] if head else '' for head in heads)]
    return RowsBlock(type='rows', style='table', head=head, rows=rows, plain=plain)


def compose(ctx, understood: Understood, results: list[SkillResult]) -> list[Block]:
    language = understood.language
    turn_id = getattr(ctx, 'turn_id', '')
    if understood.ask:
        return [_sentence(understood.ask.text)]
    if understood.sentence:
        return [_sentence(say(understood.sentence, language))]
    if understood.distress:
        return [_sentence(say('guard.distress', language))]
    if understood.out_of_domain:
        return [_sentence(say('guard.out_of_domain', language))]
    blocks: list[Block] = []
    if understood.wants_advice:
        blocks.append(_sentence(say('guard.no_advice', language)))
        if results:
            blocks.append(_sentence(say('guard.facts_follow', language)))
    for result in results:
        rendered = result_sentences(result, language, turn_id)
        blocks.extend(_sentence(text) for text in rendered)
        figures = all_figures(result)
        if figures and not rendered:
            record_degraded('mira', 'sentence_missing', 'compose', 'Approved sentence unavailable')
            if result.formula not in SLOTS:
                blocks.append(_sentence(say('talk.fallback', language)))
            else:
                text = say('error.figure_check', language)
                blocks.append(MissingBlock(type='missing', plain=text, title=say('missing.title', language), text=text))
        row_figures = {id(f) for rows in result.rows.values() for row in rows for f in row.values()}
        for figure in result.figures:
            if figure.unit in ('text', 'date') or figure.key in ('change_magnitude', 'gap_magnitude') or id(figure) in row_figures:
                continue
            label = LABELS.get('figure.' + figure.key)
            if label is None:
                record_degraded('mira', 'figure_label_missing', 'compose', 'Approved figure label unavailable')
                text = say('error.figure_check', language)
                blocks.append(MissingBlock(type='missing', plain=text, title=say('missing.title', language), text=text))
                continue
            value = show(figure.value, figure.unit, language)
            caption = label[language][0] + '\n' + figure.owner + (' · ' + figure.period if figure.period else '')
            blocks.append(FigureBlock(type='figure', value=value, tone='plain', caption=caption,
                                      plain=caption + ': ' + value))
        for name, group in result.rows.items():
            if name == 'sections':   # an approved explanation: text to read, not a table
                for row in group:
                    blocks.append(_sentence('**' + str(row['name'].value) + '**'))
                    blocks.append(_sentence(str(row['explanation'].value)))
                continue
            block = _table(result.formula, group, language)
            if block is not None:
                blocks.append(block)
        for quote in result.quotes:
            blocks.append(QuoteBlock(type='quote', plain=quote.text, kind=quote.kind, text=quote.text,
                                     small=quote.small, href=quote.href))
        blocks.extend(result.next)
        for text in result.missing:
            blocks.append(MissingBlock(type='missing', plain=text.replace('**', ''), title=say('missing.title', language), text=text))
        if not figures and not result.missing and not result.quotes:
            blocks.append(_sentence(say('state.empty', language)))
    return blocks
