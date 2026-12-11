# Engineering Post-Implementation Report: Sprint E01-S01 (First Working Slice)

**To:** Senior Engineering Reviewer / Lead Architect  
**Branch:** `feat/e01-s01-first-working-slice`  
**Base Commit:** `e0fa03e` (`main` / tag `v-S00.0`)  
**Head Commit:** `c851761` (11 atomic commits ahead of `main`)  
**Sprint Status:** Completed — Ready for Review & Merge Handoff  
**Verification Suite:** 60 / 60 Automated Unit & Integration Tests Passing (`4.53s`)

---

## Executive Summary

Sprint **E01-S01** re-scoped the original documentation-only roadmap into a vertical delivery slice to produce **E01 v0.1**: a functional, local-first, project-aware knowledge registry and cross-project deterministic search CLI.

The implementation was executed incrementally across 8 logical blocks (`Block 0` through `Block 7`), strictly adhering to a zero-external-dependency Python 3.10+ standard library architecture (`sqlite3`, `argparse`, `unittest`, `pathlib`, `dataclasses`). No AI, vector embeddings, LLM dependencies, or external frameworks were introduced.

Below is the complete engineering breakdown of **what** was implemented, **how** the system is architected under the hood, **what technical and operational problems we hit during implementation**, and **how each was mitigated**.

---

## 1. What Was Implemented

### 1.1 Architectural & Governance Artifacts
1. **Sprint Specification (`sprints/S01.0/sprint.md`):** Formalized the re-scoped S01 goal, 18 acceptance criteria (`AC-01` through `AC-18`), explicit anti-scope boundaries, and architectural invariants.
2. **Architecture Decision Record (`docs/decisions/ADR-001-initial-technology-selection.md`):** Recorded the narrow technology selection for v0.1 (Python 3.10+ stdlib, SQLite3 with `PRAGMA user_version = 1`, `argparse` CLI, `unittest` suite) and explicitly documented its trade-offs and boundaries (such as ASCII-only case-folding in standard SQLite `LIKE` / `COLLATE NOCASE`).
3. **Backlog & Completion Records (`sprints/backlog.md`, `sprints/S01.0/completion_report.md`, `README.md`):** Updated the project status to `v0.1`, added a reproducible quickstart and CLI reference to `README.md`, logged discovered future tasks (`DISC-001` through `DISC-003`), and produced the sprint completion report.

### 1.2 Core Application Package (`src/e01/`)
| File | Responsibility | Key Components |
| :--- | :--- | :--- |
| `src/e01/__init__.py` | Package metadata | Defines `__version__ = "0.1.0"`. |
| `src/e01/__main__.py` | Module execution entry point | Enables `python -m e01` and routes exit codes to `sys.exit()`. |
| `src/e01/models.py` | Domain models & exception hierarchy | Immutable dataclasses (`Project`, `KnowledgeItem`, `SearchResult`) and structured exceptions (`E01Error`, `ValidationError`, `DuplicateEntityError`, `EntityNotFoundError`, `DatabaseError`). |
| `src/e01/db.py` | SQLite lifecycle & schema management | `resolve_db_path()`, `get_connection()`, `init_db()`, `SCHEMA_VERSION = 1`. |
| `src/e01/repository.py` | Data access & business invariants | `create_project()`, `list_projects()`, `get_project_by_name()`, `create_knowledge_item()`, `list_knowledge_items_by_project()`, `get_knowledge_item()`, `search_knowledge_items()`, `_escape_like_pattern()`. |
| `src/e01/cli.py` | CLI parser, command handlers & formatting | `build_parser()`, `main()`, handlers for `project add/list`, `item add/list/show`, `search`, and `_build_snippet()`. |
| `pyproject.toml` | PEP 621 packaging metadata | Defines `[project.scripts] e01 = "e01.cli:main"` with zero runtime dependencies. |

