# E01 Engineering Governance

This document establishes the engineering principles, workflow, and change-control rules for the E01 project. It ensures E01 evolves incrementally, understandably, and safely without unnecessary bureaucracy.

---

## A. Development Philosophy

1. **Incremental development:** Deliver small, verifiable increments over large, uncontrolled implementations.
2. **Single primary outcome:** Every sprint must focus on one primary outcome.
3. **Reuse over custom invention:** Prefer existing, mature libraries, algorithms, and tools before creating custom solutions.
4. **Simplicity first:** Avoid premature abstraction and unwarranted architectural complexity.
5. **Maintainability:** Keep all implementations understandable, testable, and maintainable.
6. **Justified dependencies:** Do not introduce external dependencies without an explicit, documented reason.
7. **Non-destructive evolution:** Preserve existing working functionality and repository content when introducing changes.
8. **Traceable decisions:** Document important engineering and architectural decisions as they are made.

---

## B. Sprint Management

### Sprint Identification
Sprints follow a sequential naming convention:
`E01-S00`, `E01-S01`, `E01-S02`, and so on.

### Required Sprint Structure
Every sprint specification must define:
- Sprint ID and title
- Objective
- Context and existing state
- Scope
- Explicit exclusions
- Implementation tasks
- Expected deliverables
- Acceptance criteria
- Verification procedure
- Risks or dependencies (where applicable)
- Completion summary

### Sprint Focus
- A sprint must have one clear primary outcome.
- Tasks that do not directly contribute to that outcome must not silently enter the sprint.
- New ideas, follow-up tasks, or out-of-scope improvements discovered during execution must be recorded in `sprints/backlog.md` for future evaluation.

---

## C. Scope Management

- **No silent scope expansion:** Do not expand the scope of an active sprint without explicitly documenting the reason.
- **No speculative features:** Implement only what is required to satisfy the current sprint objective and acceptance criteria.
- **No opportunistic redesign:** Do not introduce architectural changes merely because an alternative appears more interesting.
- **Handling limitations:** If implementation reveals a genuine technical or design limitation, document the limitation clearly and propose a solution rather than bypassing sprint boundaries.
- **Boundary awareness:** Any change affecting existing interfaces, data structures, dependencies, or system boundaries requires explicit documentation.

---

## D. Engineering Standards

All implementation work in E01 must adhere to practical engineering discipline:
- **Readability and maintainability:** Write clear, straightforward code that another developer can understand without informal explanations.
- **Clear module responsibilities:** Each module or component should have a well-defined, single responsibility.
- **Consistent naming:** Use descriptive, consistent naming conventions across files, symbols, and documentation.
- **Small, traceable changes:** Structure work so changes are easy to inspect, review, and trace back to sprint tasks.
- **Explicit error handling:** Handle failure modes predictably and clearly; avoid silent failures.
- **Testability:** Design components so their behavior can be verified deterministically.
- **Decision comments:** Document non-obvious implementation decisions and trade-offs where they occur.
- **Dependency discipline:** Keep dependencies minimal and explicitly justified; do not add unused or speculative packages.

*Note: Specific programming languages, frameworks, and application architectures are determined through dedicated technology evaluation sprints, not assumed in advance.*

---

## E. Testing and Verification

- **Tests for new functionality:** New implementation functionality must include appropriate automated tests.
- **Test integrity:** Existing tests must never be deleted, weakened, or bypassed merely to make a change pass.
- **Regression checks:** Relevant existing tests must be executed after modifications.
- **Honest reporting:** Developers must report actual verification and test results, never assumed results.
- **Disclosure:** Any known limitations, skipped checks, or failing verifications must be explicitly disclosed in the sprint completion summary.
- **Documentation and governance verification:** Governance-only or documentation-only sprints must be verified for completeness, internal consistency, accurate file references, and clean repository state.

---

## F. Git and Version Control

### Commit Discipline
- Make small, logical, descriptive commits.
- Follow the commit message convention:
  `<type>: <short description>`
- Examples:
  - `docs: establish project governance`
  - `docs: add sprint execution template`
  - `refactor: simplify information storage`

### Repository Safety Rules
- **Branch workflow:** Use a dedicated working branch for sprint work (for example, `chore/e01-s00-governance`) rather than committing substantive changes directly to `main`.
- **History integrity:** Do not rewrite published Git history and do not force-push.
- **File and branch preservation:** Do not delete existing files or branches without an explicit reason and approval.
- **Pre-integration review:** Always inspect `git status` and the full `git diff` to verify all changes before integrating work into `main`.
- **Configuration stability:** Do not modify repository settings, branch protection rules, remote configurations, or GitHub automation unless explicitly assigned in a sprint.

---

## G. Architectural Change Management

E01 is an experimental project, and its architecture may evolve as better approaches are discovered. Architectural flexibility is permitted, but undocumented architectural changes are prohibited.

### Proposing an Architectural Change
Do not implement a major architectural change merely because it seems beneficial. Before implementation, a proposal must be documented and reviewed. The proposal must:
1. Describe the existing condition.
2. Identify the specific problem or limitation.
3. Explain why the current approach is insufficient.
4. Describe the proposed change.
5. Identify affected components and interfaces.
6. Evaluate migration and compatibility implications.
7. Consider simpler alternatives.
8. Describe the expected benefits and trade-offs.
9. Record an Architecture Decision Record (ADR) when the change is accepted.

### Architecture Decision Records (ADRs)
Accepted (and formally evaluated) architectural decisions are stored in:
`docs/decisions/`

**Naming Convention:**
`ADR-001-<short-description>.md` (numbered sequentially: `ADR-001`, `ADR-002`, etc.)

**Required ADR Sections:**
- **Status:** `Proposed`, `Accepted`, `Rejected`, or `Superseded`
- **Context:** The existing state and constraints.
- **Problem:** The limitation or question requiring a decision.
- **Decision:** The chosen approach.
- **Alternatives Considered:** Other options evaluated, including simpler choices.
- **Consequences:** Expected benefits, trade-offs, and migration impact.

---

## H. Documentation Standards

- **Reflect reality:** Documentation must describe the actual state of the repository and implementation, not an imagined or unbuilt future state.
- **Keep synchronized:** Update relevant documentation whenever a change alters:
  - Project structure
  - Interfaces
  - Dependencies
  - Data representation
  - Architectural boundaries
  - Development procedures
- **Single source of truth:** Avoid duplicating the same information across multiple documents; reference canonical documents instead.
