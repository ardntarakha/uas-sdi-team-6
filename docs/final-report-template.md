# Laporan Final Project SDI — Kelompok 6

> Maksimal enam halaman di luar lampiran. Ganti setiap `[lengkapi]` dengan bukti aktual. Jangan mengisi hasil deployment, drill, benchmark, biaya, atau kontribusi berdasarkan perkiraan.

## 1. Ringkasan dan pemetaan kebutuhan

**Aplikasi:** Equipment Lending (Peminjaman Alat)  
**Repository:** `ardntarakha/uas-sdi-team-6`  
**Commit final:** [lengkapi]  
**Anggota:** [nama dan NIM]

| Kebutuhan UAS | Implementasi | Bukti (tautan/lampiran) | Status |
|---|---|---|---|
| Katalog, peminjaman, pengembalian | [rute/layar] | [lengkapi] | [belum diuji / lulus / gagal] |
| CI, image, digest, promosi dua environment | [workflow] | [lengkapi] | [status] |
| Monitoring dan pemulihan | [endpoint/runbook] | [lengkapi] | [status] |

Database baru menggunakan tabel `tools` dan `loans`, dengan tiga layar inti. Database lama boleh masih menyimpan tabel akun atau permintaan pengembalian; jelaskan bahwa aplikasi baru tidak menggunakannya dan tidak menghapusnya.

## 2. Keputusan desain dan alur rilis

- Arsitektur: Flask, SQLite pada named volume, Docker Compose, GitHub Actions, GHCR, runner Windows.
- Perubahan kecil v1.1.0: [jelaskan satu perubahan dan alasan].
- Strategi recreate dan downtime terukur: [durasi dan metode ukur].
- v1.0.0: commit `[SHA]`, image `[referensi@digest]`, staging `[versi]`, production demo `[versi]`.
- v1.1.0: commit `[SHA]`, image `[referensi@digest]`, staging `[versi]`, production demo `[versi]`.
- Tautan PR/workflow dan bukti digest yang sama pada kedua environment: [lengkapi].

## 3. Observabilitas dan gangguan

Jelaskan window metrik, denominator, definisi error, metode P95, alert, serta kondisi stale.

| Drill | Bukti sebelum/saat/sesudah | Waktu deteksi/tindakan/verifikasi | Hasil |
|---|---|---|---|
| CI test gagal; rilis terhenti | [tautan/artifact] | [lengkapi] | [status] |
| 503, diagnosis, rollback, transaksi pulih | [log, request ID, dashboard, versi] | [lengkapi] | [status] |
| Backup, penghapusan record staging, restore | [ID record dan hasil pemeriksaan] | [lengkapi] | [status] |
| Recreate container; data tetap ada | [ID record sebelum/sesudah] | [lengkapi] | [status] |

**Postmortem singkat:** [dampak, penyebab, tindakan, pencegahan].

## 4. Kinerja, resource, dan biaya

| Ukuran | Baseline | Sesudah perbaikan |
|---|---:|---:|
| Versi/commit | [lengkapi] | [lengkapi] |
| Request valid / concurrency | [>=100 / nilai] | [>=100 / nilai] |
| Throughput (request/detik) | [hasil] | [hasil] |
| Error rate | [hasil] | [hasil] |
| P95 (ms) | [hasil] | [hasil] |
| CPU dan RAM | [snapshot/alat ukur] | [snapshot/alat ukur] |

Lampirkan JSON hasil benchmark dan jelaskan mesin, kondisi data, serta keterbatasan snapshot resource. Catat waktu build, ukuran image, ukuran penyimpanan, dan biaya tunai aktual: [lengkapi].

## 5. Keamanan, kontribusi, dan penggunaan AI

- Scan Trivy dan temuan yang ditindaklanjuti: [tautan/artefak dan ringkasan aktual].
- SBOM CycloneDX serta provenance: [tautan/artefak].
- Kontribusi tiap anggota dan bukti issue/PR/artefak: [lengkapi].
- Penggunaan AI dan bagian yang dibantu: [lengkapi].
- Pelajaran utama dan batasan yang masih ada: [lengkapi].
