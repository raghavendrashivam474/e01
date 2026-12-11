# E01 Project Backlog

This backlog tracks planned sprints, newly discovered tasks, and pending architectural proposals for E01.

> **Note:** Planned sprints represent identified next steps in project evolution, not pre-approved technical designs. Each sprint is scoped and evaluated formally when it moves to `Ready`.

---

## 1. Sprint Queue

| Sprint | Title | Status | Purpose |
| :--- | :--- | :--- | :--- |
| **E01-S00** | Project Governance & Sprint Foundation | Completed | Establish lightweight engineering governance, sprint workflow, and repository discipline. |
| **E01-S01** | First Working Slice | Completed | Deliver the first functional, locally runnable E01 application: project-aware knowledge capture, global cross-project text search, entry inspection, and persistent local storage, with a narrowly scoped ADR-recorded technology decision. |
| **E01-S02** | Existing Technology Audit | Proposed | Evaluate existing libraries, algorithms, and tools before selecting the initial technology stack. |
| **E01-S03** | Project Structure | Proposed | Establish the initial application structure after the preceding decisions. |

> **Note (E01-S01 re-scope, owner-approved):** E01-S01 has been re-scoped from *Vision and Scope* to *First Working Slice* to deliver an immediately usable first implementation, including a narrowly scoped technology decision recorded via ADR. E01-S02 and E01-S03 will be re-evaluated and re-scoped after E01-S01 completion, as their original purposes are partially absorbed by this slice.

---

## 2. Discovered Tasks & Follow-ups

Record out-of-scope tasks or technical improvements discovered during active sprints here for future prioritization.

| ID | Discovered In | Description | Status |
| :--- | :--- | :--- | :--- |
| **DISC-001** | E01-S01 | Evaluate SQLite FTS5 / Unicode tokenizers for full Unicode case-folding and ranked keyword retrieval. | Proposed |
| **DISC-002** | E01-S01 | Explore explicit cross-project relationship linking between knowledge items. | Proposed |
| **DISC-003** | E01-S01 | Evaluate hybrid / vector retrieval benchmarks against the deterministic S01 baseline. | Proposed |

---

## 3. Architectural Proposals

Record candidate architectural changes requiring review and an Architecture Decision Record (`docs/decisions/`) per `docs/GOVERNANCE.md`.

| Proposal | Summary | Target ADR | Status |
| :--- | :--- | :--- | :--- |
| **Initial E01-S01 Stack** | Python 3.10+ stdlib (`argparse`, `sqlite3`, `unittest`), explicit `src/` execution, `PRAGMA foreign_keys = ON`, `PRAGMA user_version`, and literal escaped ASCII case-insensitive substring search. | [`ADR-001`](../docs/decisions/ADR-001-initial-technology-selection.md) | Accepted |
