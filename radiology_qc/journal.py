"""Append-only decisions with optimistic concurrency, independent of source."""
import sqlite3
from datetime import datetime, timezone

DECISIONS = {"confirmed", "dismissed", "defer"}

class Conflict(Exception):
    pass

class Journal:
    def __init__(self, path):
        self.path = path
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS decisions (
              finding TEXT NOT NULL, revision INTEGER NOT NULL, decision TEXT NOT NULL,
              note TEXT NOT NULL, recorded_at TEXT NOT NULL,
              PRIMARY KEY(finding, revision))""")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def latest(self):
        with self.connect() as db:
            rows = db.execute("""SELECT d.* FROM decisions d JOIN
              (SELECT finding, max(revision) revision FROM decisions GROUP BY finding) m
              ON d.finding=m.finding AND d.revision=m.revision""").fetchall()
            return {r["finding"]: dict(r) for r in rows}

    def history(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM decisions ORDER BY finding, revision")]

    def snapshot(self):
        # A single read transaction prevents mismatched history and latest revisions.
        with self.connect() as db:
            db.execute("BEGIN")
            history=[dict(r) for r in db.execute("SELECT * FROM decisions ORDER BY finding, revision")]
        latest={r["finding"]:r for r in history}
        return latest,history

    def record(self, finding, decision, note, expected):
        if not isinstance(decision,str) or decision not in DECISIONS or not isinstance(note, str) or not note.strip() or len(note) > 500:
            raise ValueError("A valid decision and 1–500 character note are required")
        if type(expected) is not int or expected < 0:
            raise ValueError("Invalid revision")
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT COALESCE(MAX(revision), 0) FROM decisions WHERE finding=?", (finding,)).fetchone()[0]
            if current != expected:
                raise Conflict("Decision changed; refresh before retrying")
            row = (finding, current+1, decision, note.strip(), datetime.now(timezone.utc).isoformat())
            db.execute("INSERT INTO decisions VALUES (?,?,?,?,?)", row)
        return dict(zip(("finding","revision","decision","note","recorded_at"),row))
