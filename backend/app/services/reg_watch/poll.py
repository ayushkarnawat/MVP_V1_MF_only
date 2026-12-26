from datetime import datetime, timedelta
from typing import NamedTuple

import httpx
from packaging.version import InvalidVersion, Version
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reg_items import RegItem
from app.services.admin.degraded import record_degraded
from app.services.reg_watch.impact_map import areas_for
from app.services.reg_watch.match import match_words
from app.services.reg_watch.read import PageUnreadable, fetch_document, fetch_rows, find_dates
from app.services.reg_watch.sources import PAGES


class PollResult(NamedTuple):
    pages_ok: int
    pages_total: int
    new: int
    emailed: int


async def poll(db: Session, client: httpx.AsyncClient, now: datetime) -> PollResult:
    pages = [page for page in PAGES if page.enabled]
    pages_ok, new = 0, 0
    for page in pages:
        try:
            rows = await fetch_rows(client, page)
        except PageUnreadable as exc:
            record_degraded('rule-radar', exc.kind, page.key)
            continue
        pages_ok += 1
        known = set(db.scalars(select(RegItem.address).where(RegItem.source == page.key)))
        baseline = not known
        if known and not any(row.address in known for row in rows):
            record_degraded('rule-radar', 'no_known_rows', page.key)
        # Addresses are unique across pages as well as within a page.
        all_known = set(db.scalars(select(RegItem.address)))
        db.rollback()  # the reads are done: no open transaction while documents download
        items = []
        for row in rows:
            if row.address in all_known:
                continue
            words = match_words(page.key, row.title)
            item = RegItem(source=page.key, address=row.address, title=row.title, published=row.published,
                           first_seen=now, baseline=baseline, words=words, status='new')
            if words and (not baseline or (row.published is not None and row.published >= (now - timedelta(days=90)).date())):
                doc = await fetch_document(client, row)
                item.pdf_url, item.pages, item.document_text = doc
                item.dates_found = find_dates(doc.text) if doc.text else []
            item.areas = [area.key for area in areas_for(row.title, item.document_text)]
            items.append(item)
            all_known.add(row.address)
        added = 0
        try:
            # Together, after the downloads: a first run cut off half way must stay a first run.
            for item in items:
                try:
                    with db.begin_nested():
                        db.add(item)
                    added += 1
                except Exception:  # one row that cannot be stored must not hold back the others
                    record_degraded('rule-radar', 'not_saved', page.key)
            db.commit()
            new += added
        except Exception:  # nor one page the other pages
            db.rollback()
            record_degraded('rule-radar', 'not_saved', page.key)
            pages_ok -= 1
    return PollResult(pages_ok, len(pages), new, 0)


async def check_package(db: Session, client: httpx.AsyncClient) -> None:
    db.rollback()  # no open transaction while waiting for the site
    try:
        response = await client.get('https://pypi.org/pypi/casparser/json', timeout=30, follow_redirects=False)
        response.raise_for_status()
        version = Version(response.json()['info']['version'])
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        record_degraded('rule-radar', 'package_unreadable', 'casparser')
        return
    if version.is_prerelease or version.is_devrelease:
        return
    known = []
    for address in db.scalars(select(RegItem.address).where(RegItem.source == 'package')):
        try:
            known.append(Version(address.split('==', 1)[1]))
        except (InvalidVersion, IndexError):
            continue
    if known and version <= max(known):
        return
    db.add(RegItem(source='package', address=f'pypi:casparser=={version}', title=f'casparser {version}',
                   baseline=False, status='new', words=['casparser']))
    db.commit()
