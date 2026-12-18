# Catatan Validasi dan Bukti SoundGear

Pembaruan bukti: 18 Desember 2026. Rilis, hasil benchmark, operasi staging, dan screenshot pada catatan ini dirujuk ke artefak sumber di repository.

## Rilis dan environment

| Rilis | Commit | Digest image | Ukuran image |
|---|---|---|---:|
| v1.0.0 | cafa73d64b6db493dacbc5730a062fee309ba0ab | sha256:d1c50eabc2496f166e2999e98aee1d780c40fe68b89cb1a53ba4005ac8a7f848 | 195.425.137 byte |
| v1.1.0 | a79c1e7a820c983d68683aff4d50341c091629df | sha256:8d9e5f7ecbb483e3e01f41461460b829cf00df23ac4715a151cdd78acc518cf8 | 195.454.752 byte |

v1.0.0 menyediakan katalog, stok, peminjaman aktif, dan pengembalian. v1.1.0 menambahkan filter kategori/status, deskripsi instrumen, serta perbaikan tampilan foto. Tidak ada migrasi skema destruktif.

| Environment | Port | Versi / commit | Volume |
|---|---:|---|---|
| Preview lokal v1.0.0 | 5002 | v1.0.0 / cafa73d | soundgear-v100-preview_app-data |
| Preview lokal v1.1.0 | 5003 | v1.1.0 / a79c1e7 | soundgear-v110-preview_app-data |
| Staging | 5001 | v1.1.0 / a79c1e7 | team6-staging_staging-data |
| Production demo | 5000 | v1.1.0 / a79c1e7 | team6-production_production-data |

Staging dan production demo memakai image digest v1.1.0 yang sama, dengan volume terpisah. Keempat endpoint health/readiness diperiksa; preview v1.0.0/v1.1.0 juga aktif saat benchmark terbaru.

## Pipeline dan tes

