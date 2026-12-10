# E01 Sprint Execution Guide

This directory contains the operational sprint documents and backlog for the E01 project. All work in E01 is conducted in focused, incremental sprints following the project governance rules defined in `docs/GOVERNANCE.md`.

---

## 1. Sprint Directory & Naming Convention

Each sprint has a dedicated directory inside `sprints/` to hold its specification, completion report, and any supporting artifacts:

```text
sprints/
├── README.md
├── TEMPLATE.md
├── backlog.md
└── SXX.Y/
├── sprint.md
├── completion_report.md
└── (supporting artifacts / spike notes / audit logs)
```


**Folder naming convention:** `sprints/SXX.Y/` (e.g., `sprints/S00.0/`, `sprints/S01.0/`, `sprints/S02.0/`)  
**Sprint ID convention:** `E01-S00`, `E01-S01`, `E01-S02`, etc.

---

## 2. Standard Sprint Lifecycle

Every sprint progresses through five explicit stages:

```text
[Proposed] ──> [Ready] ──> [In Progress] ──> [Verification] ──> [Completed]
```

1. **Proposed:** Sprint is documented in `sprints/backlog.md` with an initial objective and rationale.
2. **Ready:** A sprint directory `sprints/SXX.Y/` is created with `sprint.md` (based on `sprints/TEMPLATE.md`) defining scope, tasks, deliverables, and acceptance criteria.
3. **In Progress:** Work is actively underway on a dedicated branch (e.g., `feat/...`, `chore/...`).
4. **Verification:** Implementation is finished; all verification procedures and acceptance criteria checks are being executed and recorded.
5. **Completed:** All acceptance criteria are satisfied, verification results are documented in `completion_report.md`, and the work is reviewed.

> **Rule:** A sprint must **never** be marked `Completed` merely because implementation has stopped. It must fully satisfy its acceptance criteria with actual verification results recorded.

---

## 3. How to Execute a Sprint

1. **Initialize sprint folder:** Create `sprints/SXX.Y/` and copy `sprints/TEMPLATE.md` to `sprints/SXX.Y/sprint.md`.
2. **Define boundaries:** Fill in objective, context, included scope, explicit exclusions, and acceptance criteria before writing code.
3. **Create working branch:** Branch off `main` using descriptive naming: `chore/e01-sxx-...` or `feat/e01-sxx-...`.
4. **Implement incrementally:** Execute tasks adhering to the scope. Do not add out-of-scope tasks.
5. **Verify and record:** Run all tests and checks. Create `sprints/SXX.Y/completion_report.md` with actual results, deviations, and Git references.
6. **Submit for review:** Present the branch for review before merging into `main`.

---

## 4. Handling Blockers and Out-of-Scope Items

- **Blockers:** If a dependency or external issue blocks progress, document the blocker in `sprint.md` under Section 8 (*Risks and Dependencies*), notify the team, and pause implementation. Do not bypass blockers with undocumented hacks.
- **New ideas & follow-ups:** If a useful feature or follow-up idea arises during execution, do not expand sprint scope. Record it in `sprints/backlog.md` under *Discovered Tasks / Future Ideas*.

---

## 5. Architectural Proposals

If a sprint uncovers a structural limitation or an architectural improvement:
1. Do not silently implement the architectural change.
2. Follow the proposal workflow documented in `docs/GOVERNANCE.md` (Section G).
3. If approved, record the decision in `docs/decisions/ADR-XXX-<name>.md` and update relevant sprint tasks.

---

## 6. Updating the Backlog

When a sprint is started or completed, update its status in `sprints/backlog.md`. Keep the backlog current to reflect active priorities and planned sequences.
