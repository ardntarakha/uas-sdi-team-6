# Architecture and UAS acceptance map

## Scope

The simplified application has two business tables in a fresh database: `tools` and `loans`. Catalog entries are seeded. A loan records borrower, tool, quantity, borrow date, due date, and returned status/date. Returning a loan directly changes its status and restores available stock.

The three core screens are Dashboard, Katalog Alat, and Peminjaman & Pengembalian. Login, registration, roles, account management, catalog CRUD, and the multi-step return-request process have been removed from the application. A small CSRF guard remains for browser POST forms; deployment health/smoke endpoints stay machine-accessible.

Existing databases are not rebuilt or dropped. Legacy `users`, `return_requests`, `loans.user_id`, and their rows are left untouched but are no longer read or written by the simplified application. Fresh databases do not create those legacy tables/columns. The `/returns` URL redirects to the combined transaction screen for old links.

## Runtime and deployment

Flask serves the UI, business routes, and operations endpoints. SQLite is at `/data/loans.sqlite3` on a persistent named Docker volume. Staging and production demo use distinct Compose projects, ports, settings, and volumes. The image runs as a non-root user, drops Linux capabilities, and disallows privilege escalation.

```mermaid
flowchart LR
    Browser --> StageApp[Staging Flask]
    Browser --> ProdApp[Production demo Flask]
    StageApp --> StageDB[(Staging SQLite volume)]
    ProdApp --> ProdDB[(Production SQLite volume)]

    subgraph GitHub
        PR[Pull request] --> Tests[Tests]
        Tag[Release tag] --> Tests
        Tests --> Build[Build, scan, SBOM]
        Build --> GHCR[Image and digest]
    end
    GHCR -->|digest| Staging[Staging deployment job]
    Staging --> StageApp
    Staging -->|approval, same digest| Production[Production demo job]
    Production --> ProdApp
```

## Operations and observability

- `/health` checks process health; `/ready` checks SQLite; `/version` returns version/commit; `/metrics` reports the in-memory request window.
- JSON logs include timestamp, service, request ID, route, status, request duration, and SQLite spans linked to the request.
- Metrics retain at most 1000 samples per process. Success rate counts responses below 400; 4xx are not service errors; 5xx are. P95 uses nearest-rank.
- The alert uses the last at most 100 samples, requires at least 10, and fires above 5% 5xx. Metrics are stale if no sample exists or the newest sample is older than 60 seconds.
- Fault injection is available only when `FAULT_INJECTION_ENABLED=true` (staging overlay) and is labeled in the UI.
- Backup/restore, rollback, and benchmark are separate PowerShell procedures under `deploy/`.

## Acceptance traceability

| Requirement | Implementation | Evidence still needed |
|---|---|---|
| Seed catalog, loan, direct return, active-loan list | `/catalog`, `/loans`; SQLite seed and transaction routes | Demo transaction evidence on staging |
| v1.0.0 and v1.1.0 | `/version`; local tag v1.0.0 exists | Release v1.1.0 only after approval; capture version/digest |
| PR test gate and image build | `.github/workflows/release.yml` | GitHub run links and CI failure drill |
| Same artifact in two environments | Workflow passes build digest to both deploy jobs | GHCR digest plus both environment responses |
| Health, readiness, version, metrics | Flask endpoints and dashboard panel | Capture normal and fault-state evidence |
| JSON logs and request correlation | Request middleware and traced SQLite connection | Capture logs during 503 diagnosis |
| Rollback, backup/restore, persistence | PowerShell scripts and named volumes | Run each drill in staging and record before/after |
| Performance and security | Benchmark script; Trivy, CycloneDX, BuildKit SBOM/provenance workflow | Actual matched benchmark JSON and scan artifacts |
| Final report | `docs/final-report-template.md` | Complete with evidence, measured costs, contribution |

The latest local verification passed 18 tests, including direct return, stock rules, CSRF, fault metrics, and preservation of a legacy database schema. A current-source container smoke also passed earlier. GitHub runs, staging/production deployments, fault/recovery drills, and the before/after benchmark have not been performed here.
