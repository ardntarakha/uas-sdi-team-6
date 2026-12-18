# Indeks dokumentasi SoundGear

Dokumentasi ini menjelaskan aplikasi peminjaman alat, alur rilis, operasi environment, validasi, dan bukti yang dikumpulkan.

Preview lokal v1.1.0 berjalan di `http://localhost:5003`; staging ada di port 5001, production demo di port 5000, dan rilis stabil v1.0.0 ada di port 5002. Ikuti langkah start/stop dan operasi di [runbook](runbook.md).

## Dokumen utama

- [README proyek](../README.md) — ringkasan, cara menjalankan aplikasi, stack, dan tes.
- [Arsitektur](architecture.md) — diagram aplikasi, CI/CD, observability, fault drill, rollback, serta backup/restore.
- [Runbook operasi](runbook.md) — langkah deployment, pemeriksaan, pemulihan, dan benchmark.
- [Catatan validasi](local-validation-results.md) — identitas rilis, hasil CI, operasi staging, benchmark, dan rujukan bukti.
- [Laporan akhir DOCX](Laporan_SDI_Kelompok6.docx) — laporan untuk pengumpulan.
- [Template laporan](final-report-template.md) — ringkasan data sumber yang dipakai saat penyusunan laporan.

## Bukti

- `evidence/screenshots/` — tangkapan layar UI, GitHub Actions, dan output terminal yang dirender.
- `evidence/releases/` — hasil operasi release, fault/recovery, rollback, dan ringkasan resource.
- `evidence/benchmark/` — JSON hasil benchmark dan output terminal sumber.
- [Bukti keamanan](evidence/security/README.md) — hasil scan Trivy dan SBOM CycloneDX.

Path relatif pada dokumentasi mengacu pada direktori repository.
