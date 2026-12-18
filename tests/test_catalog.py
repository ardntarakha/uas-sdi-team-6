from app.db import get_db


def test_catalog_shows_seeded_equipment_and_no_user_management(client):
    response = client.get("/catalog")
    assert response.status_code == 200
    assert response.data.count(b'class="product-card"') == 6
    assert b"Katalog Alat" in response.data
    assert b"Gitar Akustik" in response.data
    assert b"Kelola alat" not in response.data
    with client.application.app_context():
        rows = get_db().execute("SELECT name, category FROM tools ORDER BY id").fetchall()
    assert len(rows) == 10
    assert {row[1] for row in rows} <= {"Senar", "Keyboard", "Perkusi", "Tiup"}


def test_catalog_search_and_category_filter(client):
    response = client.get("/catalog?q=gItAr&category=Senar")
    assert response.status_code == 200
    assert b"Gitar Akustik" in response.data
    assert b"Keyboard Digital" not in response.data


def test_catalog_empty_state_and_pagination(client, app):
    assert "Alat tidak ditemukan".encode() in client.get("/catalog?q=tidak-ada").data
    with app.app_context():
        db = get_db()
        db.executemany(
            "INSERT INTO tools (name, category, total_quantity) VALUES (?, ?, ?)",
            [(f"Alat tambahan {index}", "Senar", 1) for index in range(8)],
        )
        db.commit()
    first_page = client.get("/catalog?category=Senar&page=1")
    second_page = client.get("/catalog?category=Senar&page=2")
    assert first_page.data.count(b'class="product-card"') == 6
    assert second_page.data.count(b'class="product-card"') == 6
    assert b"category=Senar" in first_page.data


def test_homepage_is_dashboard_with_core_screen_navigation(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Dashboard peminjaman" in response.data
    assert b"Katalog Alat" in response.data
    assert b"Peminjaman &amp; Pengembalian" in response.data
