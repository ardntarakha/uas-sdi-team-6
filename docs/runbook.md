# Operations runbook

All demonstrations and fault injection use synthetic data. Run fault injection and destructive restore drills only in staging or a disposable test copy.

## Local start (PowerShell)

```powershell
Copy-Item .env.example .env
docker compose up --build -d
Invoke-RestMethod http://localhost:8000/ready
Invoke-RestMethod http://localhost:8000/version
```

The first start creates the SQLite schema and synthetic tool catalog. Docker Desktop must use Linux containers.

## Deploying locally

```powershell
$env:IMAGE_REF = 'ghcr.io/OWNER/REPOSITORY@sha256:DIGEST'
$env:APP_VERSION = 'v1.0.0'
$env:APP_COMMIT = 'FULL_COMMIT_SHA'
./deploy/deploy.ps1 -Environment staging -ImageRef $env:IMAGE_REF -Version $env:APP_VERSION -Commit $env:APP_COMMIT
```

Production demo uses the same command with `-Environment production`, only after approval and with the same image digest. The script uses recreate deployment and checks readiness, version/commit, and a loan-return business smoke transaction. Record measured interruption duration; do not claim zero downtime.

## CI failure drill

On a short-lived branch, add a deliberately failing assertion, push, and confirm `test` fails and no image/deploy job runs. Remove the assertion, push the fix, and retain the failed workflow link plus evidence that production version did not change.

## Controlled 503 and rollback drill

On staging, open `http://localhost:5001` and activate the labeled fault toggle. Send 10 invalid-form POSTs while the toggle is active (the fault is raised before form validation) so the 5% alert is visible in the rolling 100-request alert window. Confirm 503 and request IDs in the responses, JSON logs, and dashboard alert. Turn the fault off, send 100 successful `GET /health` requests, and confirm the rolling alert clears. Record detection time. Roll back using the known-good image digest and its matching version/commit:

```powershell
./deploy/rollback.ps1 -Environment staging -KnownGoodImageRef 'ghcr.io/OWNER/REPOSITORY@sha256:OLD_DIGEST' -Version 'v1.0.0' -Commit 'OLD_FULL_COMMIT_SHA'
```

Record action and verification times, check `/version`, `/ready`, and the transaction smoke. Write a short postmortem. Rollback is an image/configuration redeploy and does not restore SQLite data.

## Backup and restore drill

In staging, create one synthetic loan and record its ID and borrower. Back up after that record exists, so the backup can prove restoration:

```powershell
./deploy/backup-restore.ps1 -Action backup -Environment staging
```

On the disposable staging environment, delete only that recorded loan row. Do not run deletion against production demo. Replace `123` with the recorded numeric loan ID:

```powershell
docker compose --project-name team6-staging -f compose.yaml -f compose.staging.yaml exec -T web python -c "import sqlite3; d=sqlite3.connect('/data/loans.sqlite3'); d.execute('DELETE FROM loans WHERE id=?',(123,)); d.commit(); print('deleted rows:', d.execute('SELECT changes()').fetchone()[0]); d.close()"
```

Restore the backup:

```powershell
./deploy/backup-restore.ps1 -Action restore -Environment staging -BackupFile '.\backups\staging-TIMESTAMP.sqlite3'
Invoke-RestMethod http://localhost:5001/ready
```

The restore script stops the app, checks the backup and restored SQLite integrity, writes into the same named volume, and starts the app. Confirm the removed record is present again and transaction screens work. This is separate from rollback.

## Container recreation/persistence drill

Create a loan in staging and note its ID/name. Redeploy the same known-good digest; the script recreates the container while preserving the named volume:

```powershell
$env:IMAGE_REF = 'ghcr.io/OWNER/REPOSITORY@sha256:DIGEST'
$env:APP_VERSION = 'v1.0.0'
$env:APP_COMMIT = 'FULL_COMMIT_SHA'
./deploy/deploy.ps1 -Environment staging -ImageRef $env:IMAGE_REF -Version $env:APP_VERSION -Commit $env:APP_COMMIT
```

Confirm the loan still appears. Do not add `-v`; removing volumes would invalidate the drill.

## Performance and cost evidence

Run the same 100+ request serial load against baseline and improved versions on the same laptop and environment, with the same seed/database starting state. Save separate JSON files and record commit, version, request count, concurrency, throughput, error rate, P95, CPU/RAM snapshot, and elapsed time:

```powershell
./deploy/benchmark.ps1 -BaseUrl http://localhost:5001 -Count 100 -OutputFile .\baseline.json
# deploy the v1.1.0 improvement, reset to the same test state, then run:
./deploy/benchmark.ps1 -BaseUrl http://localhost:5001 -Count 100 -OutputFile .\after.json
```

The script reports a Docker CPU/RAM snapshot when available. Note that it is a sample, not a time average. Record image size from `docker image inspect`, build duration from Actions, and actual storage footprint. For a local-only setup, report no extra VPS rental and state the laptop/resource requirements; do not invent measurements.

## Release artifacts and evidence checklist

- Create Git tags `v1.0.0` and `v1.1.0`; `/version` must expose version and full commit.
- Save links to PR/commit, workflow, GHCR image digest, staging and production version responses.
- Keep Trivy output and image SBOM/provenance attestations with the run.
- Capture pipeline-failure, fault/alert/rollback, restore, and persistent-volume drills, including before/after evidence and times.
- Keep benchmark JSON, build time, image size, storage size, costs, and team contribution evidence.
