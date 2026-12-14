import sqlite3

from app.ops import backup, restore


def test_sqlite_backup_and_restore_round_trip(tmp_path):
    source = tmp_path / "source.sqlite3"
    backup_file = tmp_path / "backup.sqlite3"
    destination = tmp_path / "destination.sqlite3"
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE marker (value TEXT NOT NULL)")
        db.execute("INSERT INTO marker VALUES ('synthetic-test-record')")

    backup(source, backup_file)
    with sqlite3.connect(destination) as db:
        db.execute("CREATE TABLE marker (value TEXT NOT NULL)")
        db.execute("INSERT INTO marker VALUES ('stale-record')")
    restore(backup_file, destination)

    with sqlite3.connect(destination) as db:
        assert db.execute("SELECT value FROM marker").fetchone()[0] == "synthetic-test-record"

