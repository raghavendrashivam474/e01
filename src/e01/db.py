"""SQLite connection management and repeatable schema initialization for E01."""

import os
import sqlite3
from pathlib import Path
from typing import Optional, Union

from e01.models import DatabaseError

SCHEMA_VERSION = 1
DEFAULT_DB_REL_PATH = Path("data") / "e01.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_code TEXT NOT NULL UNIQUE,
    project_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_knowledge_items_project_id
    ON knowledge_items(project_id);
"""


def resolve_db_path(db_path: Optional[Union[str, Path]] = None) -> Path:
    """Resolve the target SQLite database path from argument, env var, or default."""
    if db_path is not None and str(db_path).strip():
        return Path(db_path)
    env_path = os.environ.get("E01_DB_PATH", "").strip()
    if env_path:
        return Path(env_path)
    return DEFAULT_DB_REL_PATH


def get_connection(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Open a SQLite connection with row factory and foreign keys enforced."""
    target = resolve_db_path(db_path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        fk_status = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        if fk_status != 1:
            conn.close()
            raise DatabaseError("SQLite failed to enable PRAGMA foreign_keys = ON.")
        return conn
    except sqlite3.Error as exc:
        raise DatabaseError(f"Failed to connect to database at '{target}': {exc}") from exc


def init_db(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Initialize the database schema idempotently and return an open connection."""
    conn = get_connection(db_path)
    try:
        current_version = conn.execute("PRAGMA user_version").fetchone()[0]
        if current_version > SCHEMA_VERSION:
            raise DatabaseError(
                f"Database schema version {current_version} is newer than supported version {SCHEMA_VERSION}."
            )
        with conn:
            conn.executescript(SCHEMA_SQL)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return conn
    except Exception:
        conn.close()
        raise