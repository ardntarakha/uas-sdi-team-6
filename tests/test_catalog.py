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
    assert b"data-product-category=\"Keyboard\"" not in response.data
    assert b"Bass Elektrik" not in response.data

    keyboard = client.get("/catalog?category=Keyboard")
    assert keyboard.status_code == 200
    assert b"Keyboard Digital" in keyboard.data
    assert b"Gitar Akustik" not in keyboard.data
    assert keyboard.data.count(b'class="product-card"') == 1


def test_catalog_availability_filter_shows_normal_stock_items(client):
    response = client.get("/catalog?availability=available")
    assert response.status_code == 200
    assert b'value="available" selected' in response.data
    assert b"Gitar Akustik" in response.data
    assert b"0 dari" not in response.data


def test_catalog_availability_filters_distinguish_limited_and_empty_stock(client, app):
    with app.app_context():
        db = get_db()
        guitar_id = db.execute("SELECT id FROM tools WHERE name='Gitar Akustik'").fetchone()[0]
        drum_id = db.execute("SELECT id FROM tools WHERE name='Drum Set'").fetchone()[0]
        db.executemany(
            "INSERT INTO loans (tool_id, borrower_name, quantity, borrowed_at, due_at, status) VALUES (?, ?, ?, ?, ?, 'active')",
            [
                (guitar_id, "Peminjam Uji", 3, "2026-12-18", "2026-12-20"),
                (drum_id, "Peminjam Uji", 2, "2026-12-18", "2026-12-20"),
            ],
        )
        db.commit()

    limited = client.get("/catalog?availability=limited")
    unavailable = client.get("/catalog?availability=unavailable")
    available = client.get("/catalog?availability=available")
    assert limited.status_code == unavailable.status_code == available.status_code == 200
    assert b"Gitar Akustik" in limited.data
    assert b"Drum Set" not in limited.data
    assert b"Drum Set" in unavailable.data
    assert b"Gitar Akustik" not in unavailable.data
    assert b"Keyboard Digital" in available.data
    assert b"Gitar Akustik" not in available.data
    assert b"Drum Set" not in available.data


def test_catalog_invalid_availability_filter_is_safe(client):
    invalid = client.get("/catalog?availability=unknown")
    all_items = client.get("/catalog")
    assert invalid.status_code == 200
    assert invalid.data.count(b'class="product-card"') == all_items.data.count(b'class="product-card"')


def test_catalog_card_expands_with_instrument_description(client):
    response = client.get("/catalog?q=Bass")
    assert response.status_code == 200
    assert b"<details class=\"product-card\"" in response.data
    assert b"Bass Elektrik" in response.data
    assert b"memainkan nada rendah" in response.data
    assert b"Klik untuk deskripsi" in response.data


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
