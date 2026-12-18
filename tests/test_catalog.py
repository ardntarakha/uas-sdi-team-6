from app.db import get_db


def test_catalog_shows_seeded_equipment_and_no_user_management(client):
    response = client.get("/catalog")
    assert response.status_code == 200
    assert response.data.count(b'class="product-card"') == 10
    assert b"Katalog Alat" in response.data
    assert b"Gitar Akustik" in response.data
    assert b"Kelola alat" not in response.data
    with client.application.app_context():
        rows = get_db().execute("SELECT name, category FROM tools ORDER BY id").fetchall()
    assert len(rows) == 10
    assert {row[1] for row in rows} <= {"Senar", "Keyboard", "Perkusi", "Tiup"}
    assert b"Semua kategori" not in response.data
    assert b"Filter status ketersediaan" not in response.data
    assert b"catalog-pagination" not in response.data


def test_catalog_is_a_simple_full_seeded_list(client):
    response = client.get("/catalog?category=Senar&availability=unavailable")
    assert response.status_code == 200
    assert response.data.count(b'class="product-card"') == 10
    assert b"Gitar Akustik" in response.data
    assert b"Keyboard Digital" in response.data
    assert b"filter-summary" not in response.data


def test_homepage_is_dashboard_with_core_screen_navigation(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Dashboard peminjaman" in response.data
    assert b"Katalog Alat" in response.data
    assert b"Peminjaman &amp; Pengembalian" in response.data
