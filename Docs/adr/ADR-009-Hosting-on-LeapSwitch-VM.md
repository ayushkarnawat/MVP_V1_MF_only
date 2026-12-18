# ADR-009: Hosting on a single LeapSwitch (CloudPe) VM with Docker Compose, Caddy and cron

**Status:** Accepted (in use for staging). Supersedes ADR-005 (deployment) and the hosting parts of ADR-003 (RDS) and ADR-006 (EventBridge + Fargate) for the running environment. Production hosting is **not decided in the repository** (see Open questions).
**Date decided:** 15 to 16 Oct 2026 (go received 15 Oct; plan v6 of 16 Oct). Staging was live on the VM by 16 Oct, and the redesign site `ls-redesign.unifolio.in` has been the main staging link since 3 Nov 2026.
**Deciders:** Owner, Claude (orchestrator).
**Last verified against code:** 2026-12-18 (`36a7d8f1`, Alembic 0099).

## Context
AWS staging (ECS Fargate, RDS, ALB, NAT, EventBridge) had been built from 8 Sep 2026 (ADR-005, ADR-006) and cost about 7,400 to 9,600 rupees a month even after the Scenario A cuts (decisions.md, 1 Oct 2026). The LeapSwitch plan (`Docs/orchestration/leapswitch-staging-plan.html`, version 6) priced one 4 vCPU, 16 GB VM with a 100 GB data volume at about 3,300 rupees a month before GST. The plan's own scope line reads: "Staging only. Production stays on AWS."

## Decision
1. Run the whole staging stack on **one VM** (`a.gp1.16g`, Mumbai DC3) using **Docker Compose** (`deploy/leapswitch/docker-compose.yml`): `postgres` (PostgreSQL 16, tuned `shared_buffers`, 1 GB `shm_size`), `backend` (uvicorn, 3 workers), `worker` (a second container of the same image that runs `app/worker_server.py` for analytics recomputes, capped at 3 GB and 1 CPU, 3 concurrent jobs), and `caddy`.
2. **Caddy** (`deploy/leapswitch/Caddyfile`) is the only public listener: automatic Let's Encrypt HTTPS, static hosting of the built frontend bundles (main site, redesign site, admin site), reverse proxy of the API to `backend:8000`, request body limit 30 MB, shared security headers.
3. **Scheduled jobs are plain cron** on the VM, each wrapped by `deploy/leapswitch/scripts/run-job.sh` (see ADR-017).
4. **Analytics recompute dispatch** is chosen by `ANALYTICS_DISPATCH_MODE`: `ecs` (default, AWS `RunTask`) or `worker_container` (the VM). Both implementations of `RecomputeDispatcher` live in `backend/app/services/analytics/dispatch.py` (ADR-014).
5. **Object storage** is S3-compatible: with `OBJECT_STORAGE_ENDPOINT_URL` set the app talks to CloudPe object storage (path-style addressing optional); empty means real AWS S3.
6. **Email stays on Amazon SES** and DNS stays on Route 53 (ADR-011); only compute, database, files and the proxy moved.
7. **Backups:** nightly `pg_dump` at 01:00 IST to object storage, 7-day retention, failure email (`scripts/backup.sh`, `restore.sh`).
8. **Deploys** are done by `scripts/deploy.sh` / `deploy-redesign.sh` run on the VM; `scripts/rollback.sh` re-tags the `:previous` backend image. Staging access is by SSH from the owner's laptop, by hostname, never by raw IP (decisions.md, 9 Nov 2026).

## Alternatives considered
- **Mirror AWS with a second VM and a load balancer (Option A in the plan):** rejected in the plan ("reasoning in that section"); cost and no automatic failover benefit for staging.
- **`docker run` per recompute (closest to Fargate):** rated high risk in the plan because the backend would need Docker socket access; the worker container (D2 option 1) was chosen instead.
- **Stay on AWS:** kept, parked and untouched, as the earlier staging path (`infra/`).

## Consequences
- One VM is a single point of failure; there is no automatic failover. The worker container shares one memory ceiling, so one oversized job can OOM-kill every in-flight recompute (documented in the compose file; unlike ECS where each task has its own cap).
- The backend reaches the worker over the compose network, never through the Docker socket.
- Disk is a real constraint (shared volume, large `nav_history`); `check-disk.sh` and `check-memory.sh` run from cron.
- The AWS Terraform in `infra/` (modules: backend, database, dns, ecr, frontend, networking, scheduler, security, storage; envs: staging, marketing) is **retained as the earlier staging path**. It was not changed for the LeapSwitch move; some `backend/app/config.py` settings (`ecs_*`, `aws_region`) exist only for it.
- Several comments in `config.py` still describe production as "Secrets Manager / KMS" (the AWS design). Treat those as the AWS path.

## Open questions
- **Where production will run is not recorded** after the 16 Oct plan ("production stays on AWS"). No production deployment is evidenced in the repository; `config.py` refuses `stub` OTP and email delivery when `ENVIRONMENT=production`. Owner to confirm.
- **Why LeapSwitch was chosen over cheaper AWS settings** beyond the cost comparison and Indian data location: rationale for the Indian egress IP (factsheet bot walls, decisions.md 10 Oct) is partly recorded in `session.md` (16 Oct) but not as a decision.

## Evidence
`decisions.md` 1 Oct 2026 (AWS cost work), 9 Nov 2026 (staging network); `deploy/leapswitch/` (compose, Caddyfile, crontab, scripts, README); `Docs/orchestration/leapswitch-staging-plan.html`; `Docs/orchestration/2026-12-04-staging-deploy-record-mf-release.md`; `backend/app/config.py`.
