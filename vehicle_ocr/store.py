"""Private local SQLite storage for immutable processing results."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import uuid


class Store:
    def __init__(self, directory):
        directory = Path(directory)
        if os.name == "nt":
            from .windows import check_private, create_private_directory
            create_private_directory(directory)
            check_private(directory)
        else:
            directory.mkdir(mode=0o700, parents=False, exist_ok=True)
            if directory.stat().st_mode & 0o077:
                raise ValueError("Result directory must be private (0700)")
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("Result directory must be a directory and not a symlink")
        self.path = directory / "snapshots.sqlite3"
        if self.path.is_symlink():
            raise ValueError("Result database must not be a symlink")
        if not self.path.exists():
            self.path.touch(mode=0o600, exist_ok=False)
        if not self.path.is_file():
            raise ValueError("Result database must be a regular file")
        if os.name == "nt":
            check_private(self.path)
        elif self.path.stat().st_mode & 0o077:
            raise ValueError("Result database must be private (0600)")
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=3)
        db.execute("PRAGMA secure_delete = ON")
        return db

    def save(self, result):
        snapshot = dict(result, documentId=uuid.uuid4().hex,
                        createdAt=datetime.now(timezone.utc).isoformat())
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO snapshots VALUES (?, ?)",
                       (snapshot["documentId"], json.dumps(snapshot, ensure_ascii=False, allow_nan=False)))
        return snapshot

    def get(self, document_id):
        with closing(self.connect()) as db:
            row = db.execute("SELECT payload FROM snapshots WHERE id = ?", (document_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def delete(self, document_id):
        with closing(self.connect()) as db, db:
            return db.execute("DELETE FROM snapshots WHERE id = ?", (document_id,)).rowcount == 1