### 1.3 Automated Verification Suite (`tests/`)
* `tests/test_foundation.py` (5 tests): Schema initialization, idempotency, foreign key enforcement on every connection, schema version mismatch rejection, and CLI `--help`.
* `tests/test_projects.py` (18 tests): Project creation, whitespace trimming, original casing preservation, ASCII case-insensitive uniqueness, sorting, and CLI exit code contracts.
* `tests/test_items.py` (19 tests): Knowledge item creation, sequential `K-NNN` code generation, full untruncated content storage, interactive stdin prompt fallback, `item list`, `item show` (by `K-NNN` or integer ID), and error paths.
* `tests/test_search.py` (16 tests): Cross-project global substring search, `--project` filtered search, title vs. content matching, literal SQL wildcard escaping (`%`, `_`, `\`), and empty query rejection.
* `tests/test_integration.py` (2 comprehensive lifecycle tests): Multi-step workflow across database close/reopen cycles and true OS-level subprocess executions (`subprocess.run([sys.executable, "-m", "e01", ...])`).

---

## 2. How It Was Implemented (Technical Mechanics)

### 2.1 Database Initialization, Foreign Keys & Schema Versioning (`src/e01/db.py`)
* **Connection Factory:** Every database interaction goes through `get_connection(db_path)`. Upon opening a connection, it immediately sets `conn.row_factory = sqlite3.Row` and executes `PRAGMA foreign_keys = ON;`.
* **Schema Versioning:** `init_db()` checks `PRAGMA user_version`.
  * If `user_version == 0` (fresh database), it creates the `projects` and `knowledge_items` tables along with indexes (`idx_knowledge_items_project_id`, `idx_knowledge_items_code`) and sets `PRAGMA user_version = 1` inside an atomic transaction.
  * If `user_version == 1`, it runs `CREATE TABLE IF NOT EXISTS` idempotently.
  * If `user_version > 1`, it raises a `DatabaseError` to prevent an older v0.1 binary from corrupting a newer schema.
* **Path Resolution:** Database location resolves in priority order:
  1. Explicit `--db <path>` CLI argument.
  2. `E01_DB_PATH` environment variable.
  3. Default `<repo_root>/data/e01.db` (automatically creating parent directories if missing).

### 2.2 Project Registry & Case-Preserving Uniqueness (`src/e01/repository.py`)
* The `projects` table defines `name TEXT NOT NULL UNIQUE COLLATE NOCASE`.
* When a user registers `"Syaahi"`, the exact casing `"Syaahi"` is stored and displayed in all outputs, but attempts to register `"syaahi"` or `"SYAAHI"` are caught both by a pre-insert lookup (`SELECT ... WHERE name = ? COLLATE NOCASE`) and the database constraint, raising `DuplicateEntityError("Project 'Syaahi' already exists.")`.

### 2.3 Stable `K-NNN` Identifier Generation (`src/e01/repository.py`)
* Users need human-friendly, citable identifiers (`K-001`, `K-002`, ..., `K-1000`) rather than raw integer primary keys, while relational integrity still benefits from `INTEGER PRIMARY KEY AUTOINCREMENT`.
* Inside a single `with conn:` transaction in `create_knowledge_item()`:
  1. The row is inserted with a temporary placeholder `code = ""`.
  2. `cursor.lastrowid` retrieves the SQLite-assigned sequential integer `id`.
  3. `code = f"K-{item_id:03d}"` formats the stable identifier (3-digit zero-padded up to `K-999`, expanding cleanly to `K-1000+` without truncation).
  4. `UPDATE knowledge_items SET code = ? WHERE id = ?` finalizes the record before the transaction commits.
* `get_knowledge_item()` accepts either the canonical code (`K-001`, case-insensitive) or raw integer strings (`1`), normalizing lookup seamlessly.

### 2.4 Deterministic Substring Search & Wildcard Escaping (`src/e01/repository.py` & `src/e01/cli.py`)
* **Wildcard Escaping:** Standard SQL `LIKE` treats `%` and `_` as wildcards. In technical notes (which frequently contain snake_case identifiers like `init_db` or percentages like `100%`), unescaped `LIKE` queries produce false positives. We implemented `_escape_like_pattern(query)`:
  ```python
  def _escape_like_pattern(raw: str) -> str:
      escaped = raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
      return f"%{escaped}%"
  ```
  coupled with parameterized SQL:
  ```sql
  WHERE (ki.title LIKE ? ESCAPE '\' COLLATE NOCASE
     OR ki.content LIKE ? ESCAPE '\' COLLATE NOCASE)
  ```
* **Context-Aware Snippet Generation:** In `cli.py::_build_snippet()`, when a search query matches inside a long `content` body, the CLI locates the first case-insensitive match offset and extracts a window around the match (prefixing and suffixing with `...` when truncated) while `item show <ID>` always prints the full, untruncated body.

---

## 3. Problems Encountered & How We Mitigated Them

During the incremental execution of the sprint, we encountered six specific technical and operational friction points. Here is the candid breakdown of what happened and how each was resolved:

### Problem 1: PowerShell Double-Quoted Here-String Backtick Interpolation
* **What Happened:** During Block 1 (creating `ADR-001-initial-technology-selection.md`) and early Block 7A/7D drafts, PowerShell scripts used double-quoted strings (`@"..."@` or `"..."`) containing Markdown inline code backticks (e.g., `` (`argparse` ``). In PowerShell, the backtick `` ` `` is the escape character inside double quotes (where `` `a `` is interpreted as the ASCII Alert/Bell control character `0x07`). This silently stripped the opening backtick and ate the `a`, producing `(rgparse` in `ADR-001` and causing exact string-replacement assertions on `README.md` and `sprints/backlog.md` to fail.
* **How We Mitigated It:**
  1. Immediately inspected the git diff in Block 1, caught the corrupted `(rgparse` substring before committing, and repaired the file.
  2. Standardized all subsequent PowerShell file-generation blocks to strictly use **single-quoted literal here-strings (`@'...'@`)**, which disable all PowerShell variable and backtick escaping.
  3. For surgical edits to existing markdown files (`README.md`, `sprint.md`, `backlog.md`), we abandoned fragile multi-line string-literal matching in favor of **line-anchored slicing and regex replacement**, verifying every change via `git diff` prior to commit.

### Problem 2: `unittest discover` Module Resolution Without Package Installation
* **What Happened:** In Block 2, when executing `python -m unittest discover -s tests -v` on a clean checkout without first setting `PYTHONPATH=src` or running `pip install -e .`, Python's test runner threw `ModuleNotFoundError: No module named 'e01'`. Even though `tests/__init__.py` modified `sys.path`, `unittest discover` imports individual `test_*.py` files directly before package initialization when `-s tests` is passed as the start directory.
* **How We Mitigated It:**
  1. Added a deterministic path-bootstrap header at the top of every `tests/test_*.py` module:
     ```python
     SRC_DIR = Path(__file__).resolve().parents[1] / "src"
     if str(SRC_DIR) not in sys.path:
         sys.path.insert(0, str(SRC_DIR))
     ```
  2. Documented both supported CLI execution strategies in `README.md` (`PYTHONPATH=src python -m e01` for zero-install execution, and `pip install -e .` for global `e01` binary execution). As a result, `python -m unittest discover -s tests` now runs cleanly out-of-the-box in any environment.

### Problem 3: Substring Search Semantics vs. Morphological Suffix Variations
* **What Happened:** In Block 5 (`tests/test_search.py`), an initial test case inserted an item containing the word `"persistence"` and searched for the query `"persistent"`. The test failed with `0 results found`. Because our search engine is a deterministic literal substring matcher (`LIKE '%persistent%'`), `"persistent"` (ending in `-ent`) is not a substring of `"persistence"` (ending in `-ence`).
* **How We Mitigated It:**
  1. Rather than introducing ad-hoc query stemming (which would violate deterministic substring predictability in S01), we updated the test suite to explicitly verify both behaviors:
     * Searching `"persistent"` matches items containing `"persistent"`.
     * Searching the shared stem `"persist"` matches both `"persistent"` and `"persistence"`.
  2. Logged full-text tokenization and stemming (`SQLite FTS5`) as **DISC-001** in `sprints/backlog.md` for evaluation in Sprint S02.

### Problem 4: SQLite's Connection-Scoped Foreign Key Enforcement & ASCII Case-Folding Boundary
* **What Happened:** SQLite has two well-known engine quirks:
  1. `PRAGMA foreign_keys` defaults to `OFF` on every new connection, meaning `FOREIGN KEY (project_id) REFERENCES projects(id)` is silently ignored unless explicitly enabled per connection.
  2. SQLite's built-in `COLLATE NOCASE` and `LIKE` operator only perform case-folding for the 26 ASCII characters (`A-Z` / `a-z`), leaving non-ASCII Unicode characters case-sensitive.
* **How We Mitigated It:**
  1. Enforced `conn.execute("PRAGMA foreign_keys = ON;")` inside `db.py::get_connection()` so no connection can ever be opened without relational integrity active, backed by `test_foreign_keys_enforced_on_every_connection`.
  2. Refused to over-claim full Unicode case-insensitivity: we documented the exact ASCII-only boundary in `ADR-001`, `README.md`, code docstrings, and `sprints/S01.0/sprint.md`, and logged Unicode tokenizer evaluation under `DISC-001`.

### Problem 5: Out-of-Scope `--tags` Flag in Initial Live CLI Demo Script
* **What Happened:** When running the first draft of the live CLI demonstration in Block 7E, the demo script passed `--tags "..."` to `e01 item add`. Because tagging was intentionally excluded from the S01 schema to keep the first working slice minimal (`id`, `code`, `project_id`, `title`, `content`, `created_at`, `updated_at`), `argparse` rightly rejected the unrecognized `--tags` argument with exit code `2`. Consequently, steps 4–9 of that first demo run operated against an empty `knowledge_items` table.
* **How We Mitigated It:**
  1. Stripped the out-of-scope `--tags` flag from the Block 7E demonstration script and re-ran the entire 10-step live demonstration.
  2. Confirmed all 6 items (`K-001` through `K-006`) were captured across `NAV`, `SONAR`, and `Syaahi`, persisted across independent OS subprocess invocations, returned accurate cross-project and project-scoped search results, and displayed full details via `item show`.

### Problem 6: PowerShell Scalar Unrolling in Repository Integrity Check
* **What Happened:** In the first run of Block 7F (Repository Integrity Verification), the check `Get-ChildItem -Path "data" -File | Select-Object -ExpandProperty Name` returned a single string `".gitkeep"`. Because PowerShell unrolls single-item pipelines into a scalar `System.String` rather than a 1-element `Object[]`, checking `$dataFiles[0] -eq ".gitkeep"` evaluated `".[0]"` (`"."`), triggering a false-positive `FAIL: data/ contains unexpected files: .gitkeep`.
* **How We Mitigated It:**
  1. Wrapped the pipeline in PowerShell's array subexpression operator `@(...)` (`$dataFiles = @(Get-ChildItem ...)`), forcing array semantics regardless of element count.
  2. Re-ran Block 7F, confirming all 5 integrity stages pass cleanly.

---

## 4. Acceptance Criteria Verification Summary (AC-01 to AC-18)

| ID | Criterion Summary | Verification Mechanism | Status |
| :--- | :--- | :--- | :---: |
| **AC-01** | `sprints/S01.0/sprint.md` exists and follows template | File inspection & `git log aef347e` | **PASS** |
| **AC-02** | `ADR-001` recorded in `docs/decisions/` and linked in `README.md` | File inspection & `git log 9c9d72e` | **PASS** |
| **AC-03** | Runnable locally from clean checkout via documented commands | `test_integration.py` & Block 7E live demo | **PASS** |
| **AC-04** | Register named project with optional description | `test_projects.py` (`project add`) | **PASS** |
| **AC-05** | List all registered projects | `test_projects.py` (`project list`) | **PASS** |
| **AC-06** | Reject empty, whitespace-only, or duplicate project names | `test_projects.py` (ASCII case-insensitive check) | **PASS** |
| **AC-07** | Add knowledge item (`project`, `title`, `content`) | `test_items.py` (`item add` flags & interactive) | **PASS** |
| **AC-08** | Reject knowledge items for non-existent projects | `test_items.py` & foreign key pragma test | **PASS** |
| **AC-09** | Reject empty/whitespace-only item title or content | `test_items.py` (`ValidationError` checks) | **PASS** |
| **AC-10** | Assign stable identifier (`K-NNN`) & creation timestamp | `test_items.py::test_stable_sequential_identifiers` | **PASS** |
| **AC-11** | List knowledge items for a specific project | `test_items.py` (`item list --project <name>`) | **PASS** |
| **AC-12** | Inspect full untruncated details of a specific item by ID | `test_items.py` (`item show K-001`) | **PASS** |
| **AC-13** | Global search across all projects matching title or content | `test_search.py` (`search <query>`) | **PASS** |
| **AC-14** | Optional project-filtered search (`--project <name>`) | `test_search.py` (`search <query> --project`) | **PASS** |
| **AC-15** | Search results display ID, project, title, and snippet | `test_search.py` & Block 7E output | **PASS** |
| **AC-16** | Persistence across process termination and restart | `test_integration.py::test_subprocess_cli_workflow` | **PASS** |
| **AC-17** | Automated tests pass via standard test runner command | `python -m unittest discover -s tests` (60/60 OK) | **PASS** |
| **AC-18** | Root `README.md` documents setup, commands, and test execution | `README.md` (`git log d424f61`) | **PASS** |

---

## 5. Branch & Repository State for Review Handoff

* **Protected Baseline Files (`main` / `v-S00.0`):** `git diff main..HEAD` confirms zero modifications to `docs/GOVERNANCE.md`, `sprints/README.md`, `sprints/TEMPLATE.md`, `sprints/S00.0/sprint.md`, `sprints/S00.0/completion_report.md`, and `data/.gitkeep`.
* **Data Isolation:** `data/` contains only `.gitkeep`. All test databases use `tempfile.TemporaryDirectory()`, and the live demo database was cleaned up on exit.
* **Commit History (`main..feat/e01-s01-first-working-slice`):**
  * `aef347e` `docs: add E01-S01 sprint specification and update backlog re-scope`
  * `9c9d72e` `docs: record ADR-001 initial technology selection for E01-S01`
  * `015fbb3` `feat: establish minimal E01 CLI and SQLite foundation (Block 2)`
  * `3a861e7` `feat: implement project registry commands (Block 3)`
  * `82e4cb9` `feat: implement knowledge capture, listing, and inspection (Block 4)`
  * `5c5d7d9` `feat: implement deterministic global and project-filtered search (Block 5)`
  * `f31e6c9` `test: add end-to-end integration and subprocess restart verification (Block 6)`
  * `d424f61` `docs: update README with v0.1 quickstart and usage instructions`
  * `971b300` `docs: record E01-S01 completion report`
  * `03f0c82` `docs: mark E01-S01 completed and record completion summary in sprint.md`
  * `c851761` `docs: mark E01-S01 completed in backlog and record discovered tasks`

The branch `feat/e01-s01-first-working-slice` is clean, verified, and ready for your review, merge into `main`, and release tagging (`v-S01.0`).