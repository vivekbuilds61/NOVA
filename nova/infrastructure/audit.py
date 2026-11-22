import json
import sqlite3
from pathlib import Path

class AuditRepository:
    def __init__(self, database_path: str):
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS command_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, command_id TEXT NOT NULL UNIQUE, request_id TEXT NOT NULL, command_text TEXT NOT NULL, provider TEXT NOT NULL, status TEXT NOT NULL, plan_json TEXT NOT NULL, policy_reasons_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_audit_created ON command_audit(created_at)")
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        return db
    def record(self, *, command_id, request_id, command_text, provider, status, plan, policy_reasons):
        with self._connect() as db:
            cur = db.execute("INSERT INTO command_audit (command_id,request_id,command_text,provider,status,plan_json,policy_reasons_json) VALUES (?,?,?,?,?,?,?)", (command_id, request_id, command_text, provider, status, json.dumps(plan), json.dumps(policy_reasons)))
            return int(cur.lastrowid)
    def recent(self, limit=20):
        with self._connect() as db:
            rows = db.execute("SELECT * FROM command_audit ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(row) for row in rows]
