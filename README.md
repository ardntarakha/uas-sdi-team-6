# PinjamAlat - SDI Tim 6

Aplikasi web sederhana untuk demo alur katalog alat, peminjaman, pengembalian, dan deployment berulang. Data sepenuhnya sintetis.

## Stack

- Python Flask, SQLite, HTML/Jinja, CSS, JavaScript, Bootstrap 5
- Docker Compose
- GitHub Actions dan GitHub Container Registry (GHCR)

## Prasyarat Windows

- Git dan Python 3.12+ untuk development native
- Docker Desktop dengan Linux containers dan Docker Compose v2 untuk container
- PowerShell

## Menjalankan lokal

```powershell
Copy-Item .env.example .env
docker compose up --build -d
Invoke-RestMethod http://localhost:8000/ready
```

Buka `http://localhost:8000`. SQLite disimpan pada named volume Docker. Hentikan aplikasi dengan `docker compose down`; volume tetap tersimpan. Jangan memakai `docker compose down -v` kecuali memang ingin menghapus data lokal.

Untuk mode Flask native:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
$env:DATABASE_PATH = "$PWD\instance\loans.sqlite3"
python -m flask --app wsgi:app run --debug
```

## Tes

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tes mencakup transaksi sukses, input tidak valid, aturan stok, filter kategori katalog (perbaikan UI kecil untuk rilis v1.1.0), pengembalian, fault terkontrol, endpoint operasional, smoke transaksi, dan round-trip backup/restore SQLite.

## Environment dan deployment

Compose lokal menggunakan port 8000. Staging memakai port 5001 dan volume `team6-staging`; production demo memakai port 5000 dan volume `team6-production`. Deployment script menarik image GHCR berdigest, menjalankan recreate, lalu menguji `/ready`, `/version`, dan transaksi `/ops/smoke`.

Lihat [docs/architecture.md](docs/architecture.md) untuk desain dan pemetaan persyaratan, serta [docs/runbook.md](docs/runbook.md) untuk deploy, fault drill, rollback, backup/restore, persistence, dan benchmark.

## Rilis GitHub

Workflow `.github/workflows/release.yml` menjalankan tes pada pull request/push. Push ke `main` menerbitkan image, memindai image, lalu deploy ke staging. Tag `v*` juga melewati staging; job production demo menggunakan digest yang sama dan menunggu persetujuan GitHub Environment.

Sebelum workflow deployment dapat bekerja:

1. Buat GitHub repository dan push branch `main`.
2. Aktifkan GitHub Actions dan GHCR package write; workflow menggunakan `GITHUB_TOKEN`.
3. Pasang Docker Desktop dan self-hosted Actions runner pada laptop deployment; berikan label `sdi-team6` selain label Windows/self-hosted. Runner harus dapat menjalankan Docker Compose dan mengakses port 5000/5001.
4. Buat GitHub Environments bernama `staging` dan `production-demo`; tambahkan required reviewer untuk `production-demo`.
5. Jangan jalankan job untuk kode pull request yang tidak tepercaya di self-hosted runner. Workflow ini hanya deploy pada push branch/tag.
6. Lindungi branch `main` agar job `test` wajib lolos sebelum merge.

Job deployment memakai `GITHUB_TOKEN` dengan izin baca package untuk menarik image privat GHCR. Untuk rollback manual dari laptop di luar workflow, autentikasikan Docker ke GHCR menggunakan akun dan token `read:packages`; jangan menaruh token di file proyek.

Tag rilis:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

Periksa workflow summary untuk commit, versi, digest, laporan Trivy, artefak SBOM CycloneDX, dan attestation SBOM/provenance BuildKit. Rilis v1.1.0 menampilkan filter kategori katalog yang sudah diuji.

## Batasan metrik

Dashboard metrik berada di memori proses dan mencakup paling banyak 1000 request terakhir sejak proses mulai; metrik reset saat container diganti. P95 dihitung dengan nearest-rank. Request 4xx bukan error layanan. Untuk demo satu container ini memadai, tetapi bukan monitoring persisten untuk layanan produksi multi-instance.

## Penggunaan AI

Catat bantuan AI yang digunakan dalam artefak/laporan proyek. Anggota tim tetap perlu memahami perubahan dan dapat menjelaskan, menguji, serta mengubahnya saat demo.
