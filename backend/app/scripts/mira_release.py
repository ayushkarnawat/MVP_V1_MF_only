"""Export the rulebook and register, approve or roll back tested model artifacts."""
import argparse
import hashlib
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import or_, select

from app.models.admin import AdminUser
from app.models.mira import MiraModelRelease
from app.services.admin.content import authorize

GATES = ('shrink', 'tune', 'exam', 'dangerous', 'reply_check', 'side_by_side')


def rulebook(out):
    from app.services.mira.registry import all_skills
    data = [{'key': entry.key, 'covers': entry.covers, 'examples': entry.examples} for entry in all_skills()]
    Path(out).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8', newline='\n')


def _passed(row):
    scores = row.test_scores
    return (isinstance(scores, dict) and scores.get('file_sha256') == row.file_sha256
            and isinstance(scores.get('gates'), dict)
            and all(scores['gates'].get(key) is True for key in GATES))


def add(db, *, name, file, licence, scores):
    if not name.strip() or not licence.strip() or db.scalar(select(MiraModelRelease.id).where(MiraModelRelease.name == name)):
        raise ValueError('A unique release name and licence are required')
    kind = {'.gguf': 'model', '.onnx': 'checker'}.get(Path(file).suffix.lower())
    if kind is None:
        raise ValueError('A .gguf model or .onnx checker is required')
    with Path(file).open('rb') as artifact:
        digest = hashlib.file_digest(artifact, 'sha256').hexdigest()
    if not isinstance(scores, dict) or scores.get('file_sha256') != digest:
        raise ValueError('Scores must name the tested artifact fingerprint')
    row = MiraModelRelease(name=name, kind=kind, file_sha256=digest, licence=licence,
                           test_scores={key: value for key, value in scores.items() if not key.startswith('_')}, active=False)
    db.add(row)
    db.flush()
    return row


def _locked(db):
    return list(db.scalars(select(MiraModelRelease).order_by(MiraModelRelease.id)
                           .with_for_update().execution_options(populate_existing=True)))


def activate(db, name, *, approved_by):
    if not approved_by or not approved_by.strip():
        raise ValueError('A named approver is required')
    clauses = [AdminUser.name == approved_by, AdminUser.email == approved_by]
    try:
        clauses.append(AdminUser.id == UUID(approved_by))
    except ValueError:
        pass
    actors = list(db.scalars(select(AdminUser).where(or_(*clauses)).execution_options(populate_existing=True)))
    if len(actors) != 1:
        raise ValueError('An unambiguous active approver is required')
    actor = actors[0]
    authorize(actor, 'settings.approve')
    rows = _locked(db)
    target = next((r for r in rows if r.name == name), None)
    if target is None or not _passed(target):
        raise ValueError('All six gates and the tested fingerprint must pass')
    active = [r for r in rows if r.active and r.kind == target.kind]
    if len(active) > 1:
        raise ValueError('Multiple active releases require review')
    if target.active:
        return target
    previous = active[0] if active else None
    target.test_scores = {**target.test_scores, '_previous_release_id': str(previous.id) if previous else None}
    if previous:
        previous.active = False
        db.flush()
    target.active, target.approved_by = True, actor.id
    db.flush()
    return target


def back(db, *, kind='model'):
    if kind not in {'model', 'checker'}:
        raise ValueError('A model or checker kind is required')
    rows = _locked(db)
    active = [r for r in rows if r.active and r.kind == kind]
    if len(active) != 1:
        raise ValueError('One active release is required')
    current = active[0]
    previous = current.test_scores.get('_previous_release_id')
    target = next((r for r in rows if str(r.id) == previous), None)
    if target is None or target.kind != kind or target.approved_by is None or not _passed(target):
        raise ValueError('No previously approved release is available')
    current.active = False
    db.flush()
    target.active = True
    db.flush()
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    export = sub.add_parser('rulebook')
    export.add_argument('--out', type=Path, required=True)
    register = sub.add_parser('add')
    register.add_argument('--name', required=True)
    register.add_argument('--file', type=Path, required=True)
    register.add_argument('--licence', required=True)
    register.add_argument('--scores', type=Path, required=True)
    approve = sub.add_parser('activate')
    approve.add_argument('--name', required=True)
    approve.add_argument('--approved-by', required=True)
    rollback = sub.add_parser('back')
    rollback.add_argument('--kind', choices=('model', 'checker'), default='model')
    args = parser.parse_args(argv)
    if args.command == 'rulebook':
        rulebook(args.out)
        return
    from app.db.session import SessionLocal
    with SessionLocal.begin() as db:
        if args.command == 'add':
            row = add(db, name=args.name, file=args.file, licence=args.licence,
                      scores=json.loads(args.scores.read_text(encoding='utf-8')))
        elif args.command == 'activate':
            row = activate(db, args.name, approved_by=args.approved_by)
        else:
            row = back(db, kind=args.kind)
        print(str(row.id))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, PermissionError):
        raise SystemExit('Model release command refused') from None
