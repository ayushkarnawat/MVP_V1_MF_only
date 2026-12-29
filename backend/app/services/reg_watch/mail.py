from collections import defaultdict
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reg_items import RegItem
from app.services.admin.degraded import record_degraded
from app.services.admin.recipients import alert_recipients
from app.services.auth.email_provider import get_email_provider
from app.services.reg_watch.impact_map import AREAS
from app.services.reg_watch.sources import PAGES

_LABELS = {page.key: page.label for page in PAGES}
_MONTHS = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')


def _date(day: date) -> str:
    return f'{day.day} {_MONTHS[day.month - 1]} {day.year}'


def _plural(source: str) -> str:
    return _LABELS[source] if source == 'incometax_news' else _LABELS[source] + 's'


def _subject(value: str) -> str:
    return ' '.join(value.splitlines())[:200]


def new_item_mail(item: RegItem) -> tuple[str, str]:
    if item.source == 'package':
        return (_subject(f'Rule radar: a newer statement reader is out, {item.title}'),
                'We stay on 1.3.0 until section 5 of the Rule Radar plan is done. A version change alone can lose units.')
    label = _LABELS[item.source]
    source = 'Income Tax' if item.source == 'incometax_news' else label.split()[0]
    heading = (f'Published {_date(item.published)} · {label}' if item.published else label)
    blocks = [f'{item.title}\n{heading}\n{"Open the PDF" if item.pdf_url else "Open the page"}: {item.pdf_url or item.address}']
    if not item.document_text:
        blocks.append('The text of the document could not be read.')
    if item.dates_found:
        blocks.append('Dates in the text\n' + '\n'.join(
            f'{_date(date.fromisoformat(d["date"]))}: “{d["quote"]}”' for d in item.dates_found))
    areas = [area for area in AREAS if area.key in (item.areas or [])]
    if areas:
        blocks.append('Touches in our app\n' + '\n'.join(
            f'{a.touches}. Usually needs: {a.needs[0].lower() + a.needs[1:]}' + ('' if a.needs.endswith('.') else '.')
            for a in areas))
    if item.words:
        blocks.append(('Matched word' if len(item.words) == 1 else 'Matched words') + '\n' + ', '.join(item.words))
    blocks.append('Decide in Admin, Rule radar.')
    return _subject(f'Rule radar: {source}, {item.title}'), '\n\n'.join(blocks)


def many_items_mail(label: str, items: list[RegItem]) -> tuple[str, str]:
    return (_subject(f'Rule radar: {len(items)} new titles from {label}'),
            '\n'.join(f'{item.title}: {item.pdf_url or item.address}' for item in items)
            + '\n\nThe page may have been rebuilt. Decide in Admin, Rule radar.')


def friday_mail(items: list[RegItem]) -> tuple[str, str]:
    title = 'title' if len(items) == 1 else 'titles'
    return (f'Rule radar: {len(items)} SEBI {title} this week that did not match',
            'Nothing to do if they do not concern us.\n\n'
            + '\n'.join(f'{item.title}: {item.address}' for item in items))


def _deliver(db: Session, message: tuple[str, str]) -> None:
    recipients = alert_recipients(db)
    if not recipients:
        record_degraded('rule-radar', 'no_recipients', '')
        raise RuntimeError('Rule radar has no alert recipients')
    subject, body = message
    provider, sent, failed = get_email_provider(), 0, None
    for recipient in recipients:
        try:
            provider.send_email(to=recipient, subject=subject, body=body)
            sent += 1
        except Exception as exc:
            failed = exc
    if failed is not None:
        if not sent:
            raise failed
        # One bad address must not send the others the same mail again on every run.
        record_degraded('rule-radar', 'recipient_failed', '')


def send_waiting(db: Session, now: datetime) -> int:
    waiting = list(db.scalars(select(RegItem).where(
        RegItem.baseline.is_(False), RegItem.emailed_at.is_(None), RegItem.status == 'new').order_by(RegItem.id)))
    groups: dict[str, list[RegItem]] = defaultdict(list)
    for item in waiting:
        if item.words:
            groups[item.source].append(item)
    count = 0
    for source, items in groups.items():
        batches = [items] if len(items) > 5 and source != 'package' else [[item] for item in items]
        for batch in batches:
            message = (many_items_mail(_plural(source), batch) if len(batch) > 5 else new_item_mail(batch[0]))
            _deliver(db, message)
            for item in batch:
                item.emailed_at = now
            db.commit()
            count += len(batch)
    return count


def send_friday(db: Session, now: datetime) -> int:
    items = [item for item in db.scalars(select(RegItem).where(
        RegItem.baseline.is_(False), RegItem.emailed_at.is_(None),
        RegItem.source.in_(('sebi_circulars', 'sebi_master'))).order_by(RegItem.id)) if not item.words]
    if not items:
        return 0
    _deliver(db, friday_mail(items))
    for item in items:
        item.emailed_at = now
    db.commit()
    return len(items)
