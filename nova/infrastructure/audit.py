
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path


class AuditRepository:
    MAX_RECENT_LIMIT = 100
    BUSY_TIMEOUT_SECONDS = 10

    def __init__(self, database_path: str):
        self.path = Path(database_path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(
            self.path,
            timeout=self.BUSY_TIMEOUT_SECONDS,
        )

        db.row_factory = sqlite3.Row

        try:
            db.execute("PRAGMA foreign_keys=ON")

            yield db

            # Commit successful transactions.
            db.commit()

        except Exception:
            # Roll back failed transactions.
            db.rollback()
            raise

        finally:
            # Always close the connection.
            db.close()

    def _initialize_database(self):
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")

            db.execute(
                """
                CREATE TABLE IF NOT EXISTS command_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    command_id TEXT NOT NULL UNIQUE,
                    request_id TEXT NOT NULL,
                    command_text TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    status TEXT NOT NULL,
                    plan_json TEXT NOT NULL,
                    policy_reasons_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            db.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_audit_created
                ON command_audit(created_at)
                """
            )

    def record(
        self,
        *,
        command_id,
        request_id,
        command_text,
        provider,
        status,
        plan,
        policy_reasons,
    ):
        with self._connect() as db:
            cursor = db.execute(
                """
                INSERT INTO command_audit (
                    command_id,
                    request_id,
                    command_text,
                    provider,
                    status,
                    plan_json,
                    policy_reasons_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    command_id,
                    request_id,
                    command_text,
                    provider,
                    status,
                    json.dumps(plan),
                    json.dumps(policy_reasons),
                ),
            )

            return int(cursor.lastrowid)

    def recent(self, limit: int = 20):
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise TypeError("limit must be an integer")

        if limit <= 0:
            raise ValueError("limit must be greater than zero")

        if limit > self.MAX_RECENT_LIMIT:
            raise ValueError(
                f"limit cannot exceed {self.MAX_RECENT_LIMIT}"
            )

        with self._connect() as db:
            rows = db.execute(
                """
                SELECT *
                FROM command_audit
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            return [dict(row) for row in rows]
