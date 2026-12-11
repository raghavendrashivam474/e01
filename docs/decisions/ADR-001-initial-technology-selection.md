# ADR-001 — Initial Technology Selection for E01-S01 (First Working Slice)

## Status
Accepted

## Context
E01 is a local-first connected knowledge exploration system evolving incrementally under the engineering governance established in `E01-S00` (`docs/GOVERNANCE.md`). Prior to `E01-S01`, the repository contained only governance and sprint documentation with no programming language, storage engine, CLI framework, or runtime dependencies selected.

`E01-S01` (*First Working Slice*) delivers `E01 v0.1`: a locally runnable CLI application supporting multi-project registration, project-associated knowledge capture, project-specific listing, deterministic cross-project and project-filtered text search, full entry inspection, and persistent local storage under `data/`.

## Problem
Delivering `E01 v0.1` requires selecting a minimal, maintainable, local-first technology stack covering:
1. Implementation language and runtime.
2. CLI command parsing and execution strategy from a `src/` layout.
3. Persistent local storage with referential integrity and repeatable initialization.
4. Deterministic cross-project text search.
5. Automated testing with isolated temporary databases.

The selection must avoid external server infrastructure, unnecessary third-party packages, and premature AI/vector/graph complexity while establishing a reliable baseline against which future retrieval mechanisms can be evaluated.

## Decision
We adopt a zero-external-dependency **Python 3.10+ Standard Library** stack for `E01-S01`:

1. **Language & Runtime:** Python 3.10+ using only standard-library modules for runtime execution.
2. **Application Layout & Execution Strategy:**
   - Source code resides under `src/e01/` (`__init__.py`, `__main__.py`, `models.py`, `db.py`, `repository.py`, `cli.py`) and automated tests under `tests/`.
   - Because `python -m e01` does not automatically discover `src/e01/` from a raw checkout, we provide a minimal PEP 621 `pyproject.toml` defining the `e01` console entry point (`e01 = "e01.cli:main"`) for editable installation (`python -m pip install --no-build-isolation --no-deps -e .`), alongside direct zero-install execution via `PYTHONPATH=src python -m e01` (or `$env:PYTHONPATH="src"; python -m e01` in PowerShell).
   - `tests/__init__.py` automatically prepends `src/` to `sys.path` so `python -m unittest discover -s tests -v` runs directly from a fresh checkout without prior installation steps.
3. **CLI Interface:** Python `argparse` supporting subcommands (`project add`, `project list`, `item add`, `item list`, `item show`, and `search`). The CLI is an initial delivery interface, not a permanent product-interface decision.
4. **Persistent Storage & Database Initialization:**
   - SQLite via Python's built-in `sqlite3` module, defaulting to `data/e01.db` (ignored by `.gitignore`) and configurable via `--db` or `E01_DB_PATH` for test and workflow isolation.
   - Every SQLite connection explicitly enables foreign-key enforcement upon opening: `connection.execute("PRAGMA foreign_keys = ON")`.
   - All SQL queries use parameterized placeholders (`?`). Write operations execute inside explicit transactions.
   - Schema initialization is idempotent (`CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS`) and tracks schema version via `PRAGMA user_version = 1` without introducing an external migration framework.
5. **Deterministic Search & Case-Sensitivity Boundaries:**
   - Search uses parameterized SQLite `LIKE ? ESCAPE '\'` queries across entry `title` and `content` (with optional project filtering).
   - Literal `%`, `_`, and `\` characters in user search queries are escaped before constructing the `%query%` substring pattern so queries always match literal substrings.
   - **Explicit Unicode Limitation:** SQLite's built-in `LIKE` operator (and `COLLATE NOCASE`) performs case-insensitive folding for ASCII characters (`A-Z` / `a-z`) only; it does not provide full Unicode case-folding. E01-S01 documents this boundary explicitly rather than claiming full Unicode case-insensitivity.
6. **Component Separation:**
   - `models.py` (domain dataclasses), `db.py` (connection, PRAGMAs, schema initialization), `repository.py` (parameterized CRUD and search queries), and `cli.py` (argument parsing and output formatting) are separated to reduce coupling and make future evolution easier. This separation does not guarantee that future vector, graph, or advanced retrieval architectures can be introduced without evolving existing interfaces.
7. **Automated Testing:** Python's standard `unittest` framework using temporary directories/files (`tempfile.TemporaryDirectory`) so tests never touch `data/e01.db`.

## Alternatives Considered
- **Compiled Languages (Rust / Go) or Node.js/TypeScript:** Provide strong ecosystems or single-binary builds, but add compiler/bundler toolchains or `node_modules` dependency trees unnecessary for a v0.1 local slice.
- **Third-Party Python CLI/ORM Libraries (`click`, `typer`, `SQLAlchemy`, `pydantic`):** Ergonomic for larger systems, but introduce external package dependencies where `argparse`, `dataclasses`, and `sqlite3` are completely sufficient.
- **Flat JSON / File Storage:** Lacks atomic write guarantees, concurrent safety, and storage-enforced referential integrity between projects and knowledge entries.
- **External Database Servers (PostgreSQL, etc.):** Violates local-first, zero-external-infrastructure requirements.
- **SQLite FTS5 / Embeddings / Semantic Search:** Premature for S01; FTS5 tokenization or vector ranking would obscure the deterministic baseline needed to measure future retrieval improvements.

## Consequences
### Positive
- Zero third-party runtime dependencies; runs on any standard Python 3.10+ installation.
- Enforced referential integrity (`PRAGMA foreign_keys = ON`), transactional safety, and schema versioning (`PRAGMA user_version = 1`) within a single local file.
- Predictable, deterministic literal substring search (`ESCAPE '\'`) as a clean baseline for future retrieval experiments.
- Reproducible execution and testing on Windows and POSIX environments.

### Trade-offs & Limitations
- Case-insensitive matching in SQLite `LIKE` is limited to ASCII characters; full Unicode case-folding and ranked/semantic retrieval are deferred to future sprints.
- Editable installation via `pyproject.toml` generates `src/e01.egg-info/`, requiring a minimal `.gitignore` addition (`*.egg-info/`, `build/`, `dist/`) when `pyproject.toml` is introduced.