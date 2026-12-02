import json
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from sqlalchemy import select

from app.config import settings
from app.models.admin import AdminAuditLog, AdminUser, JobExecution
from app.models.analytics import AnalyticsRecomputeStatus
from app.models.user import User
from app.services.admin import results, system
from app.services.admin.job_catalog import CATALOG, sync_registry
from app.services.admin.job_recording import end_execution, set_progress, start_execution

NOW = datetime(2026, 11, 30, 3, 42, tzinfo=timezone.utc)


@pytest.fixture
def family(db_session):
    user = User(phone_number="+919000009821", created_at=NOW)
    actor = AdminUser(name="Invented Ops", email="ops@example.test", role="ops", status="active")
    db_session.add_all([user, actor])
    sync_registry(db_session)
    db_session.commit()
    return user, actor


def test_rebuild_family_refused_while_claimed(db_session, family):
    user, actor = family
    assert results.try_claim_recompute(db_session, user.id)
    with pytest.raises(results.RebuildRefused):
        results.rebuild(db_session, actor, scope="family", account_id=user.id, reason="Investigate")


@pytest.mark.parametrize("dispatched", [True, False])
def test_rebuild_records_dispatch_and_releases_failed_claim(db_session, family, monkeypatch, dispatched):
    user, actor = family
    dispatcher = Mock()
    dispatcher.dispatch.return_value = dispatched
    monkeypatch.setattr(results, "_build_dispatcher", lambda: dispatcher)
    started = results.rebuild(db_session, actor, scope="family", account_id=user.id, reason="Investigate")
    assert db_session.get(JobExecution, started.execution_id).job == "analytics-recompute-family"
    assert started.dispatched is dispatched
    dispatcher.dispatch.assert_called_once_with(user.id)
    assert db_session.get(JobExecution, started.execution_id).params == {"account_id": str(user.id)}
    assert (db_session.get(AnalyticsRecomputeStatus, user.id).started_at is not None) is dispatched
    assert db_session.scalar(select(AdminAuditLog)).action == "results.rebuild"


def test_release_only_stuck_claim_and_audits(db_session, family):
    user, actor = family
    row = AnalyticsRecomputeStatus(user_id=user.id, started_at=datetime.now(timezone.utc))
    db_session.add(row)
    db_session.commit()
    with pytest.raises(results.RebuildRefused):
        results.release(db_session, actor, user.id, reason="Investigate")
    row.started_at = NOW - timedelta(minutes=31)
    db_session.commit()
    assert [r.account_id for r in results.stuck_claims(db_session, NOW)] == [user.id]
    results.release(db_session, actor, user.id, reason="Investigate")
    assert row.started_at is None
    assert db_session.scalar(select(AdminAuditLog)).action == "results.release"


def test_progress_validated_and_finished_run_immutable(db_session, family):
    execution = start_execution(db_session, "analytics-recompute-all", triggered_by="cron")
    set_progress(db_session, execution, done=25, failed=1, skipped=2)
    assert db_session.get(JobExecution, execution).counts == {"done":25,"failed":1,"skipped":2}
    for counts in ({"done":True}, {"failed":-1}):
        with pytest.raises(ValueError):
            set_progress(db_session, execution, **counts)
    end_execution(db_session, execution, exit_code=0, output='JOB_SUMMARY {"done":26}')
    with pytest.raises(ValueError):
        set_progress(db_session, execution, done=100)


def test_secrets_report_set_or_missing_only(db_session, monkeypatch):
    for name in system.REQUIRED_SECRETS:
        monkeypatch.setattr(settings, name, "invented-secret")
    monkeypatch.setattr(settings, "auth_guard_secret", "")
    result = system.snapshot(db_session, NOW).model_dump_json()
    assert "invented-secret" not in result
    assert json.loads(result)["secrets"] == {"set_count":len(system.REQUIRED_SECRETS)-1,"total":len(system.REQUIRED_SECRETS),"missing":["AUTH_GUARD_SECRET"]}


@pytest.mark.parametrize("age,alert", [(timedelta(hours=26),False),(timedelta(hours=26,minutes=1),True)])
def test_backup_alert_after_26_hours(db_session, family, age, alert):
    execution = start_execution(db_session, "backup", triggered_by="cron", now=NOW-age)
    end_execution(db_session, execution, exit_code=0, output='JOB_SUMMARY {"bytes":123}', now=NOW-age)
    assert system.snapshot(db_session, NOW).backup.alert is alert


