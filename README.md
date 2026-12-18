# Equipment Lending — UAS SDI Kelompok 6

Aplikasi peminjaman alat dengan tiga layar inti: **Dashboard**, **Katalog Alat**, dan **Peminjaman & Pengembalian**. Fokus proyek adalah rilis, deployment, observability, dan pemulihan. Data katalog berasal dari seed sintetis.

## Stack

- Flask dan SQLite
- Docker dan Docker Compose
- GitHub Actions dan GHCR
- PowerShell untuk deployment, backup/restore, rollback, dan benchmark

## Menjalankan lokal (Windows/PowerShell)

Prasyarat: Python 3.12+ untuk development native, Docker Desktop dengan Linux containers, dan PowerShell.

```powershell
Copy-Item .env.example .env
# Ganti SECRET_KEY placeholder dengan nilai acak untuk lokal.
docker compose up --build -d
Invoke-RestMethod http://localhost:8000/ready
```

Buka `http://localhost:8000`. Database disimpan di named volume; `docker compose down` tidak menghapus volume. Jangan gunakan `docker compose down -v` pada environment yang berisi data yang perlu dipertahankan.

## Fungsi

- Dashboard ringkasan stok, transaksi aktif, dan metrics aplikasi.
- Katalog seed alat dengan pencarian dan filter kategori.
- Pencatatan peminjaman, daftar alat aktif, dan penandaan pengembalian pada satu layar transaksi.
- Akun, login, registrasi, role, CRUD katalog, dan alur persetujuan pengembalian tidak digunakan pada versi sederhana. Database lama yang mungkin memiliki tabel akun atau `loans.user_id` tetap dipertahankan; kode baru tidak menghapusnya dan tidak bergantung padanya.

## Tes

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tes mencakup seed katalog, validasi peminjaman dan stok, alur pengembalian, endpoint operasional, fault injection, kompatibilitas database lama, serta backup/restore SQLite.

## Deployment dan operasi

Staging dan production demo memakai Compose overlay, port, konfigurasi, dan named volume terpisah. Workflow membangun image GHCR, memindai image, menyertakan SBOM, deploy digest ke staging, lalu mempromosikan digest yang sama ke production demo setelah approval.

Lihat [diagram dan peta persyaratan](docs/architecture.md), [runbook](docs/runbook.md), dan [kerangka laporan UAS](docs/final-report-template.md). Pengaturan GitHub runner, secrets, protection rules, dan environment harus diverifikasi di GitHub.

`v1.0.0` sudah ada. Jangan membuat ulang atau memindahkan tag tersebut. Siapkan `v1.1.0` hanya setelah commit rilis disetujui dan diverifikasi.

## Batasan metrics

Metrics disimpan di memori proses untuk maksimal 1000 request terakhir dan reset saat container dibuat ulang. P95 menggunakan nearest-rank. Respons 4xx bukan error layanan; alert menghitung 5xx. Untuk proyek satu container ini memadai sebagai demo, bukan monitoring persisten multi-instance.
