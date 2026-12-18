# Arsitektur SoundGear

## Diagram 1. Arsitektur aplikasi dan deployment

```mermaid
flowchart TB
    User[Pengguna] --> Browser[Browser]
    Browser --> StageApp
    Browser --> ProdApp
    Browser --> LocalApp
    Source[Source repository] --> LocalApp
    GHCR[Image SoundGear di GHCR] --> StageApp
    GHCR --> ProdApp

    subgraph LocalPreview[Preview lokal · port 5003]
        LocalApp[Flask app dari source lokal]
        LocalApp --> LocalDB[(SQLite<br/>/data/loans.sqlite3)]
        LocalDB --- LocalVolume[(Volume preview lokal)]
    end

    subgraph Stage[Staging · port 5001]
        StageApp[Flask<br/>Dashboard · Katalog · Pinjam/Kembali<br/>CSRF · endpoint operasi · request ID · log/span]
        StageApp --> StageDB[(SQLite<br/>/data/loans.sqlite3)]
        StageDB --- StageVolume[(Volume staging persisten)]
    end

    subgraph Production[Production demo · port 5000]
        ProdApp[Flask<br/>Dashboard · Katalog · Pinjam/Kembali<br/>CSRF · endpoint operasi · request ID · log/span]
        ProdApp --> ProdDB[(SQLite<br/>/data/loans.sqlite3)]
        ProdDB --- ProdVolume[(Volume production terpisah)]
    end

    classDef actor fill:#E7F3EC,stroke:#5B9B72,color:#183A2D
    classDef service fill:#EAF1FB,stroke:#6B8FBE,color:#1D3557
    classDef data fill:#FFF3D9,stroke:#C79B42,color:#503B12
    class User,Browser actor
    class Source,GHCR,LocalApp,StageApp,ProdApp service
    class LocalDB,LocalVolume,StageDB,StageVolume,ProdDB,ProdVolume data
```

Keterangan: database baru memakai tabel `tools` dan `loans`. Peminjaman mengurangi stok tersedia; pengembalian mengubah status pinjaman dan memulihkan stok. Tidak ada login, role, atau CRUD katalog.

## Diagram 2. Pipeline CI/CD dan persetujuan production

```mermaid
flowchart TB
    PR[Pull request] --> Tests[Test suite]
    Push[Push ke branch utama] --> Tests
    Tag[Tag rilis v*] --> Tests
    Tests -->|gagal| Stop[Build dan deployment berhenti]
    Tests -->|sukses, push/tag| Build[Build image]
    Build --> Scan[Trivy scan<br/>CycloneDX SBOM<br/>BuildKit provenance]
    Scan --> Registry[GHCR<br/>image + digest immutable]
    Registry --> Stage[Deploy staging]
    Stage --> StageCheck[Readiness dan smoke]
    StageCheck -->|sukses| Gate[GitHub Environment<br/>production-demo]
    Gate -->|Required reviewer aten302 menyetujui| Prod[Deploy digest yang sama]
    Prod --> ProdCheck[Readiness dan smoke]
```

Keterangan: run rilis 50260418735 sukses pada keempat job (test, build, deploy-staging, deploy-production-demo). Run 50223839811 adalah failure drill: job test gagal, build dan deployment dilewati.

## Diagram 3. Alur request dan observability

```mermaid
sequenceDiagram
    participant B as Browser / client
    participant A as Flask app
    participant M as Metrics dan JSON log
    participant D as SQLite volume
    B->>A: HTTP request
    A->>A: Buat atau teruskan X-Request-ID
    A->>D: Query atau transaksi bisnis
    D-->>A: Hasil + SQLite span
    A->>M: Catat status, durasi, route, request ID
    A-->>B: HTTP response + X-Request-ID
    Note over A,M: /health, /ready, /version, /metrics
    Note over A: Fault injection hanya tersedia di staging
```

## Diagram 4. Fault drill dan pemulihan

```mermaid
flowchart TB
    On[Fault injection aktif di staging] --> Requests[Smoke request]
    Requests -->|503 pada 10/10| Alert[Alert error rate > 5%]
    Alert --> Off[Fault injection dimatikan]
    Off --> Health[100/100 health check HTTP 200]
    Health --> Smoke[Business smoke HTTP 200]
    Smoke --> Normal[Dashboard kembali Normal]
```

## Diagram 5. Rollback, backup, dan restore

```mermaid
flowchart TD
    Current[Staging v1.1.0] --> Rollback[Rollback ke digest known-good v1.0.0]
    Rollback --> VerifyOld[Readiness, version, business smoke]
    VerifyOld --> Forward[Deploy maju kembali ke digest v1.1.0]
    Forward --> VerifyNew[Readiness, version, business smoke]

    subgraph BackupRestore[Alur backup/restore SQLite staging]
        Backup[PowerShell backup] --> Snapshot[Salin DB dari volume staging]
        Snapshot --> Check[SQLite integrity_check]
        Check --> Saved[Snapshot .sqlite3]
        Saved --> Copy[Salin file ke helper container dengan docker cp]
        Copy --> Restore[Restore ke volume staging]
        Restore --> Verify[Restart app, /ready, halaman loans]
    end
```

Keterangan: rollback dan forward deploy memakan 8,89 dan 7,46 detik sampai smoke lulus. Interval readiness gagal-ke-siap yang teramati adalah 1,89 detik (polling 100 ms). Rollback (versi image) dan restore (data) adalah dua prosedur berbeda.
