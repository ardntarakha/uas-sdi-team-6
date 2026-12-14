"""SQLite backup/restore helper using SQLite's online backup API."""

import argparse
import sqlite3
from pathlib import Path


def backup(source, destination):
    Path(destination).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source) as src, sqlite3.connect(destination) as dst:
        src.backup(dst)
        result = dst.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"Backup integrity check failed: {result}")


def restore(source, destination):
    with sqlite3.connect(source) as src:
        result = src.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"Backup integrity check failed: {result}")
        with sqlite3.connect(destination) as dst:
            src.backup(dst)
            restored = dst.execute("PRAGMA integrity_check").fetchone()[0]
            if restored != "ok":
                raise RuntimeError(f"Restored database integrity check failed: {restored}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("backup", "restore"))
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    (backup if args.action == "backup" else restore)(args.source, args.destination)
    print(f"{args.action} complete; integrity_check=ok")


if __name__ == "__main__":
    main()
