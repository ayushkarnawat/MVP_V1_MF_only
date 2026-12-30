"""Route/service parity; Claude runs API tests."""
import asyncio
import copy
from uuid import UUID

from app.api import imports as routes
from app.services.import_.schemas import ImportConfirmRequest, PersonConfirmation
from app.services.import_.service import start_import_session
from tests.services.mira.test_statement_job import world, start


class Tasks:
    def __init__(self):
        self.calls = []

    def add_task(self, function, *args, **kwargs):
        self.calls.append((function, args, kwargs))

    async def __call__(self):
        pass


def test_job_followups_equal_import_and_delete_routes(world, monkeypatch):
    from app.services.import_ import deletion
    monkeypatch.setattr(deletion, 'rebuild_member_snapshots', routes.rebuild_member_snapshots)
    db, user, member, _, statement, engine, _, _, parsed, data = world
    page = asyncio.run(start_import_session(db, user.id, member, copy.deepcopy(parsed),
                                            'invented.pdf', data, client=statement.client))
    normal = Tasks()
    reply = routes.confirm_import_route(ImportConfirmRequest(session_id=page.session_id,
        people=[PersonConfirmation(person_key=person.person_key) for person in page.people]), normal, user, db)
    normal_delete = Tasks()
    routes.delete_household_import(UUID(reply.import_id), normal_delete, 'person', user, db)
    queued = []
    def tasks():
        result = Tasks()
        queued.append(result)
        return result
    monkeypatch.setattr(statement, 'BackgroundTasks', tasks)
    job = engine.confirm(db, user, start(world).id)
    assert queued[0].calls == normal.calls
    engine.undo_job(db, user, job.id)
    assert queued[1].calls == normal_delete.calls
