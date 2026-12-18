# Catatan Penyusunan Laporan Final

Laporan final yang dipakai untuk pengumpulan: docs/Laporan_SDI_Kelompok6.docx. Catatan validasi dan tautan artefak pendukung: docs/local-validation-results.md. Diagram arsitektur: docs/architecture.md.

## Data yang dipakai

- Rilis: v1.0.0 commit cafa73d64b6db493dacbc5730a062fee309ba0ab dan v1.1.0 commit a79c1e7a820c983d68683aff4d50341c091629df.
- Pipeline sukses: GitHub Actions run 50260418735; CI failure drill: run 50223839811.
- Benchmark terbaru: 100 GET /health per versi, concurrency 1, 0 error pada kedua rilis. JSON sumber berada di docs/evidence/benchmark/.
- Fault staging: 10 respons 503; recovery: 100 health check HTTP 200, smoke HTTP 200, dashboard Normal.
- Backup/restore tercatat pada staging dengan snapshot 28.672 byte dan integrity_check=ok. Tidak ada record yang dihapus sebelum restore; jangan menyebutnya uji pemulihan record yang terhapus.
- Image v1.0.0 berukuran 195.425.137 byte; image v1.1.0 195.454.752 byte.
- Host: Windows 11, Ryzen 7 5800H, 8 core/16 logical processor, RAM 15,4 GiB. Biaya sewa VPS/cloud lokal Rp0; listrik dan internet tidak diukur.