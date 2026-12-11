"""Repository layer: storage operations for E01.

This module isolates all SQL from the CLI and domain-model layers so the
storage implementation remains replaceable without rewriting the application
(see docs/decisions/ADR-001-initial-technology-selection.md).
"""

import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from e01.models import DuplicateProjectError, Project, ValidationError


def _utc_now_iso() -> str:
    """Return the current UTC time as an ISO 8601 string (second precision)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_project(
    conn: sqlite3.Connection,
    name: Optional[str],
    description: Optional[str] = None,
) -> Project:
    """Create a new project with a unique (ASCII case-insensitive) name.

    The projects.name column is declared COLLATE NOCASE, so the existence
    check and the UNIQUE constraint both apply ASCII case-insensitively,
    while the name is stored exactly as the user entered it.
    """
    if name is None:
        raise ValidationError("Project name is required.")

    cleaned_name = name.strip()
    if not cleaned_name:
        raise ValidationError("Project name cannot be empty or whitespace-only.")

    cleaned_description = (description or "").strip()

    existing = conn.execute(
        "SELECT name FROM projects WHERE name = ?",
        (cleaned_name,),
    ).fetchone()
    if existing is not None:
        raise DuplicateProjectError(f"Project '{cleaned_name}' already exists.")

    created_at = _utc_now_iso()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO projects (name, description, created_at) VALUES (?, ?, ?)",
                (cleaned_name, cleaned_description, created_at),
            )
    except sqlite3.IntegrityError as exc:
        # Backstop for the pre-check above (e.g. unexpected concurrent write).
        raise DuplicateProjectError(
            f"Project '{cleaned_name}' already exists."
        ) from exc

    return Project(
        id=int(cursor.lastrowid),
        name=cleaned_name,
        description=cleaned_description,
        created_at=created_at,
    )


def list_projects(conn: sqlite3.Connection) -> List[Project]:
    """Return all registered projects in deterministic name order.

    ORDER BY name uses the column's COLLATE NOCASE, giving a stable,
    case-insensitive alphabetical ordering.
    """
    rows = conn.execute(
        "SELECT id, name, description, created_at FROM projects ORDER BY name"
    ).fetchall()
    return [
        Project(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            created_at=row["created_at"],
        )
        for row in rows
    ]