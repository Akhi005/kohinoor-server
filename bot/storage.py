"""SQLite persistence for scheduled tasks (owner-only feature).
Adapted from the original task-bot scheduler."""
import sqlite3
import json
from datetime import datetime
from typing import Optional

from .paths import DB_PATH


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                description TEXT NOT NULL,
                commands TEXT NOT NULL,
                schedule_type TEXT NOT NULL,
                schedule_value TEXT,
                enabled INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_run_at TEXT,
                last_status TEXT
            )
        """)


def add_task(description, commands, schedule_type, schedule_value=None) -> int:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO tasks (description, commands, schedule_type, schedule_value, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (description, json.dumps(commands), schedule_type, schedule_value,
             datetime.now().isoformat(timespec="seconds")),
        )
        return cur.lastrowid


def list_tasks() -> list:
    with _conn() as c:
        rows = c.execute("SELECT * FROM tasks ORDER BY id").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["commands"] = json.loads(d["commands"])
            out.append(d)
        return out


def delete_task(task_id: int) -> bool:
    with _conn() as c:
        return c.execute("DELETE FROM tasks WHERE id = ?", (task_id,)).rowcount > 0


def set_enabled(task_id: int, enabled: bool) -> bool:
    with _conn() as c:
        return c.execute("UPDATE tasks SET enabled=? WHERE id=?",
                         (1 if enabled else 0, task_id)).rowcount > 0


def record_run(task_id: int, status: str):
    with _conn() as c:
        c.execute("UPDATE tasks SET last_run_at=?, last_status=? WHERE id=?",
                  (datetime.now().isoformat(timespec="seconds"), status, task_id))
