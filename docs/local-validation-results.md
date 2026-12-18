# Catatan Validasi Lokal UAS

Tanggal pemeriksaan: 18 Desember 2026. Catatan ini membedakan hasil lokal yang benar-benar diuji dari rilis/bukti GitHub yang belum tersedia. `1.1.0-local-candidate` adalah konfigurasi lokal pada source working tree; ini bukan tag atau release.

## Kandidat aplikasi

- Local Compose: `http://localhost:8000`, version `1.1.0-local-candidate`, commit `working-tree`.
- `/health`, `/ready`, `/dashboard`, `/catalog`, dan `/loans`: HTTP 200.
- Smoke transaksi peminjaman/pengembalian: `ok`.
- Otomatis: `python -m pytest -q` — 18 passed.
- Compose staging dan production: konfigurasi valid. Environment aktif staging dan production tetap `v1.0.0`, memakai digest sama `sha256:bd90386bb5baaa706c97dac841c215f45263fd37fd0c26d6af41b69524595f5b`, dengan volume terpisah.

## Drill operasional

- Persistensi: transaksi contoh tetap terbaca setelah container Compose uji dibuat ulang tanpa menghapus volume `team6-local-review_app-data`.
- Gangguan staging: 10 POST smoke menerima HTTP 503; alert `error rate above 5%` muncul. JSON log memuat route, status, durasi, span, dan request ID. Fault dimatikan, 100 GET `/health` berhasil, dan smoke transaksi kembali `ok`.
- Backup staging: `backups/staging-20261218-100401.sqlite3`, integrity check `ok`.
- Restore: diuji pada volume drill baru `team6-restore-drill-20261218-101500`, bukan database staging/production. Salinan backup berisi 5 alat; satu alat dihapus dari salinan (5 menjadi 4), lalu restore mengembalikannya (5 alat), integrity check `ok`, 0 transaksi.
- Rollback versi belum diuji. Drill 503 tidak mengganti image, sehingga tidak ada rilis buruk untuk di-rollback; rollback aktual akan mengganti image di environment.

## Benchmark

Tiga sampel untuk tiap versi, masing-masing 100 request berurutan, concurrency 1, endpoint sama `GET /health`, di host yang sama. Tabel menunjukkan median tiga hasil per-run. CPU dan RAM merupakan snapshot Docker pada akhir run, bukan rata-rata.

| Ukuran | Baseline staging `v1.0.0` | Kandidat lokal `1.1.0-local-candidate` | Perubahan median |
|---|---:|---:|---:|
| Throughput | 143.82 req/s | 135.56 req/s | -5.7% |
| Error rate | 0% | 0% | sama |
| P95 | 9.34 ms | 10.73 ms | +14.9% |
| CPU snapshot | 0.03% | 0.05% | +0.02 poin persentase |
| RAM snapshot | 45.35 MiB | 44.95 MiB | -0.9% |

Kandidat tidak menunjukkan peningkatan performa pada sampel ini. Hasilnya indikatif karena baseline berasal dari container staging dan kandidat dari container local (keduanya pada mesin yang sama); kondisi runtime tidak identik. Jangan klaim performa membaik. Ulangi pada kondisi/environment yang sama untuk laporan final.

Raw hasil 100-request per run berada di [`evidence/benchmark`](evidence/benchmark/). Pengukuran `GET /` awal juga disimpan di folder tersebut, tetapi bukan perbandingan utama karena tampilan root berbeda antarversi.

## Bukti yang masih diperlukan

- Jalankan workflow GitHub dan kumpulkan tautan run, hasil Trivy, serta SBOM artifact. Workflow mendefinisikan scanning dan SBOM, tetapi hasil workflow nyata belum diverifikasi. Trivy saat ini dikonfigurasi `exit-code: '0'`, jadi vulnerability finding tidak otomatis menggagalkan job.
- Uji CI failure drill pada branch/PR agar terbukti pipeline menolak tes gagal.
- Setelah persetujuan perubahan remote, commit kandidat, buat rilis/tag `v1.1.0`, dan buktikan image digest serta deployment staging. Tag/release belum dibuat.
- Demonstrasikan rollback versi di staging setelah ada perubahan rilis yang dapat di-rollback.
- Lengkapi laporan akhir dengan bukti GitHub, pengukuran biaya/build/image, postmortem, dan kontribusi individu.
