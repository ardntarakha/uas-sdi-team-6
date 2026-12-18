# Operations Runbook

Gunakan data sintetis untuk seluruh demo. Fault injection dan restore yang mengubah record hanya dijalankan pada staging/disposable environment. Jangan menghapus volume database yang sudah ada.

## Menjalankan lokal (PowerShell)

```powershell
Copy-Item .env.example .env
# Ganti SECRET_KEY placeholder dengan nilai acak untuk lokal.
docker compose up --build -d
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/ready
Invoke-RestMethod http://localhost:8000/version
```

Buka `http://localhost:8000`. SQLite berada di named volume. `docker compose down` mempertahankan volume; jangan gunakan `down -v` pada data yang ingin disimpan. Staging dan production demo menerima `FLASK_SECRET_KEY` dari GitHub Environment Secret. Untuk endpoint demo HTTP, `SESSION_COOKIE_SECURE=false`; set ke `true` bila dipasang di belakang HTTPS.

## CI failure drill

Buat branch singkat, tambahkan assertion yang sengaja gagal, lalu buat/update pull request agar trigger `pull_request` berjalan. Pastikan job tes gagal dan build/deploy dilewati. Hapus assertion, kirim perbaikan, dan simpan link run gagal serta bukti versi production tidak berubah.

## Simulasi 503, alert, dan rollback

Pada staging (`http://localhost:5001`), buka Dashboard dan aktifkan tombol berlabel simulasi 503. Buka layar Peminjaman & Pengembalian dan kirim 10 POST peminjaman; fault aktif menghasilkan 503 sebelum validasi form. Pastikan request ID, JSON log, dan alert muncul di Dashboard. Matikan fault, kirim 100 request sukses ke `/health`, lalu pastikan alert bersih.

Periksa log staging:

```powershell
docker compose --project-name team6-staging -f compose.yaml -f compose.staging.yaml logs --tail 100 web
```

Rollback ke image digest yang diketahui baik:

```powershell
./deploy/rollback.ps1 -Environment staging -KnownGoodImageRef 'ghcr.io/OWNER/REPOSITORY@sha256:DIGEST' -Version 'v1.0.0' -Commit 'FULL_COMMIT_SHA'
Invoke-RestMethod http://localhost:5001/ready
Invoke-RestMethod http://localhost:5001/version
```

Catat waktu deteksi, tindakan, verifikasi, serta postmortem singkat. Rollback versi tidak memulihkan data SQLite.

## Backup dan restore data

Pada staging disposable, buat pinjaman sintetis dan catat ID-nya. Buat backup:

```powershell
./deploy/backup-restore.ps1 -Action backup -Environment staging
```

Hapus hanya record uji yang dicatat tadi pada staging, jangan jalankan langkah ini pada production demo. Ganti `123` dengan ID record uji:

```powershell
docker compose --project-name team6-staging -f compose.yaml -f compose.staging.yaml exec -T web python -c "import sqlite3; d=sqlite3.connect('/data/loans.sqlite3'); d.execute('DELETE FROM loans WHERE id=?',(123,)); d.commit(); print('deleted rows:', d.execute('SELECT changes()').fetchone()[0]); d.close()"
```

Restore backup dan periksa readiness serta record yang dipulihkan:

```powershell
./deploy/backup-restore.ps1 -Action restore -Environment staging -BackupFile '.\backups\staging-TIMESTAMP.sqlite3'
Invoke-RestMethod http://localhost:5001/ready
```

Restore script menghentikan service saat restore dan memeriksa integritas SQLite. Ini prosedur terpisah dari rollback image.

## Persistensi setelah container dibuat ulang

Pada staging, buat pinjaman sintetis dan catat ID-nya. Deploy ulang digest yang sama tanpa menghapus volume:

```powershell
$env:IMAGE_REF = 'ghcr.io/OWNER/REPOSITORY@sha256:DIGEST'
$env:APP_VERSION = 'v1.0.0'
$env:APP_COMMIT = 'FULL_COMMIT_SHA'
./deploy/deploy.ps1 -Environment staging -ImageRef $env:IMAGE_REF -Version $env:APP_VERSION -Commit $env:APP_COMMIT
```

Pastikan ID transaksi yang sama masih terlihat. Catat interruption selama strategi recreate.

## Benchmark

Jalankan baseline dan versi perbaikan di mesin, environment, data awal, concurrency, dan request yang sama. Minimal 100 request untuk masing-masing versi:

```powershell
./deploy/benchmark.ps1 -BaseUrl http://localhost:5001 -Environment staging -Count 100 -OutputFile .\baseline.json
# Setelah versi perbaikan tersedia dan data uji disamakan:
./deploy/benchmark.ps1 -BaseUrl http://localhost:5001 -Environment staging -Count 100 -OutputFile .\after.json
```

JSON merekam throughput, error rate, P95, versi/commit, serta satu snapshot CPU/RAM container yang dipilih. Snapshot bukan nilai rata-rata. Catat juga durasi build, ukuran image, ukuran data, biaya aktual, dan spesifikasi laptop.

## Checklist artefak rilis

- Pertahankan tag `v1.0.0`; buat `v1.1.0` hanya untuk commit rilis yang telah disepakati.
- Simpan URL workflow, image GHCR dan digest, versi/commit kedua environment.
- Simpan Trivy report, CycloneDX SBOM, dan BuildKit provenance.
- Simpan bukti CI failure, 503/alert/rollback, backup/restore, dan persistensi.
- Simpan JSON benchmark, waktu build, ukuran image/data, biaya, serta bukti kontribusi tim.
