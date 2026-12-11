"""Domain data models and application exceptions for E01."""

from dataclasses import dataclass


class E01Error(Exception):
    """Base exception for expected E01 domain and operational errors."""


class ValidationError(E01Error):
    """Raised when user input fails validation rules."""


class DuplicateProjectError(E01Error):
    """Raised when attempting to register a project name that already exists."""


class ProjectNotFoundError(E01Error):
    """Raised when a referenced project does not exist."""


class ItemNotFoundError(E01Error):
    """Raised when a requested knowledge entry does not exist."""


class DatabaseError(E01Error):
    """Raised when database initialization or schema validation fails."""


@dataclass(frozen=True)
class Project:
    """Represents a registered project in E01."""

    id: int
    name: str
    description: str
    created_at: str


@dataclass(frozen=True)
class KnowledgeItem:
    """Represents a stored knowledge entry associated with a project."""

    id: int
    entry_code: str
    project_id: int
    project_name: str
    title: str
    content: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SearchResult:
    """Represents a deterministic text search match across knowledge entries."""

    entry_code: str
    project_name: str
    title: str
    snippet: str
    created_at: str