import sqlite3
from datetime import date, timedelta

from app import create_app
from app.db import get_db


def test_new_database_contains_only_core_business_tables(app):
    with app.app_context():
        tables = {
            row["name"]
            for row in get_db().execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        loan_columns = {row["name"] for row in get_db().execute("PRAGMA table_info(loans)").fetchall()}
    assert {"tools", "loans"} <= tables
    assert "users" not in tables
    assert "return_requests" not in tables
    assert "user_id" not in loan_columns


def test_existing_account_schema_and_loan_data_are_left_untouched(tmp_path):
    database = tmp_path / "existing.sqlite3"
    with sqlite3.connect(database) as db:
        db.executescript(
            """
            PRAGMA foreign_keys=ON;
            CREATE TABLE tools (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, category TEXT NOT NULL, total_quantity INTEGER NOT NULL);
            CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, username TEXT NOT NULL, email TEXT NOT NULL, password_hash TEXT NOT NULL, role TEXT NOT NULL);
            CREATE TABLE loans (id INTEGER PRIMARY KEY, tool_id INTEGER NOT NULL REFERENCES tools(id), borrower_name TEXT NOT NULL, quantity INTEGER NOT NULL, borrowed_at TEXT NOT NULL, due_at TEXT NOT NULL, returned_at TEXT, status TEXT NOT NULL, user_id INTEGER REFERENCES users(id));
            CREATE TABLE return_requests (id INTEGER PRIMARY KEY, loan_id INTEGER NOT NULL REFERENCES loans(id), requested_by INTEGER NOT NULL REFERENCES users(id), requested_at TEXT NOT NULL, status TEXT NOT NULL, processed_by INTEGER, processed_at TEXT);
            INSERT INTO tools VALUES (1, 'Alat tersimpan', 'Demo', 3);
            INSERT INTO users VALUES (1, 'Nama Lama', 'lama', 'lama@example.test', 'hash', 'user');
            INSERT INTO loans VALUES (1, 1, 'Peminjam Lama', 1, '2026-01-01', '2026-01-03', NULL, 'active', 1);
            INSERT INTO return_requests VALUES (1, 1, 1, '2026-01-02T00:00:00Z', 'pending', NULL, NULL);
            """
        )

    app = create_app({
        "TESTING": True,
        "DATABASE": str(database),
        "APP_ENV": "test",
        "SECRET_KEY": "test-session-secret",
    })
    with app.app_context():
        db = get_db()
        loan = db.execute("SELECT borrower_name, status, user_id FROM loans WHERE id=1").fetchone()
        user_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        request_status = db.execute("SELECT status FROM return_requests WHERE id=1").fetchone()[0]
    assert tuple(loan) == ("Peminjam Lama", "active", 1)
    assert user_count == 1
    assert request_status == "pending"

    client = app.test_client()
    with client.session_transaction() as session:
        session["_csrf_token"] = "legacy-database-test-token"
    response = client.post("/loans", data={
        "csrf_token": "legacy-database-test-token",
        "borrower_name": "Peminjam Baru",
        "tool_id": "1",
        "quantity": "1",
        "due_at": (date.today() + timedelta(days=1)).isoformat(),
    })
    assert response.status_code == 303
    with app.app_context():
        db = get_db()
        assert db.execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 2
        assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
        assert db.execute("SELECT status FROM return_requests WHERE id=1").fetchone()[0] == "pending"
