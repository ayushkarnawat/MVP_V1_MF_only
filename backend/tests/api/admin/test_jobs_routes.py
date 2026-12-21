from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from tests.api.admin.test_today_routes import api


def test_jobs_shape_and_logs_hidden_from_support(api):
    client, engine = api
    assert set(client.get("/admin/api/jobs").json()) == {"summary", "rows", "drift"}
    owner = client.get("/admin/api/jobs/nav-daily/runs").json()
    assert set(owner) == {"rows", "next"} and owner["rows"][0]["log_excerpt"] == "Invented private log"
    with Session(engine) as db:
        db.scalar(select(AdminUser)).role = "support"
        db.commit()
    support = client.get("/admin/api/jobs/nav-daily/runs").json()
    assert "log_excerpt" not in support["rows"][0]
    assert "log_excerpt" not in client.get("/admin/api/job-runs").json()[0]
    assert all(not row["can_run_now"] for row in client.get("/admin/api/jobs").json()["rows"])
