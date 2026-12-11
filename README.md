# E01

A local-first connected knowledge exploration experiment.  
The project explores practical ways to combine existing technologies for representing, connecting, and exploring information.

**Project name:** E01 (working identifier)  
**Status:** Experimental (v0.1 — First Working Slice)

## Development Approach

E01 evolves incrementally through small, single-outcome sprints. Rather than prematurely designing complex custom systems, the project prioritizes existing, mature libraries and established methods, documenting engineering and architectural decisions as the system grows.

## Project Governance & Sprint Documentation

- **Engineering Governance:** [`docs/GOVERNANCE.md`](docs/GOVERNANCE.md) — Development philosophy, scope discipline, engineering standards, and architectural change rules.
- **Architecture Decision Records:** [`docs/decisions/`](docs/decisions/) — Directory for accepted Architecture Decision Records ([`ADR-001`](docs/decisions/ADR-001-initial-technology-selection.md)).
- **Sprint Execution Guide:** [`sprints/README.md`](sprints/README.md) — Sprint lifecycle, naming conventions, and execution procedures.
- **Sprint Template:** [`sprints/TEMPLATE.md`](sprints/TEMPLATE.md) — Standard template for defining and recording sprints.
- **Project Backlog:** [`sprints/backlog.md`](sprints/backlog.md) — Planned sprints, discovered tasks, and architectural proposals.

---

## E01 v0.1 — Quickstart & Usage

E01 v0.1 is a local-first, project-aware knowledge registry with deterministic cross-project text retrieval and zero third-party runtime dependencies (Python 3.10+ standard library).

### Requirements

- Python 3.10 or higher.
- No third-party packages required for runtime execution.

### Execution Strategies

**Option A: Direct Execution (Zero Install)**

```bash
# POSIX / Bash
PYTHONPATH=src python -m e01 --help

# PowerShell
$env:PYTHONPATH = "src"
python -m e01 --help

```

**Option B: Editable Installation**

```bash
python -m pip install --no-build-isolation --no-deps -e .
e01 --help

```

### CLI Command Reference

#### 1. Project Management

```bash
# Register projects (unique, ASCII case-insensitive)
e01 project add NAV --description "Navigation and routing experiments"
e01 project add SONAR
e01 project add Syaahi

# List registered projects
e01 project list

```

#### 2. Knowledge Capture & Listing

```bash
# Add knowledge entry (with CLI flags or interactive prompt)
e01 item add --project SONAR --title "Persistent telemetry" --content "Previous work explored device registration and persistent telemetry storage."

# List entries belonging to a project
e01 item list --project SONAR

# Inspect full entry contents by code or numeric ID
e01 item show K-001

```

#### 3. Deterministic Search

```bash
# Search across all registered projects (default)
e01 search "persistent"

# Narrow search to a specific project
e01 search "persistent" --project SONAR

```

### Storage & Data Isolation

* Persistent data is stored locally in SQLite at `data/e01.db` by default (excluded from version control via `.gitignore`).
* For test isolation or custom storage locations, use the `--db <path>` flag or set `E01_DB_PATH`.
* Referential integrity is enforced on every connection (`PRAGMA foreign_keys = ON`) and schema versions are tracked via `PRAGMA user_version = 1`.

### Running Automated Tests

```bash
python -m unittest discover -s tests -v

```

```