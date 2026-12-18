# Operations Runbook SoundGear

Gunakan data sintetis. Fault injection dan restore dilakukan hanya di staging. Production demo tidak dipakai untuk uji transaksi atau restore. Jangan menghapus named volume database.

## Peta versi dan port

- localhost:5002 — preview lokal v1.0.0.
- localhost:5003 — preview lokal v1.1.0.
- localhost:5001 — staging, saat ini v1.1.0.
- localhost:5000 — production demo, saat ini v1.1.0 dengan digest yang sama seperti staging.

Untuk menjalankan preview v1.1.0 dari source repository di Windows PowerShell:

    $env:HOST_PORT = '5003'
    $env:APP_VERSION = 'v1.1.0'
    $env:APP_COMMIT = 'a79c1e7a820c983d68683aff4d50341c091629df'
    docker compose --project-name soundgear-v110-preview up --build -d web

Buka http://localhost:5003. Container preview menggunakan volume `soundgear-v110-preview_app-data`, terpisah dari volume staging dan production demo. Jika preview sudah menyala, cukup buka alamatnya. Cara menjalankan tanpa Docker ada di README.

## CI failure drill

Buat branch uji, tambahkan assertion yang sengaja gagal, dan buat pull request. Pastikan job test gagal dan build/deploy dilewati. Setelah bukti dikumpulkan, hapus assertion tersebut dari branch uji. Catat run gagal serta versi environment.

Run terdokumentasi: GitHub Actions 50223839811, job test gagal. Build dan deployment dilewati.

## Fault 503 dan pemulihan

Lakukan hanya di staging, dengan FAULT_INJECTION_ENABLED=true. Aktifkan simulasi dari dashboard staging, kirim POST /ops/smoke, lalu catat status 503, X-Request-ID, log JSON, dan metrik alert. Matikan simulasi dari dashboard setelah sampel terkumpul.

Drill 18 Desember 2026 menghasilkan 10/10 respons HTTP 503 dan alert error rate above 5%. Fault dinonaktifkan. Setelah 100 GET /health menghasilkan HTTP 200 dan POST /ops/smoke menghasilkan HTTP 200, dashboard kembali Normal. Metrics process window bersifat kumulatif sejak container mulai; window alert yang paling banyak memuat 100 sampel dapat pulih lebih dahulu.

Bukti terminal terstruktur:
- docs/evidence/releases/staging-alert-threshold-20261218.txt
- docs/evidence/releases/staging-alert-recovery-20261218.txt

Log staging dapat diperiksa dengan perintah:

    docker compose --project-name team6-staging -f compose.yaml -f compose.staging.yaml logs --tail 100 web

## Rollback image

Rollback mengganti image dengan digest known-good dan tidak mengembalikan database. Contoh rollback staging ke v1.0.0:

    ./deploy/rollback.ps1 -Environment staging -KnownGoodImageRef 'ghcr.io/ardntarakha/uas-sdi-team-6@sha256:d1c50eabc2496f166e2999e98aee1d780c40fe68b89cb1a53ba4005ac8a7f848' -Version 'v1.0.0' -Commit 'cafa73d64b6db493dacbc5730a062fee309ba0ab'

Deploy kembali ke v1.1.0 menggunakan deploy/deploy.ps1 dan digest 8d9e5f7ecbb483e3e01f41461460b829cf00df23ac4715a151cdd78acc518cf8. Skrip memeriksa /ready, /version, dan transaksi smoke. Drill tercatat: rollback 8,89 detik, deploy maju 7,46 detik hingga verifikasi smoke; interval probe readiness pada recreate 1,89 detik dengan polling 100 ms. Interval probe bukan ukuran downtime penuh. Rincian ada di docs/evidence/releases/staging-rollback-drill-20261218.json.

## Backup dan restore

Buat backup staging:

    ./deploy/backup-restore.ps1 -Action backup -Environment staging

Backup saat ini: backups/staging-20261218-220456.sqlite3, 28.672 byte. Proses backup menjalankan SQLite integrity_check.

Pulihkan snapshot yang dipilih:

    ./deploy/backup-restore.ps1 -Action restore -Environment staging -BackupFile '.\backups\staging-20261218-220456.sqlite3'
    Invoke-RestMethod http://localhost:5001/ready
    Invoke-WebRequest http://localhost:5001/loans

Skrip menghentikan aplikasi, menjalankan restore/integrity check dalam helper container, lalu menyalakan ulang aplikasi. Setelah percobaan pertama mengalami masalah akses bind mount OneDrive, skrip diperbarui untuk menyalin backup ke helper container dengan docker cp dan telah berhasil dijalankan ulang. Verifikasi yang tercatat: integrity_check=ok, /ready ready, halaman pinjaman HTTP 200, dan Demo Persistensi ditemukan.

Restore tersebut menerapkan snapshot yang dibuat sesaat sebelumnya; tidak ada record yang dihapus sebelum restore. Ini memverifikasi integritas dan alur pemulihan snapshot, bukan pemulihan record yang sengaja dihapus. Jangan jalankan DELETE pada staging aktif untuk membuat bukti. Skenario kehilangan record memerlukan environment/volume disposable yang terpisah dan prosedur yang telah disiapkan khusus.

## Persistensi setelah recreate

Buat transaksi demo sintetis di staging dan catat identitas record. Deploy ulang digest yang sama tanpa menghapus volume, lalu pastikan record tetap tersedia. Screenshot persistensi yang terkumpul ada di docs/evidence/screenshots/16-persistence-before-recreate.png dan 17-persistence-after-recreate.png.

## Benchmark

Benchmark terbaru menjalankan 100 GET /health dengan concurrency 1 untuk setiap preview lokal. Data JSON berada di docs/evidence/benchmark/benchmark-v1.0.0-current-20261218.json dan benchmark-v1.1.0-current-20261218.json. Satu snapshot CPU/RAM diambil setelah run dan bukan nilai rata-rata. Hasil satu run bersifat indikatif.

- v1.0.0: 100 sukses, 0 error, 115,51 request/detik, P95 11,79 ms.
- v1.1.0: 100 sukses, 0 error, 131,55 request/detik, P95 8,81 ms.

Jalankan benchmark hanya pada URL dan container yang sedang aktif. Untuk preview v1.1.0, ambil container ID dari Compose lalu jalankan script:

    $container = docker compose --project-name soundgear-v110-preview ps -q web
    ./deploy/benchmark.ps1 -BaseUrl 'http://127.0.0.1:5003' -EndpointPath '/health' -Count 100 -Environment local -ContainerName $container

## Status pengumpulan

Screenshot aplikasi dan output render berada di docs/evidence/screenshots/. Data mentah benchmark, release, fault, dan restore berada di docs/evidence/benchmark/ dan docs/evidence/releases/. Alur demo telah dijelaskan dalam laporan final dengan gambar pendukung. Environment production-demo dikonfigurasi untuk meminta persetujuan reviewer aten302 sebelum deployment. Biaya deployment lokal yang tercatat adalah Rp0 untuk sewa VPS; listrik dan internet tidak dihitung.
