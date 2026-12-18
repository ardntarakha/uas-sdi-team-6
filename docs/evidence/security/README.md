# Bukti keamanan image SoundGear

Pemindaian berikut dibuat pada 18 Desember 2026 dengan Trivy `0.70.0` terhadap image yang dipakai deployment `v1.1.0`.

| Properti | Nilai |
|---|---|
| Image | `ghcr.io/ardntarakha/uas-sdi-team-6` |
| Digest | `sha256:8d9e5f7ecbb483e3e01f41461460b829cf00df23ac4715a151cdd78acc518cf8` |
| Versi / commit | `v1.1.0` / `a79c1e7a820c983d68683aff4d50341c091629df` |
| Scanner | Trivy `0.70.0` |
| Hasil paket sistem | 60 temuan: 11 high, 28 medium, 21 low, 0 critical |
| Hasil paket Python | 6 temuan: 5 medium, 1 low |
| SBOM | CycloneDX `1.6`, 98 komponen |

Berkas `trivy-results-v1.1.0-a79c1e7a.txt` berisi tabel hasil pemindaian. Berkas `trivy-sbom-v1.1.0-a79c1e7a.cdx.json` memuat digest image yang sama pada metadata komponennya. Temuan kerentanan tetap perlu ditinjau berdasarkan tingkat keparahan, paket terdampak, versi perbaikan yang tersedia, dan keterpaparan paket dalam konfigurasi aplikasi.

Artifact Actions run `50260418735` juga terdaftar di GitHub, tetapi pengunduhan artifact memerlukan autentikasi. Kedua file lokal ini dibuat ulang dengan Trivy terhadap digest yang sama; keduanya bukan hasil unduhan dari artifact run.