def test_system_latest_failed_backup_and_host_stats(db_session, family):
    for job, status, counts in [("backup",0,{}),("backup",1,{}),("host-stats",0,{"disk_pct":80,"memory_pct":72,"version":"invented","migration":"test"})]:
        execution = start_execution(db_session, job, triggered_by="cron", now=NOW)
        end_execution(db_session, execution, exit_code=status, output="JOB_SUMMARY "+json.dumps(counts), now=NOW)
    snap = system.snapshot(db_session, NOW)
    assert snap.backup.alert and snap.disk.alert and snap.disk.pct == 80
    assert snap.memory.pct == 72 and snap.version == "invented"


def test_catalogue_manual_and_host_schedule():
    specs = {s.name:s for s in CATALOG}
    assert specs["close-stuck-cams-requests"].schedule == "@manual"
    assert specs["host-stats"].schedule == "*/15 * * * *"
    assert specs["host-stats"].argv == ("sh", "/opt/unifolio/deploy/leapswitch/scripts/host-stats.sh")


def test_worker_cannot_run_host_stats_inside_container(db_session, family, monkeypatch):
    from app import worker_server as worker
    execution = start_execution(db_session, "host-stats", triggered_by="admin:invented")
    db_session.commit()
    monkeypatch.setattr(worker, "SessionLocal", lambda:db_session)
    with pytest.raises(results.run_now.RunDenied):
        worker._catalogue_command(worker.WorkerJobRequest(job="host-stats", execution_id=execution))


def test_all_reports_progress_every_25_and_summary(monkeypatch, capsys):
    import scripts.run_analytics_recompute as script
    sessions = Mock()
    sessions.query.return_value.all.return_value = [(i,) for i in range(27)]
    monkeypatch.setattr(script, "SessionLocal", lambda:sessions)
    monkeypatch.setattr(script, "try_claim_recompute", lambda db,uid:uid != 26)
    async def run(uid):
        if uid == 25:
            raise ValueError("invented failure")
    monkeypatch.setattr(script, "_run_one", run)
    progress = Mock()
    monkeypatch.setattr(script, "set_progress", progress)
    monkeypatch.setenv("JOB_EXECUTION_ID", "42")
    coroutine = script._run_all()
    with pytest.raises(StopIteration):
        coroutine.send(None)
    assert progress.call_args_list[0].kwargs == {"done":25,"failed":0,"skipped":0}
    assert progress.call_args_list[-1].kwargs == {"done":25,"failed":1,"skipped":1}
    output = capsys.readouterr().out
    assert 'JOB_SUMMARY {"done": 25, "failed": 1, "skipped": 1}' in output
    assert 'ANALYTICS_RECOMPUTE_ALERT' in output


def test_worker_passes_execution_id_to_subprocess(db_session, family, monkeypatch):
    from app import worker_server as worker
    execution = start_execution(db_session, "analytics-recompute-all", triggered_by="admin:invented")
    body = worker.WorkerJobRequest(job="analytics-recompute-all", execution_id=execution)
    monkeypatch.setattr(worker, "_catalogue_command", lambda body:["python", "invented.py"])
    monkeypatch.setattr(worker, "SessionLocal", lambda:db_session)
    run = Mock(return_value=Mock(returncode=0, stdout="", stderr=""))
    monkeypatch.setattr(worker.subprocess, "run", run)
    worker._run_catalogue_job(body)
    assert run.call_args.kwargs["env"]["JOB_EXECUTION_ID"] == str(execution)


def test_system_cron_requires_an_observed_snapshot(db_session, family, monkeypatch):
    monkeypatch.setattr(system, "drift_report", lambda *args, **kwargs:None)
    assert system.snapshot(db_session, NOW).cron.matches is False


def test_family_execution_completed_by_household_runner(db_session, family, monkeypatch):
    import scripts.run_analytics_recompute as script
    user, actor = family
    execution = start_execution(db_session, "analytics-recompute-family", triggered_by=f"admin:{actor.id}",
                                params={"account_id":str(user.id)})
    db_session.commit()
    monkeypatch.setattr(script, "SessionLocal", lambda:db_session)
    async def done(db, uid):
        pass
    monkeypatch.setattr(script, "recompute_household_analytics", done)
    # The stub awaits no I/O, so the coroutine completes in one step.
    coroutine = script._run_one(user.id)
    with pytest.raises(StopIteration):
        coroutine.send(None)
    row = db_session.get(JobExecution, execution)
    assert row.status == "ok" and row.counts == {"done":1,"failed":0,"skipped":0}
    from app.services.admin.job_recording import last_success_at
    assert last_success_at(db_session, "analytics-recompute-all") is None