GitHub Actions run [50260418735](https://github.com/ardntarakha/uas-sdi-team-6/actions/runs/50260418735) selesai dengan sukses pada commit a79c1e7a820c983d68683aff4d50341c091629df. Job test, build, deploy-staging, dan deploy-production-demo sukses. Ringkasan run mencatat GHCR digest, versi, commit, scan, SBOM, dan provenance. Run CI failure drill [50223839811](https://github.com/ardntarakha/uas-sdi-team-6/actions/runs/50223839811) gagal pada job test; build dan kedua deploy tidak berjalan. Bukti visual tersedia di docs/evidence/screenshots/03-actions-release-jobs.png dan 18-actions-failed-test.png.

Suite pytest yang tercatat pada validasi sebelumnya menghasilkan 22 passed. Tes mencakup seed, validasi pinjaman/stok, pengembalian, endpoint operasi, fault injection, kompatibilitas database lama, dan backup/restore. Angka ini adalah hasil run terdokumentasi; tidak dijalankan ulang dalam pembaruan dokumentasi ini.

## Alur bisnis dan persistensi

Pada preview port 5002 dan 5003, masing-masing tiga transaksi peminjaman alat sintetis berhasil dikembalikan; tidak ada transaksi uji baru yang tertinggal aktif. Pinjaman aktif yang sudah ada pada volume preview v1.1.0 dipertahankan. Smoke POST /ops/smoke selesai dengan status=ok dan persisted_demo_data=false.

Penyimpanan SQLite dipasang pada named volume. Screenshot sebelum/sesudah recreate menunjukkan record demo yang sama tetap tersedia. Production demo tidak digunakan untuk transaksi uji.

## Fault, pemulihan, rollback, dan backup

Drill staging menghasilkan 10 respons HTTP 503 dari 10 request smoke. Metrik saat drill mencatat alert error rate above 5% pada window 33 request, dengan 10 error 5xx. Fault kemudian dimatikan. Sesudah 100 health check HTTP 200 dan smoke HTTP 200 (loan-return-roundtrip), dashboard kembali Normal; window alert terbaru tidak stale. Metrik historis kumulatif masih mencatat 10 error sejak proses mulai. Detail hasil ada di docs/evidence/releases/staging-alert-threshold-20261218.txt dan staging-alert-recovery-20261218.txt.

Rollback image staging dari v1.1.0 ke v1.0.0 memerlukan 8,89 detik hingga readiness/version/smoke; deploy maju kembali ke v1.1.0 memerlukan 7,46 detik. Probe recreate mengamati interval 1,89 detik dari probe /ready gagal pertama hingga respons siap pertama pada polling 100 ms. Interval probe bukan pengukuran downtime penuh. Bukti JSON: docs/evidence/releases/staging-rollback-drill-20261218.json; gambar: 26-staging-rollback-v100.png dan 27-staging-forward-v110.png.

Backup staging backups/staging-20261218-220456.sqlite3 berukuran 28.672 byte (28 KiB) dan lulus integrity_check=ok. Backup yang sama dipulihkan ke volume staging; sesudahnya /ready berstatus ready, halaman pinjaman HTTP 200, dan record Demo Persistensi ditemukan. Tidak ada record yang dihapus sebelum restore. Karena itu, bukti ini memverifikasi integrity dan pemulihan dari snapshot yang sama, bukan skenario kehilangan record yang sengaja dihapus. Restore awal gagal saat container helper tidak dapat membaca bind mount OneDrive; deploy/backup-restore.ps1 diperbaiki untuk menyalin berkas ke helper container dan restore ulang berhasil. Production demo tidak disentuh.

## Benchmark, resource, dan biaya

Benchmark terbaru membandingkan 100 request berurutan (GET /health, concurrency 1) pada host yang sama.

| Metrik | v1.0.0 | v1.1.0 |
|---|---:|---:|
| Berhasil / error | 100 / 0 | 100 / 0 |
| Durasi request set | 0,87 s | 0,76 s |
| Throughput | 115,51 request/detik | 131,55 request/detik |
| P95 | 11,79 ms | 8,81 ms |
| Snapshot CPU | 44,10% | 0,04% |
| Snapshot memori container | 42,54 MiB / 7,461 GiB | 43,68 MiB / 7,461 GiB |

Hanya satu run per rilis yang tersedia. Snapshot CPU diambil setelah pengukuran, bukan rata-rata; angka throughput/P95 bersifat indikatif dan bukan klaim kausal atau hasil statistik. JSON mentah ada di docs/evidence/benchmark/benchmark-v1.0.0-current-20261218.json dan benchmark-v1.1.0-current-20261218.json.

Berkas `benchmark-v1.0.0-release-preview-20261218.json` dan `benchmark-v1.1.0-release-preview-20261218.json` menyimpan run pendahuluan dengan kondisi pengukuran berbeda. Tabel dan gambar laporan memakai pasangan `*-current-*` yang dijalankan ulang berurutan dengan metode sama; jangan menggabungkan dua set hasil tersebut.

Host: Windows 11, AMD Ryzen 7 5800H, 8 core/16 logical processor, RAM 15,4 GiB. Ukuran image dan biaya tercatat di docs/evidence/releases/resource-cost-summary-20261218.txt. Job build rilis berlangsung 1 menit 19 detik; keseluruhan workflow 5 menit 37 detik. Tidak ada biaya sewa VPS/cloud untuk deployment lokal (Rp0); listrik dan internet tidak dihitung.

## Keamanan dan status pengumpulan

Pembagian kontribusi menurut keterangan tim: Ardentha Rakha Pratama mengerjakan aplikasi Flask/SQLite dan alur pinjam-kembali; versi dasar v1.0.0; penyegaran UI, filter katalog, detail instrumen dan tampilan foto v1.1.0; pipeline Actions dan perbaikan deployment PowerShell; tes/drill CI; serta validasi operasional, benchmark, pengumpulan bukti dan laporan final. Riwayat Git lokal berisi 12 commit atas nama Ardentha; daftar lengkap ada di docs/evidence/releases/contribution-history.txt. Ikmal Syafik telah menyelesaikan penyusunan README dan runbook operasi. Lihat tabel pembagian kontribusi di laporan final.

Image v1.1.0 dipindai dengan Trivy 0.70.0; SBOM CycloneDX 1.6 berisi 98 komponen. Ringkasan hasil dan batasan pemindaian ada di docs/evidence/security/README.md. Workflow mengatur exit-code=0, sehingga temuan scan tidak otomatis memblokir build. Container memakai user non-root, cap_drop: ALL, dan no-new-privileges.

Bukti visual aplikasi, operasi, dan hasil terminal yang dirender tersimpan di docs/evidence/screenshots/; JSON dan log sumber tetap disimpan di docs/evidence/releases/ serta docs/evidence/benchmark/. Alur demo proyek dijelaskan dalam laporan final beserta gambar pendukung; tidak ada rekaman demo terpisah yang disyaratkan dalam dokumentasi ini. Menurut konfirmasi tim, Required reviewer `aten302` telah disimpan pada GitHub Environment `production-demo`; deployment berikutnya memerlukan persetujuannya. Run sukses yang disebut di atas berlangsung sebelum aturan ini dikonfigurasi.

## Sumber output untuk gambar 31–35

Di laporan DOCX, setiap gambar terminal diberi path relatif sumbernya. Gambar benchmark juga merujuk data JSON yang digunakan untuk menyusun hasil.

| Gambar | Bukti visual | Sumber output/data |
|---|---|---|
| 31 — metrics normal | `docs/evidence/screenshots/31-metrics-normal.png` | `docs/evidence/releases/staging-alert-recovery-20261218.txt` |
| 32 — threshold alert | `docs/evidence/screenshots/32-metrics-alert-threshold.png` | `docs/evidence/releases/staging-alert-threshold-20261218.txt` |
| 33 — benchmark v1.0.0 | `docs/evidence/screenshots/33-benchmark-v100-100-requests.png` | `docs/evidence/benchmark/benchmark-v1.0.0-terminal-output.txt`; `docs/evidence/benchmark/benchmark-v1.0.0-current-20261218.json` |
| 34 — benchmark v1.1.0 | `docs/evidence/screenshots/34-benchmark-v110-100-requests.png` | `docs/evidence/benchmark/benchmark-v1.1.0-terminal-output.txt`; `docs/evidence/benchmark/benchmark-v1.1.0-current-20261218.json` |
| 35 — biaya dan build image | `docs/evidence/screenshots/35-image-data-cost-build.png` | `docs/evidence/releases/resource-cost-summary-20261218.txt` |
