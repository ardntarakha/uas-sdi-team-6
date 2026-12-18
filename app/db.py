"""SQLite connection and schema helpers."""

import sqlite3
import time
from pathlib import Path

from flask import current_app, g


DEMO_TOOLS = [
    ("Gitar Akustik", "Senar", 4),
    ("Gitar Elektrik", "Senar", 3),
    ("Bass Elektrik", "Senar", 2),
    ("Keyboard Digital", "Keyboard", 3),
    ("Drum Set", "Perkusi", 2),
    ("Biola", "Senar", 3),
    ("Ukulele", "Senar", 5),
    ("Cajon", "Perkusi", 4),
    ("Saxophone Alto", "Tiup", 2),
    ("Trumpet", "Tiup", 2),
]

LEGACY_DEMO_TOOLS = [
    ("Bor listrik", "Perkakas", 4),
    ("Multimeter digital", "Elektronik", 6),
    ("Tang kombinasi", "Perkakas", 8),
    ("Proyektor mini", "Presentasi", 2),
    ("Kabel ekstensi 10 m", "Kelistrikan", 5),
]


class TracedConnection(sqlite3.Connection):
    def execute(self, sql, parameters=(), /):
        started = time.perf_counter()
        try:
            return super().execute(sql, parameters)
        finally:
            if getattr(g, "request_id", None):
                g.db_spans.append({"operation": sql.lstrip().split(None, 1)[0].lower(), "duration_ms": round((time.perf_counter() - started) * 1000, 2)})

    def executemany(self, sql, seq_of_parameters, /):
        started = time.perf_counter()
        try:
            return super().executemany(sql, seq_of_parameters)
        finally:
            if getattr(g, "request_id", None):
                g.db_spans.append({"operation": "executemany", "duration_ms": round((time.perf_counter() - started) * 1000, 2)})


def get_db():
    if "db" not in g:
        started = time.perf_counter()
        db = sqlite3.connect(current_app.config["DATABASE"], timeout=10, factory=TracedConnection)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA journal_mode = WAL")
        g.db = db
        g.db_open_ms = (time.perf_counter() - started) * 1000
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db_path = Path(current_app.config["DATABASE"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS tools (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            total_quantity INTEGER NOT NULL CHECK (total_quantity >= 0)
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_id INTEGER NOT NULL REFERENCES tools(id),
            borrower_name TEXT NOT NULL CHECK (length(trim(borrower_name)) BETWEEN 2 AND 80),
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            borrowed_at TEXT NOT NULL,
            due_at TEXT NOT NULL,
            returned_at TEXT,
            status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'returned'))
        );
        CREATE INDEX IF NOT EXISTS idx_loans_status ON loans(status);
        CREATE INDEX IF NOT EXISTS idx_loans_tool_status ON loans(tool_id, status);
        """
    )
    # Existing databases may contain legacy account/return-request objects
    # and loans.user_id. Leave those objects untouched for compatibility.
    seeded_tools = [tuple(row) for row in db.execute(
        "SELECT name, category, total_quantity FROM tools ORDER BY id"
    ).fetchall()]
    active_or_historical_loans = db.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
    # Replace only the untouched original demo inventory. Never rewrite tools
    # after a loan exists or when a user has customized the catalog.
    if not seeded_tools or (seeded_tools == LEGACY_DEMO_TOOLS and active_or_historical_loans == 0):
        if seeded_tools:
            db.execute("DELETE FROM tools")
        db.executemany(
            "INSERT INTO tools (name, category, total_quantity) VALUES (?, ?, ?)",
            DEMO_TOOLS,
        )
    db.commit()