def test_failed_dispatch_preserves_newer_claim(db_session, family, monkeypatch):
    user, actor = family
    later = datetime.now(timezone.utc) + timedelta(minutes=1)
    def dispatch(uid):
        db_session.get(AnalyticsRecomputeStatus, uid).started_at = later
        db_session.commit()
        return False
    monkeypatch.setattr(results, "_build_dispatcher", lambda:Mock(dispatch=dispatch))
    results.rebuild(db_session, actor, scope="family", account_id=user.id, reason="Investigate")
    assert db_session.get(AnalyticsRecomputeStatus, user.id).started_at.replace(tzinfo=timezone.utc) == later


def test_rebuild_all_is_audited_as_results_action(db_session, family, monkeypatch):
    _, actor = family
    queued = Mock(return_value=42)
    monkeypatch.setattr(results.run_now, "queue", queued)
    started = results.rebuild(db_session, actor, scope="all", account_id=None, reason="Investigate")
    assert started.execution_id == 42 and started.dispatched
    assert db_session.scalar(select(AdminAuditLog)).action == "results.rebuild"


@pytest.mark.parametrize("reason,role", [(" ","ops"),("Investigate","support")])
def test_rebuild_requires_reason_and_permission(db_session, family, reason, role):
    user, actor = family
    actor.role = role
    db_session.commit()
    with pytest.raises((ValueError, PermissionError)):
        results.rebuild(db_session, actor, scope="family", account_id=user.id, reason=reason)
    assert db_session.get(AnalyticsRecomputeStatus, user.id) is None


def test_release_ends_family_run_and_preserves_daily_success(db_session, family, monkeypatch):
    from app.services.admin.job_recording import last_success_at
    user, actor = family
    monkeypatch.setattr(results, "_build_dispatcher", lambda:Mock(dispatch=Mock(return_value=True)))
    started = results.rebuild(db_session, actor, scope="family", account_id=user.id, reason="Review")
    db_session.get(AnalyticsRecomputeStatus, user.id).started_at = NOW
    db_session.commit()
    results.release(db_session, actor, user.id, reason="Release stale worker")
    row = db_session.get(JobExecution, started.execution_id)
    assert row.status == "failed" and row.ended_at is not None
    assert last_success_at(db_session, "analytics-recompute-all") is None


def test_release_preserves_offset_when_checking_age(db_session, family, monkeypatch):
    user, actor = family
    now = datetime.now(timezone.utc)
    row = AnalyticsRecomputeStatus(user_id=user.id, started_at=now)
    db_session.add(row)
    db_session.commit()
    # Keep the aware value in the identity map, as PostgreSQL would return it.
    row.started_at = (now - timedelta(minutes=5)).astimezone(timezone(-timedelta(hours=5)))
    scalar = db_session.scalar
    monkeypatch.setattr(db_session, "scalar", lambda *a, **kw: row if "analytics_recompute_status" in str(a[0]) else scalar(*a, **kw))
    with pytest.raises(results.RebuildRefused):
        results.release(db_session, actor, user.id, reason="Too recent")


@pytest.mark.parametrize("outcome", ["timeout", "killed"])
def test_worker_ends_family_run_after_process_kill(db_session, family, monkeypatch, outcome):
    from app import worker_server as worker
    user, actor = family
    monkeypatch.setattr(results, "_build_dispatcher", lambda:Mock(dispatch=Mock(return_value=True)))
    started = results.rebuild(db_session, actor, scope="family", account_id=user.id, reason="Review")
    monkeypatch.setattr(worker, "SessionLocal", lambda:db_session)
    if outcome == "timeout":
        monkeypatch.setattr(worker.subprocess, "run", Mock(side_effect=worker.subprocess.TimeoutExpired("recompute", 1)))
    else:
        monkeypatch.setattr(worker.subprocess, "run", Mock(return_value=Mock(returncode=-9, stderr="killed")))
    worker._run_recompute(str(user.id))
    row = db_session.get(JobExecution, started.execution_id)
    assert row.status == "failed" and row.ended_at is not None
