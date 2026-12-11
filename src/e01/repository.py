"""Repository layer: storage operations for E01.

This module isolates all SQL from the CLI and domain-model layers so the
storage implementation remains replaceable without rewriting the application
(see docs/decisions/ADR-001-initial-technology-selection.md).
"""

import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from e01.models import (
    DuplicateProjectError,
    ItemNotFoundError,
    KnowledgeItem,
    Project,
    ProjectNotFoundError,
    SearchResult,
    ValidationError,
)


def _utc_now_iso() -> str:
    """Return the current UTC time as an ISO 8601 string (second precision)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _escape_like_pattern(text: str) -> str:
    """Escape LIKE wildcard characters for literal substring matching with ESCAPE '\\'."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _extract_snippet(content: str, query: str, max_length: int = 120) -> str:
    """Extract a concise readable snippet from content around query match, if possible."""
    clean_content = " ".join(content.split())
    if not clean_content:
        return ""

    lower_content = clean_content.lower()
    lower_query = query.lower()
    idx = lower_content.find(lower_query)

    if idx == -1:
        # If match was in title or not found in single-line content, return prefix
        if len(clean_content) <= max_length:
            return clean_content
        return clean_content[:max_length].rstrip() + "..."

    # Center snippet around match
    start = max(0, idx - 40)
    end = min(len(clean_content), idx + len(query) + 60)

    snippet = clean_content[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(clean_content):
        snippet = snippet + "..."
    return snippet


# =============================================================================
# Projects
# =============================================================================

def get_project_by_name(conn: sqlite3.Connection, name: Optional[str]) -> Optional[Project]:
    """Look up a project by name using ASCII case-insensitive matching."""
    if not name or not name.strip():
        return None
    row = conn.execute(
        "SELECT id, name, description, created_at FROM projects WHERE name = ?",
        (name.strip(),),
    ).fetchone()
    if row is None:
        return None
    return Project(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        created_at=row["created_at"],
    )


def create_project(
    conn: sqlite3.Connection,
    name: Optional[str],
    description: Optional[str] = None,
) -> Project:
    """Create a new project with a unique (ASCII case-insensitive) name."""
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
    """Return all registered projects in deterministic name order."""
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


# =============================================================================
# Knowledge Items
# =============================================================================

def create_knowledge_item(
    conn: sqlite3.Connection,
    project_name: Optional[str],
    title: Optional[str],
    content: Optional[str],
) -> KnowledgeItem:
    """Create a new knowledge entry associated with a project."""
    if project_name is None or not project_name.strip():
        raise ValidationError("Project name is required.")
    project = get_project_by_name(conn, project_name)
    if project is None:
        raise ProjectNotFoundError(f"Project '{project_name.strip()}' does not exist.")

    if title is None or not title.strip():
        raise ValidationError("Knowledge item title cannot be empty.")
    cleaned_title = title.strip()

    if content is None or not content.strip():
        raise ValidationError("Knowledge item content cannot be empty.")
    cleaned_content = content.strip()

    now = _utc_now_iso()

    with conn:
        max_id_row = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM knowledge_items").fetchone()
        next_id = int(max_id_row["next_id"])
        entry_code = f"K-{next_id:03d}"

        cursor = conn.execute(
            """
            INSERT INTO knowledge_items (entry_code, project_id, title, content, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (entry_code, project.id, cleaned_title, cleaned_content, now, now),
        )
        item_id = int(cursor.lastrowid)
        if item_id != next_id:
            entry_code = f"K-{item_id:03d}"
            conn.execute(
                "UPDATE knowledge_items SET entry_code = ? WHERE id = ?",
                (entry_code, item_id),
            )

    return KnowledgeItem(
        id=item_id,
        entry_code=entry_code,
        project_id=project.id,
        project_name=project.name,
        title=cleaned_title,
        content=cleaned_content,
        created_at=now,
        updated_at=now,
    )


def list_knowledge_items_by_project(
    conn: sqlite3.Connection,
    project_name: Optional[str],
) -> List[KnowledgeItem]:
    """Return all knowledge entries for a given project ordered by ID."""
    if project_name is None or not project_name.strip():
        raise ValidationError("Project name is required.")
    project = get_project_by_name(conn, project_name)
    if project is None:
        raise ProjectNotFoundError(f"Project '{project_name.strip()}' does not exist.")

    rows = conn.execute(
        """
        SELECT k.id, k.entry_code, k.project_id, p.name AS project_name,
               k.title, k.content, k.created_at, k.updated_at
        FROM knowledge_items k
        JOIN projects p ON k.project_id = p.id
        WHERE k.project_id = ?
        ORDER BY k.id ASC
        """,
        (project.id,),
    ).fetchall()

    return [
        KnowledgeItem(
            id=row["id"],
            entry_code=row["entry_code"],
            project_id=row["project_id"],
            project_name=row["project_name"],
            title=row["title"],
            content=row["content"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
        for row in rows
    ]


def get_knowledge_item(
    conn: sqlite3.Connection,
    identifier: Optional[str],
) -> KnowledgeItem:
    """Retrieve a single knowledge entry by entry code (e.g. 'K-001') or numeric ID."""
    if identifier is None or not str(identifier).strip():
        raise ValidationError("Knowledge entry identifier is required.")

    cleaned_id = str(identifier).strip()

    row = conn.execute(
        """
        SELECT k.id, k.entry_code, k.project_id, p.name AS project_name,
               k.title, k.content, k.created_at, k.updated_at
        FROM knowledge_items k
        JOIN projects p ON k.project_id = p.id
        WHERE k.entry_code = ? COLLATE NOCASE
           OR CAST(k.id AS TEXT) = ?
        """,
        (cleaned_id, cleaned_id),
    ).fetchone()

    if row is None:
        raise ItemNotFoundError(f"Knowledge entry '{cleaned_id}' not found.")

    return KnowledgeItem(
        id=row["id"],
        entry_code=row["entry_code"],
        project_id=row["project_id"],
        project_name=row["project_name"],
        title=row["title"],
        content=row["content"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


# =============================================================================
# Deterministic Search
# =============================================================================

def search_knowledge_items(
    conn: sqlite3.Connection,
    query: Optional[str],
    project_name: Optional[str] = None,
) -> List[SearchResult]:
    """Search knowledge entries across all projects or within a single project.

    Uses parameterized SQLite LIKE with ESCAPE '\\' for deterministic ASCII
    case-insensitive matching across title and content.
    """
    if query is None or not query.strip():
        raise ValidationError("Search query cannot be empty or whitespace-only.")

    cleaned_query = query.strip()
    escaped = _escape_like_pattern(cleaned_query)
    pattern = f"%{escaped}%"

    target_project_id: Optional[int] = None
    if project_name is not None and project_name.strip():
        project = get_project_by_name(conn, project_name)
        if project is None:
            raise ProjectNotFoundError(f"Project '{project_name.strip()}' does not exist.")
        target_project_id = project.id

    if target_project_id is not None:
        sql = """
            SELECT k.entry_code, p.name AS project_name, k.title, k.content, k.created_at
            FROM knowledge_items k
            JOIN projects p ON k.project_id = p.id
            WHERE (k.title LIKE ? ESCAPE '\\' OR k.content LIKE ? ESCAPE '\\')
              AND k.project_id = ?
            ORDER BY k.id ASC
        """
        params = (pattern, pattern, target_project_id)
    else:
        sql = """
            SELECT k.entry_code, p.name AS project_name, k.title, k.content, k.created_at
            FROM knowledge_items k
            JOIN projects p ON k.project_id = p.id
            WHERE (k.title LIKE ? ESCAPE '\\' OR k.content LIKE ? ESCAPE '\\')
            ORDER BY k.id ASC
        """
        params = (pattern, pattern)

    rows = conn.execute(sql, params).fetchall()

    return [
        SearchResult(
            entry_code=row["entry_code"],
            project_name=row["project_name"],
            title=row["title"],
            snippet=_extract_snippet(row["content"], cleaned_query),
            created_at=row["created_at"],
        )
        for row in rows
    ]