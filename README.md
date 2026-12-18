# SoundGear — UAS SDI Kelompok 6

Aplikasi peminjaman alat musik dengan tiga layar inti: **Dashboard**, **Katalog Alat**, dan **Peminjaman & Pengembalian**. Fokus proyek adalah rilis, deployment, observability, dan pemulihan. Data katalog berasal dari seed sintetis.

## Stack

- Flask dan SQLite
- Docker dan Docker Compose
- GitHub Actions dan GHCR
- PowerShell untuk deployment, backup/restore, rollback, dan benchmark

## Menjalankan secara lokal

Prasyarat: Python 3.12 untuk menjalankan langsung, atau Docker Desktop dengan Docker Compose untuk menjalankan container.

Menjalankan aplikasi lokal pada port preview v1.1.0, 5003:

```powershell
$env:HOST_PORT = '5003'
$env:APP_VERSION = 'v1.1.0'
$env:APP_COMMIT = 'a79c1e7a820c983d68683aff4d50341c091629df'
docker compose --project-name soundgear-v110-preview up --build -d web
```

Buka `http://localhost:5003`. Port ini dipakai untuk preview lokal v1.1.0 dan terpisah dari staging (`localhost:5001`).

Untuk menjalankan tanpa Docker:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app wsgi run --port 5003
```

Buka `http://localhost:5003`. Data SQLite lokal disimpan di `instance/loans.sqlite3`. Data katalog yang tersedia merupakan data seed sintetis.

## Fungsi

- Dashboard ringkasan stok, transaksi aktif, dan metrics aplikasi.
- `v1.0.0`: katalog dasar, stok, peminjaman, dan pengembalian.
- `v1.1.0`: filter kategori/status, deskripsi alat, dan perbaikan tampilan gambar.
- Pencatatan peminjaman, daftar alat aktif, dan penandaan pengembalian pada satu layar transaksi.
- Akun, login, registrasi, role, CRUD katalog, dan alur persetujuan pengembalian tidak digunakan pada versi sederhana. Database lama yang mungkin memiliki tabel akun atau `loans.user_id` tetap dipertahankan; kode baru tidak menghapusnya dan tidak bergantung padanya.

## Peta versi dan port

| Alamat | Versi | Kegunaan |
|---|---|---|
| `http://localhost:5002` | `v1.0.0` | Rilis stabil/baseline; katalog dasar, stok, pinjam, dan kembali. Bandingkan dengan v1.1.0. |
| `http://localhost:5003` | `v1.1.0` | Perbaikan kecil yang terlihat: filter kategori/status, deskripsi alat, dan foto tampil utuh. |
| `http://localhost:5001` | Staging, saat ini `v1.1.0` | Environment uji deployment sebelum promosi. |
| `http://localhost:5000` | Production demo, saat ini `v1.1.0` | Target deployment demo; memakai digest yang sama dengan staging dan data sintetis. |

Port 5002/5003 adalah preview lokal untuk membandingkan dua rilis. Untuk demo deployment, tunjukkan staging dan production demo pada port 5001/5000.

## Tes

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tes mencakup seed katalog, validasi peminjaman dan stok, alur pengembalian, endpoint operasional, fault injection, kompatibilitas database lama, serta backup/restore SQLite.

Endpoint operasi yang digunakan untuk pemeriksaan adalah `/health`, `/ready`, `/version`, dan `/metrics`. Simulasi gangguan hanya diaktifkan pada overlay staging; jangan mengaktifkannya pada production demo.

## Deployment dan operasi

Staging dan production demo memakai Compose overlay, port, konfigurasi, dan named volume terpisah. Workflow membangun image GHCR, memindai image, menyertakan SBOM, deploy digest ke staging, lalu menjalankan job production demo dengan digest yang sama setelah staging sukses. Environment `production-demo` kini mensyaratkan review dari `aten302` sebelum deployment.

Mulai dari [indeks dokumentasi](docs/README.md). Dokumen utama lainnya: [diagram arsitektur](docs/architecture.md), [runbook operasi](docs/runbook.md), [catatan validasi terbaru](docs/local-validation-results.md), dan [laporan final DOCX](docs/Laporan_SDI_Kelompok6.docx). Bukti visual serta data mentah disimpan di `docs/evidence/`.

Rilis yang dipertahankan adalah `v1.0.0` dan `v1.1.0`. Identitas commit dan digest serta tautan workflow ada pada `docs/local-validation-results.md`.

## Batasan metrics

Metrics disimpan di memori proses untuk maksimal 1000 request terakhir dan reset saat container dibuat ulang. P95 menggunakan nearest-rank. Respons 4xx bukan error layanan; alert menghitung 5xx. Untuk proyek satu container ini memadai sebagai demo, bukan monitoring persisten multi-instance.
