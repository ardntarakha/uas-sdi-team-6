# Architecture and acceptance map

## Business scope

The application has two business entities: `tools` (seeded catalog) and `loans` (one tool and borrower per loan). Active loan quantities reduce the available quantity; returning a loan changes its status and frees that quantity. There is no account system, external integration, or catalog administration screen.

The three core screens are catalog/summary, loan entry/active loans, and returns/history. Operational URLs (`/health`, `/ready`, `/version`, `/metrics`) are endpoints, not additional application screens.

## Runtime

One Flask process serves Jinja templates, Bootstrap UI, business routes, and operational endpoints. SQLite is stored at `/data/loans.sqlite3`; Compose mounts a persistent named volume. Staging and production demo use distinct Compose project names and volumes. The container runs as a non-root `app` user, drops Linux capabilities, and rejects privilege escalation.

`/health` reports process health, `/ready` checks SQLite, `/version` reports release and commit, and `/metrics` reports the last at most 1000 requests since process start. P95 uses nearest-rank calculation over those samples. 4xx requests are not service errors; 5xx requests are. The alert evaluates the last at most 100 requests and fires when at least 10 samples exist and service errors exceed 5%. Data is stale when no request has been recorded for 60 seconds. JSON logs include request ID, route, status, request duration, SQLite operation spans, and parent request ID.

## UAS acceptance traceability

| Brief requirement | Project artifact / evidence |
|---|---|
| Team 6 minimum business flow | `/`, `/loans`, `/returns`; `tests/test_loans.py` |
| Maximum two business entities, three screens | `app/db.py`, `app/templates/` |
| v1.0.0 and v1.1.0 | Git tags and `/version`; the catalog category filter is the small visible v1.1.0 improvement |
| PR/push checks block a bad release | `.github/workflows/release.yml`, `test` job is required by `build` |
| Image linked to commit/version/digest | OCI labels, GHCR tags, workflow summary and BuildKit provenance |
| Same artifact on staging and production demo | Both deployment jobs use `image@digest` from the single build job |
| Two isolated environments | Compose overlays with project-specific ports, configuration and named volumes |
| Health, ready, version and dashboard metrics | Flask operational endpoints and catalog dashboard |
| Fault, rollback and recovery evidence | Staging fault toggle, `deploy/rollback.ps1`, workflow summaries and runbook |
| Data persists across container recreate | Environment named volumes; verify via runbook drill |
| Backup/restore tested separately from rollback | `app/ops.py`, `deploy/backup-restore.ps1` |
| Baseline and changed-version performance | `deploy/benchmark.ps1`, run at least 100 requests for each release and retain JSON |
| Scan and SBOM | Trivy report workflow artifact; BuildKit SBOM/provenance attestations |

The workflow runner, repository protection, production approval rule, GHCR settings, live deployments, measured timings, costs, and drill results require setup or execution and are not claimed as completed by this repository alone.
