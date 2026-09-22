# Implementation Plan — Employee Leave Management System

| Field | Value |
|---|---|
| System | Employee Leave Management System (ELMS), Version 1 MVP |
| Document version | 1.0 |
| Date | 22 September 2026 |
| Prepared by | Planning Agent (Technical Project Planner) |
| Upstream inputs | `requirements.md` v3.0 (Baselined), `architecture.md` v1.0, `design-review.md` v1.0 |
| Governance | `agents/planning-agent.md` v1.0 |
| Status | Ready for Jira backlog generation |

**Baseline consumed:** 47 functional requirements, 32 business rules, 6 non-functional requirements, across 8 epics, 55 stories, and 6 Major design-review conditions. Every story and task below traces to an FR, BR, or a named `DR-nn` finding.

---

## 1. Planning Overview

### 1.1 Documents planned from

| Document | Version | Status carried forward |
|---|---|---|
| `requirements.md` | 3.0 | Baselined — read-only |
| `architecture.md` | 1.0 | Structure and module boundaries endorsed by design review |
| `design-review.md` | 1.0 | **Approved with Conditions** — 0 Blockers, 6 Majors, 9 Minors, 5 Observations |

### 1.2 Method

Each of the three upstream documents was read in full before planning began: requirements first (to build an independent FR/BR inventory), then architecture (module decomposition, traceability matrix, §15 Jira handoff), then the design review (the six Major conditions and their epic gates, and the two epic-list corrections R-10 and R-11).

The epic candidates in `architecture.md` §15.1 were corrected per `design-review.md` §10.4 before being treated as final:

- **R-10** — Epic **E4**'s module list is corrected to `balances` only (`LeaveBalanceMovement` lives in `balances`, not `audit`, per `architecture.md` §5.9).
- **R-11** — **FR-026** ("deduct the leave days from the balance at the point of approval") is assigned to Epic **E6** only. Epic **E5**'s requirement list no longer carries "FR-026 (partial)".

Every story-seed title in `architecture.md` §15.5 was expanded into a full story with acceptance criteria. Every Major finding's condition was converted into a scheduled resolution task — see §7.

### 1.3 Headline plan

Eight epics, 55 stories, structured for a single developer building in the risk-first order `architecture.md` §15.3 already established: the domain rules engine first (zero dependencies, highest correctness risk), the balance model and approval transaction next (the two areas the design review's Major findings cluster around), and the read-only reporting layer last (lowest risk, the correct place to absorb a schedule slip).

The six Major conditions are not a separate workstream. Each is threaded into the sequence as the first task of the story it would otherwise silently gate — three in Epic E1, two in Epic E4, one in Epic E6 (plus one E6 verification task performed early, during E1). No epic in `design-review.md` §10.4's "may not proceed" list starts before its condition closes.

---

## 2. Implementation Strategy

### 2.1 Governing principles

1. **Rules before persistence, persistence before workflow, workflow before reporting.** This is `architecture.md` §15.3's build sequence, unchanged: E2 → E1 → E3 → E4 → E5 → E6 → E7 → E8, with E2 startable in parallel with E1 since it has zero dependencies.
2. **A condition is resolved before the epic it gates opens its first non-condition story, not after the epic closes.** `design-review.md` §10.4 is explicit that four epics "may not be implemented until" their condition is satisfied — this plan enforces that as a hard ordering constraint, not a best-effort intention.
3. **Every story cites a requirement.** A story with no FR, BR, or `DR-nn` trace does not appear in this plan (`agents/planning-agent.md` PC-04).
4. **No re-design.** Where a condition requires an architectural decision (C-DR-01, C-DR-02, C-DR-04), the resolution task produces a decision and a corresponding `architecture.md` v1.1 edit — owned by the Architecture Agent, tracked here only as a scheduled dependency, not designed by this plan (PC-05).
5. **Single-developer realism.** No two stories carrying a Major condition share a sprint boundary with each other inside the same epic where avoidable — E4's two conditions (C-DR-01, C-DR-02) are sequenced back-to-back rather than in parallel, because both touch the same module and the same developer does both.

### 2.2 How the conditions are threaded

| Epic | Condition(s) | Where in the epic | Effect on the epic's internal order |
|---|---|---|---|
| E1 | C-DR-05, C-DR-06 | First and second stories | E1 cannot reach its group-definition story (E1-S5) until C-DR-05's convention is documented; C-DR-06's platform verification runs as E1-S1's first task, before any other epic depends on its result. |
| E4 | C-DR-01, C-DR-02 | Dedicated stories before the features they gate | E4-S3 (balance-initialisation trigger) precedes E4-S5 (initialise balances); E4-S6 (adjustment semantics) is resolved as part of implementing the one adjustment feature, since splitting decision from implementation would produce a story with no testable outcome. |
| E5 | C-DR-03 | Second story | E5-S2 (leave-year rule) precedes E5-S3 (full submission validation), since validation composes every rule including this one. |
| E6 | C-DR-04, C-DR-06 (consumed) | First and last stories | E6-S1 resolves the transaction-mode scope question before E6-S4 (the approval transaction) is built against it; E6-S7 (the race test) asserts the transaction mode is actually in effect, closing the loop C-DR-06 opened in E1. |

### 2.3 Schedule buffer

`architecture.md` RK-01 already names `notifications` (Epic E7) as the first cut if the schedule slips. This plan preserves that: E7 and E8 are both scheduled after every epic carrying a Major condition, so a timeline overrun is absorbed by the lowest-risk work, not by re-opening a condition resolution mid-epic.

---

## 3. Epic Breakdown

Corrected per `design-review.md` §10.4 (R-10, R-11). Effort indications carried forward from `architecture.md` §15.1 unchanged — the review did not challenge any epic's sizing.

| Epic | Goal | Modules | Requirements covered | Effort | Gating condition(s) |
|---|---|---|---|---|---|
| **E1 — Foundation and Access Control** | A running Django project with authentication, role groups, and the employee/user data model | `accounts`, `core.guards`, `Employee` model | FR-001, FR-004, FR-005, FR-010, FR-011, NFR-002, NFR-003 | M | **C-DR-05**, **C-DR-06** (task only — gates E6) |
| **E2 — Leave Domain Rules** | The pure rules engine, fully unit-tested, with no database | `core.domain` | FR-031, BR-019, BR-100, BR-101, BR-102, BR-103, BR-111, BR-115, BR-120, BR-131 | M | None |
| **E3 — Reference Data and Administration** | System Administrator can maintain users, roles, employees, leave types, and settings | `administration` | FR-002, FR-003, FR-012, FR-013, BR-010 to BR-018 | S | None |
| **E4 — Leave Balances** | Balance model, the single write path, the movement ledger, and HR adjustment | `balances` *(corrected, R-10)* | FR-020, FR-021, FR-023, FR-024, FR-025, BR-110, BR-112, BR-114 | L | **C-DR-01**, **C-DR-02** |
| **E5 — Leave Request Lifecycle** | Employees can submit, view, and cancel requests, with full validation | `leaverequests` | FR-027, FR-030, FR-032 to FR-038, BR-121, BR-124 to BR-127, BR-129, BR-130 *(FR-026 removed, R-11)* | L | **C-DR-03** |
| **E6 — Approval Workflow** | Managers can approve and reject, with the FR-045 race closed | `approvals` | FR-026 *(full, R-11)*, FR-040 to FR-045, FR-047, FR-048, BR-113, BR-122, BR-128 | L | **C-DR-04** |
| **E7 — Activity History and Notifications** | Append-only request audit trail and in-app notifications | `audit`, `notifications` | FR-050, FR-051, FR-052, FR-080, FR-081, NFR-004 | M | None |
| **E8 — Dashboards and Reporting** | Employee dashboard, manager team list, and the three HR reports | `reporting` | FR-035, FR-046, FR-060 to FR-062, FR-070 to FR-074, NFR-001 | M | None |

---

## 4. Story Breakdown

Every story-seed title in `architecture.md` §15.5 is expanded below. Stories that resolve a Major condition are marked **[Condition]** and their acceptance criteria include the finding's recommendation from `design-review.md` §9.

### Epic E1 — Foundation and Access Control

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E1-S1 | Scaffold Django project with SQLite WAL and IMMEDIATE transactions **[Condition: C-DR-06 task]** | AD-09, DR-06 | Project runs with the `data/elms.sqlite3` configuration in `architecture.md` §3. **Before this story closes:** the developer verifies against the pinned Django/SQLite versions that (a) `transaction_mode="IMMEDIATE"` behaves as described, (b) the multi-statement `init_command` executes every PRAGMA, (c) whether `foreign_keys=ON` is already default. Evidence recorded in the project's decision log; configuration corrected if any assertion fails. |
| E1-S2 | Create Employee model with manager self-reference | FR-010, FR-011 | `Employee` model matches `architecture.md` §6.2 exactly, including the `CHECK (manager_id IS NULL OR manager_id <> id)` constraint. Migration applies cleanly to an empty database. |
| E1-S3 | Implement local username/password login | FR-001, NFR-003 | User authenticates with `django.contrib.auth`; Django's default PBKDF2-SHA256 hasher is in effect (no custom credential code). Invalid credentials show a generic error, no user enumeration. |
| E1-S4 | Implement logout and session termination | FR-005 | Logout ends the session and redirects to the login page; the session cannot be reused afterward. |
| E1-S5 | Define the four role groups **[Condition: C-DR-05]** | FR-003, AD-04, DR-05 | The four groups (`EMPLOYEE`, `MANAGER`, `HR_ADMIN`, `SYS_ADMIN`) exist. The group-assignment convention is documented in `architecture.md` §8.1 before this story is implemented: Manager users hold both `EMPLOYEE` and `MANAGER`; HR and System Administrator users hold neither. |
| E1-S6 | Implement role-gate decorator and object guards | FR-004, FR-048, FR-081, NFR-002 | `role_required(*groups)` blocks access by group. `core.guards.assert_owns_request`, `assert_is_direct_manager`, `assert_can_view_activity` raise `PermissionDenied` on already-loaded objects, with no query inside the guard. |

### Epic E2 — Leave Domain Rules

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E2-S1 | Implement working-day calculator | BR-101, BR-102, FR-031 | `count_working_days(start, end)` counts Mon–Fri only. Full `architecture.md` §9.2 boundary suite passes, including Fri–Mon (4 span, 2 working) and a single Saturday (0 working). No `django` import in the module. |
| E2-S2 | Implement calendar-span cap | BR-103, AD-07 | `calendar_span(start, end)` is `(end-start).days+1`. 14/15/16-day boundary cases pass; a 15-calendar-day request with only 11 working days is accepted (confirms AD-07's split measurement). |
| E2-S3 | Implement overlap predicate | BR-115, AD-08 | `periods_overlap` is inclusive at both endpoints. Full `architecture.md` §9.2 ten-case BR-115 suite passes, including same-day-boundary collisions in both directions. |
| E2-S4 | Implement available-balance function | BR-111 | `available_balance(entitlement, consumed)` returns `entitlement - consumed`. No persistence access. |
| E2-S5 | Implement single-leave-year guard | BR-019, AD-15 | `same_leave_year(start, end)` rejects any span crossing 31 Dec/1 Jan. Unit-tested at the boundary. |
| E2-S6 | Define the request state-transition table | BR-120, BR-131 | `ALLOWED_TRANSITIONS` and `is_transition_allowed` match `requirements.md` §4.4's state diagram exactly; every illegal transition is rejected. |

### Epic E3 — Reference Data and Administration

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E3-S1 | Create LeaveType model with entitlement and balance flag | FR-012, BR-010 to BR-014, AD-14 | `LeaveType` matches `architecture.md` §6.3. `requires_balance` is `False` only for `UNPAID`. |
| E3-S2 | Seed the four leave types via data migration | BR-010 to BR-013 | A data migration creates Annual (20), Sick (10), Casual (5), Unpaid (0, no balance). A fresh `migrate` on an empty database yields all four rows. |
| E3-S3 | Create SystemSetting model and admin | FR-013 | `SystemSetting` is editable in Django Admin; the current leave year is a row a System Administrator can change. |
| E3-S4 | Configure user and role administration | FR-002, FR-003 | System Administrator can create, update, deactivate a user account and assign one or more groups, through Django Admin. |
| E3-S5 | Configure employee administration | FR-010, FR-011 | `EmployeeAdmin` supports create/edit of identity details, department, joining date, and manager assignment. |
| E3-S6 | Register request and balance tables read-only | DA-09 | `LeaveRequest`, `LeaveBalance`, `LeaveBalanceMovement`, `ActivityLog` admin registrations are read-only — no add/change/delete permission granted through Admin. |

### Epic E4 — Leave Balances

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E4-S1 | Create LeaveBalance model with the balance CHECK constraint | FR-020, BR-110, AD-10 | `LeaveBalance` matches `architecture.md` §6.4, including `UNIQUE(employee, leave_type, leave_year)` and `CHECK (consumed_days <= entitlement_days)`. |
| E4-S2 | Create LeaveBalanceMovement append-only ledger | FR-025, AD-05 | `LeaveBalanceMovement` matches §6.6. No update or delete path exists on the model. |
| E4-S3 | Resolve and implement the balance-initialisation trigger **[Condition: C-DR-01]** | FR-021, DR-01 | A mechanism is chosen and recorded as a new `AD-nn` in `architecture.md` for how `initialise_balances` is called when an employee is created through Django Admin (`post_save` signal, an overridden `EmployeeAdmin.save_model`, or a stated narrow exception to §4.2's dependency rule). `architecture.md` §4.2's claim that the Admin exception "touches no balance logic" is corrected to reflect the chosen mechanism. |
| E4-S4 | Implement apply_movement as the single write path | FR-026, FR-027, AD-05 | `apply_movement` is the only function that writes `consumed_days`; it always writes a `LeaveBalanceMovement` in the same transaction. A static check (grep) confirms no other write site exists. |
| E4-S5 | Initialise balances on employee creation | FR-021 | Using E4-S3's mechanism, creating an `Employee` establishes Annual/Sick/Casual balances at standard entitlement for the current leave year; no row is created for Unpaid Leave. |
| E4-S6 | Exclude Unpaid Leave from balance tracking | FR-023, BR-014 | No `LeaveBalance` row is ever created where `leave_type.requires_balance` is `False`. |
| E4-S7 | Implement HR balance adjustment covering entitlement and consumed corrections **[Condition: C-DR-02]** | FR-024, FR-025, BR-015, DA-07, DR-02 | HR can adjust **both** `entitlement_days` and `consumed_days`, each producing a distinct `ADJUST`-family movement with `balance_before`/`balance_after` and a mandatory note. `architecture.md` AD-10's `CHECK` scope is re-examined and either confirmed to bound HR correction or restricted to the approval path only; the outcome is recorded. |
| E4-S8 | Add the ledger reconciliation test | RK-02 | For every balance, `-SUM(days_delta)` across `CONSUME`/`RESTORE`/`ADJUST` movements equals `consumed_days`. Runs as part of the standard test suite. |

### Epic E5 — Leave Request Lifecycle

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E5-S1 | Create LeaveRequest model with constraints and indexes | FR-030, BR-100, BR-120 | Matches `architecture.md` §6.5, including the `calendar_days` and `working_days` CHECK constraints and the §6.9 indexes. |
| E5-S2 | Implement leave-year submission rule **[Condition: C-DR-03]** | BR-016, BR-019, FR-032, DR-03 | Submission is rejected with a clear message when the request's derived `leave_year` does not equal the `SystemSetting` current leave year. Rule is mapped in `architecture.md` §8.4. A test covers a request dated in a year with no existing balance row. |
| E5-S3 | Implement submission validation against all business rules | FR-032, BR-112, BR-115, BR-103 | `validate_submission` returns every violated rule (not just the first) as `RuleViolation(rule_id, message)`, composing E2's pure functions and E5-S2's leave-year rule. |
| E5-S4 | Implement day-count preview before submission | FR-031 | The number of working days a request will consume is shown before the employee submits, using E2's `count_working_days` as the sole source of the calculation (no duplicated logic in JavaScript). |
| E5-S5 | Implement submit flow setting Pending status | FR-033, BR-121 | A valid submission creates a `LeaveRequest` with status `PENDING`; no other initial status is reachable. |
| E5-S6 | Implement employee request history view | FR-034 | Employee sees all their own requests with dates, type, days, status, and approver comment. |
| E5-S7 | Implement cancellation of a Pending request | FR-036, BR-124 | A `PENDING` request can be cancelled by its owner; status becomes `CANCELLED`. |
| E5-S8 | Implement cancellation of an Approved request before start date | FR-037, BR-125, BR-126, BR-127 | An `APPROVED` request can be cancelled by its owner only while the current date is before `start_date`; the deducted balance is restored via `apply_movement`. |
| E5-S9 | Confirm no edit or resubmit route exists | FR-038, BR-129, BR-130 | No URL, view, or form permits editing a submitted request or resubmitting a rejected one. |

### Epic E6 — Approval Workflow

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E6-S1 | Resolve transaction_mode scope **[Condition: C-DR-04]** | AD-09, RK-04, DR-04 | `architecture.md` states explicitly whether `transaction_mode="IMMEDIATE"` is a global connection policy or scoped to the approval transaction. RK-04's likelihood rating is re-assessed against the confirmed scope, or the setting is scoped to the approval path alone. |
| E6-S2 | Implement manager pending-request queue | FR-040 | Manager sees only `PENDING` requests from their direct reports (hierarchy-derived, per AD-17 — not group membership). |
| E6-S3 | Implement request detail with requester balance | FR-041 | Request detail shows the requester's current available balance for the requested leave type. |
| E6-S4 | Implement approval with balance re-validation, deducting balance at approval | FR-026, FR-042, FR-045, BR-113 | Approval opens a `BEGIN IMMEDIATE` transaction, re-reads the committed balance, blocks with a clear message if insufficient (naming days requested vs. available), and otherwise sets `APPROVED` and calls `apply_movement(CONSUME)` in the same transaction as the status change, audit entry, and notification. |
| E6-S5 | Implement rejection with mandatory comment | FR-043, FR-044, BR-128 | Rejection requires a non-empty comment; sets status `REJECTED`. |
| E6-S6 | Enforce Pending-only and direct-report-only decisions | FR-047, FR-048 | A conditional update (`WHERE status='PENDING'`) makes a second decision on an already-decided request a no-op with a clear message. `assert_is_direct_manager` blocks action on a non-direct-report. |
| E6-S7 | Add the two-thread approval race test | FR-045, RK-03, RK-10, R-17 | Two threads against a **file-based** SQLite database approve competing requests that together exceed balance. Exactly one succeeds; the loser stays `PENDING`; `consumed_days` never exceeds `entitlement_days`; exactly one `CONSUME` movement exists. **Additionally**, per `design-review.md` R-17: the test asserts the configured transaction mode is actually in effect (closing C-DR-06's verification loop), distinguishing a lock-contention failure from a BR-113 balance rejection. |

### Epic E7 — Activity History and Notifications

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E7-S1 | Create ActivityLog model | FR-080 | Matches `architecture.md` §6.7. Append-only. |
| E7-S2 | Log all four request actions | FR-080, NFR-004 | Submit, approve, reject, cancel each write an `ActivityLog` row with actor, action, and timestamp. |
| E7-S3 | Implement activity-history visibility guard | FR-081 | History is visible to the requester, their manager, and any `HR_ADMIN`, and to no one else. |
| E7-S4 | Create Notification model | FR-050 | Matches `architecture.md` §6.8. |
| E7-S5 | Notify manager on submission | FR-050 | Submitting a request creates a notification for the assigned manager. |
| E7-S6 | Notify employee on decision | FR-051 | Approval or rejection creates a notification for the requester. |
| E7-S7 | Display unread notifications | FR-052 | Unread notifications are visible on login; marking one read persists across sessions. |

### Epic E8 — Dashboards and Reporting

| ID | Title | Trace | Acceptance Criteria |
|---|---|---|---|
| E8-S1 | Implement employee dashboard with balances, pending, and approved panels | FR-035, FR-060, FR-061, FR-062 | Dashboard shows current balance per leave type, the user's Pending requests, and the user's Approved requests. |
| E8-S2 | Implement manager team-leave list with date filter | FR-046 | Manager sees approved leave for direct reports, filterable by date range. |
| E8-S3 | Implement Leave Balance Report with pagination | FR-071, NFR-001 | Report lists employees and balance per leave type; paginated; `select_related` used so the page loads within NFR-001's 3-second target against a seeded dataset. |
| E8-S4 | Implement Leave Requests Report with date and status filters | FR-072 | Filterable by date range and status. |
| E8-S5 | Implement Employee Leave History Report | FR-073 | HR selects an employee and sees their full leave history. |
| E8-S6 | Implement all-requests view for HR | FR-070 | HR Administrator can view every leave request across the organisation. |
| E8-S7 | Confirm on-screen display only, no export | FR-074 | No CSV/Excel export control exists anywhere in the reporting module. |

---

## 5. Dependency Map

Extends `architecture.md` §15.2's epic dependency diagram with the six condition-resolution tasks as explicit gating nodes.

```mermaid
flowchart TD
    C5[C-DR-05<br/>Group convention] --> E1[E1 Foundation<br/>and Access Control]
    E1 --> C6t[C-DR-06 task<br/>Platform verification]
    E1 --> E3[E3 Reference Data<br/>and Administration]
    E1 --> E4pre[ ]
    E2[E2 Leave Domain Rules<br/>no dependencies] --> E4pre
    E3 --> E4pre
    E4pre --> C1[C-DR-01<br/>Balance init trigger]
    C1 --> C2[C-DR-02<br/>HR entitlement adjustment]
    C2 --> E4[E4 Leave Balances]
    E2 --> E5pre[ ]
    E4 --> E5pre
    E5pre --> C3[C-DR-03<br/>Leave-year rule]
    C3 --> E5[E5 Request Lifecycle]
    E4 --> E6pre[ ]
    E5 --> E6pre
    C6t --> C4[C-DR-04<br/>Transaction-mode scope]
    E6pre --> C4
    C4 --> E6[E6 Approval Workflow]
    E5 --> E7[E7 Audit and<br/>Notifications]
    E6 --> E7
    E4 --> E8[E8 Dashboards<br/>and Reporting]
    E5 --> E8
    E6 --> E8

    style E2 fill:#e8f4ea,stroke:#2d6a4f
    style E6 fill:#fbeaea,stroke:#a83232
    style C1 fill:#fff3cd,stroke:#a87a00
    style C2 fill:#fff3cd,stroke:#a87a00
    style C3 fill:#fff3cd,stroke:#a87a00
    style C4 fill:#fff3cd,stroke:#a87a00
    style C5 fill:#fff3cd,stroke:#a87a00
    style C6t fill:#fff3cd,stroke:#a87a00
```

E2 has no dependencies and starts in parallel with E1, unchanged from `architecture.md` §15.2.

---

## 6. Implementation Sequence

| Order | Item | Type | Note |
|---|---|---|---|
| 1 | **E2 — Leave Domain Rules** | Epic | Zero dependencies, highest correctness risk. Starts immediately, in parallel with Order 2. |
| 2 | **C-DR-05** — group-assignment convention | Condition | Documented before E1-S5. Trivial — a documentation edit to `architecture.md` §8.1. |
| 3 | **E1 — Foundation and Access Control** | Epic | Includes the C-DR-06 verification task as E1-S1's first task. |
| 4 | **E3 — Reference Data and Administration** | Epic | Depends on E1's `Employee` model. |
| 5 | **C-DR-01** — balance-initialisation trigger | Condition | Resolved as E4-S3, before E4-S5 (initialise balances) can be implemented. |
| 6 | **C-DR-02** — HR entitlement adjustment semantics | Condition | Resolved as E4-S7, sequenced immediately after C-DR-01 since both touch `balances` and the same developer does both back-to-back (§2.1, principle 5). |
| 7 | **E4 — Leave Balances** | Epic | Cannot start its condition-gated stories until Orders 5–6 close; E4-S1, E4-S2 (model and ledger scaffolding) may begin as soon as E1 and E3 close. |
| 8 | **C-DR-03** — leave-year submission rule | Condition | Resolved as E5-S2, before E5-S3 (full submission validation). |
| 9 | **E5 — Leave Request Lifecycle** | Epic | Depends on E2 and E4. |
| 10 | **C-DR-04** — transaction-mode scope | Condition | Resolved as E6-S1, using the C-DR-06 evidence gathered in Order 3. |
| 11 | **E6 — Approval Workflow** | Epic | Depends on E4 and E5. Contains the FR-045 race (RK-03) — the highest-risk story after the domain rules. |
| 12 | **E7 — Activity History and Notifications** | Epic | Cross-cutting; hooks into lifecycle events that now exist. |
| 13 | **E8 — Dashboards and Reporting** | Epic | Pure read layer over settled data. Lowest risk; the designated schedule buffer per RK-01. |

No epic in `design-review.md` §10.4's "may not proceed" list (E1, E4, E5, E6) is reachable before its condition(s) at Orders 2, 5, 6, 8, or 10 respectively.

---

## 7. Design Review Condition Resolution Plan

The plan's single most load-bearing section. Every Major finding from `design-review.md` §10.3, scheduled strictly before the epic it gates.

| Condition ID | Finding | Gated Epic | Resolution Task | Scheduled Before | Verification |
|---|---|---|---|---|---|
| **C-DR-01** | DR-01 | E4 | Specify the mechanism triggering FR-021 balance initialisation when Django Admin creates an `Employee` (signal, overridden `save_model`, or a stated narrow dependency-rule exception). Record it as a new `AD-nn`. Correct `architecture.md` §4.2's claim that the Admin exception "touches no balance logic". | E4-S5 (Initialise balances on employee creation) | Re-read `architecture.md` §4.2 and the new `AD-nn` entry; confirm E4-S5's acceptance criteria are met by the chosen mechanism. |
| **C-DR-02** | DR-02 | E4 | Extend FR-024 adjustment semantics so HR can adjust `entitlement_days` as well as `consumed_days`, each as a distinct movement type with before/after values. Re-examine whether AD-10's `CHECK` should bound HR correction or only the approval path. | E4-S7 (HR balance adjustment) | Passing test: HR adjustment of `entitlement_days` for a mid-year joiner produces a correct, auditable movement without violating the (possibly re-scoped) `CHECK` constraint. |
| **C-DR-03** | DR-03 | E5 | Add a submission rule requiring the request's derived leave year to equal the configured current leave year, with a clear rejection message. Map it in `architecture.md` §8.4. | E5-S3 (Full submission validation) | Passing test: a request dated outside the current leave year is rejected with a named-rule message (E5-S2's acceptance criteria). |
| **C-DR-04** | DR-04 | E6 | State whether `transaction_mode="IMMEDIATE"` is a global policy or scoped to the approval transaction. Re-rate RK-04's likelihood against the confirmed scope, or scope the setting narrowly. | E6-S4 (Approval transaction) | Re-read `architecture.md` §3 and §12 (RK-04); confirm the stated scope matches the actual `DATABASES` configuration. |
| **C-DR-05** | DR-05 | E1 | Document the group-assignment convention in `architecture.md` §8.1: Manager users hold both `EMPLOYEE` and `MANAGER`; HR and System Administrator users hold neither. | E1-S5 (Define the four role groups) | Re-read `architecture.md` §8.1; confirm the convention is stated and matches E1-S5's acceptance criteria. |
| **C-DR-06** | DR-06 | E6 *(task performed during E1)* | Verify, against the pinned Django and SQLite versions, that `transaction_mode` behaves as described, that multi-statement `init_command` executes every PRAGMA, and whether `foreign_keys=ON` is already default. Correct the configuration and AD-09's rationale where an assertion fails. Record the evidence. | E1-S1 (project scaffolding) for the verification itself; E6-S7 (race test) for consuming the evidence | Evidence recorded in E1-S1; E6-S7's transaction-mode-in-effect assertion passes, confirming the verified behaviour holds under the actual test run. |

**Scheduling rule applied throughout:** every condition is a task inside the story it precedes, never a standalone ticket floating outside epic structure — this is what makes "scheduled before" enforceable rather than aspirational.

---

## 8. Testing Plan

Carried forward from `architecture.md` §9, mapped to the stories responsible for each boundary case, plus the three additions `design-review.md` R-17 requires.

### 8.1 Levels and where they land

| Level | Scope | Database | Primary stories |
|---|---|---|---|
| **L1 Domain** | Pure functions in `core.domain` | None | E2-S1 to E2-S6 |
| **L2 Service** | Use cases, transactions, guards | In-memory SQLite | E4-S3 to E4-S8, E5-S2 to E5-S9, E6-S1 to E6-S6 |
| **L3 View** | Routing, permissions, rendering | In-memory SQLite | E1-S3, E1-S6, E3-S4 to E3-S6, E5-S6, E6-S2, E6-S3, E7-S3, E7-S7, E8-S1 to E8-S7 |
| **L4 Concurrency** | The FR-045 race | File-based SQLite | E6-S7 |

### 8.2 Mandatory boundary cases (carried forward, `architecture.md` §9.2)

| Rule | Story | Cases |
|---|---|---|
| BR-101 / BR-102 | E2-S1 | Mon–Fri; Sat–Sun (rejected); Fri–Mon; single weekday; single Saturday (rejected); Wed–Wed 9-day span; month boundary; year boundary (rejected). |
| BR-103 | E2-S2 | 14 days (valid); 15 days (valid, boundary); 16 days (rejected); 15 calendar days containing 11 working days. |
| BR-115 | E2-S3 | Identical ranges; nested both directions; new starts on existing's end date (overlap); new ends on existing's start date (overlap); day-after (no overlap); against Pending; against Approved; not against Rejected/Cancelled; across leave types. |
| BR-110 / BR-111 / BR-112 | E4-S1, E5-S3 | Exact-balance (valid); one day over (rejected); zero balance; balance freed by cancellation. |

### 8.3 New cases added by this plan (R-17)

| # | Case | Story | Closes |
|---|---|---|---|
| T-01 | Request dated outside the current leave year is rejected with a named-rule message | E5-S2 | C-DR-03 acceptance |
| T-02 | HR adjustment of `entitlement_days` against the (possibly re-scoped) AD-10 `CHECK` constraint | E4-S7 | C-DR-02 acceptance |
| T-03 | Assertion that the configured `transaction_mode` is actually in effect during the race test | E6-S7 | C-DR-06 verification loop |

### 8.4 FR-045 race test (L4, E6-S7)

Two threads, independent connections, against a **file-based** temporary SQLite database (an in-memory database is not shared across connections). Both approve competing requests whose combined days exceed available balance. Assertions: exactly one approval succeeds; the loser's request stays `PENDING`; `consumed_days` never exceeds `entitlement_days`; exactly one `CONSUME` movement exists; T-03's transaction-mode assertion passes.

### 8.5 Invariant tests

| Invariant | Story |
|---|---|
| Ledger reconciles with stored total | E4-S8 |
| No direct balance mutation outside `balances/services.py` | E4-S4 (grep check, run as part of CI) |
| Domain purity — no `django` import under `core/domain/` | E2 (grep check, run as part of CI) |
| Every module traces to a requirement | Verified once at E8 close, against `architecture.md` §11.4 |

### 8.6 Fixtures and coverage

Fixtures per `architecture.md` §9.5: `leave_types`, `employee`, `manager_with_report`, `hr_admin`, `sys_admin`, `balance_with_days`, `pending_request`, `approved_request`, built via `tests/factories.py`. Coverage targets unchanged: **100%** of `core/domain/` (non-negotiable, verified at E2 close), **≥90%** of service modules, **≥70%** overall (verified at E8 close).

---

## 9. Verification Plan

Resolves every Verification Method in `architecture.md` §11 to a concrete activity, organised by epic since each epic's FR/BR coverage (§3 above) is identical to the set of identifiers `architecture.md` §11 assigns to that epic's modules.

### 9.1 By epic

| Epic | Concrete verification artifact | Method mix (per §11) | Timing |
|---|---|---|---|
| E1 | `tests/accounts/test_auth.py`, `tests/core/test_guards.py`; manual: Admin login screen check | Integration + Manual | At E1 close |
| E2 | `tests/domain/test_calendar_rules.py`, `test_overlap.py`, `test_balance.py`, `test_transitions.py` | Unit (100% coverage target) | At E2 close |
| E3 | Manual checklist: create/edit/deactivate user, assign role, create employee, configure leave type, edit setting | Manual | At E3 close |
| E4 | `tests/balances/test_services.py`, `test_reconciliation.py`; manual: confirm no direct `consumed_days` write site (grep) | Integration + Unit + Manual | At E4 close, after C-DR-01/C-DR-02 tasks |
| E5 | `tests/leaverequests/test_submission.py`, `test_cancellation.py`, `test_leave_year.py` (T-01) | Integration + Unit | At E5 close, after C-DR-03 task |
| E6 | `tests/approvals/test_decisions.py`, `test_race.py` (L4, includes T-03) | Integration + Unit + Concurrency | At E6 close, after C-DR-04 task |
| E7 | `tests/audit/test_activitylog.py`, `tests/notifications/test_notify.py` | Integration | At E7 close |
| E8 | `tests/reporting/test_dashboard.py`, `test_reports.py`; query-count assertions for NFR-001 | Integration + Manual (browser rendering, NFR-006) | At E8 close |

### 9.2 Manual checks

Every `Manual check` entry in `architecture.md` §11.1/§11.2 is a Django Admin CRUD screen or a negative confirmation ("no edit route exists", "no scheduler exists"). These are executed once as a checklist at the close of the epic that owns them (E1, E3, E5-S9, E6-S6, E7, E8-S7) rather than automated, consistent with `architecture.md` §11's own reasoning that automation does not pay for itself at this scale.

### 9.3 NFR verification

| NFR | Verification activity | Timing |
|---|---|---|
| NFR-001 (3s page load) | Query-count assertions in E8's report tests, plus manual timing against a seeded 2,000-employee dataset (per `design-review.md` R-14, unless the Architecture Agent instead states NFR-001 is accepted by observation) | E8 close |
| NFR-002 (RBAC everywhere) | E1-S6's guard tests, re-asserted at every epic that adds a new view (E3, E5, E6, E7, E8) | Continuous |
| NFR-003 (secure passwords) | E1-S3 | E1 close |
| NFR-004 (activity history) | E7-S1 to E7-S3 | E7 close |
| NFR-005 (modern browsers) | Manual — browser check on Chrome, Firefox, Edge current versions | E8 close |
| NFR-006 (responsive UI) | Manual — viewport check at common breakpoints | E8 close |

### 9.4 Reverse check

At E8 close, re-confirm `architecture.md` §11.4's reverse traceability: every module named in §5 still traces to at least one requirement, and no story in §4 above was added without a requirement or `DR-nn` trace.

---

## 10. Jira Handoff

Information for the Jira MCP backlog-generation phase. **No Jira issues are created by this plan.**

### 10.1 Epic records

Per §3 above — name, goal, modules, FR/BR coverage, effort, gating condition(s). Create in the Order sequence from §6.

### 10.2 Story records

Per §4 above — 55 stories, each with title, description (the "Title" column), acceptance criteria, FR/BR trace, and parent epic. Suggested sizing: every story is **S** unless noted — **M** for E4-S3, E4-S7 (condition stories requiring a new architectural decision), E5-S2, E6-S1, E6-S7 (the race test); **L** for none (kept small by design, per §2.1 principle 5).

### 10.3 Task records

Representative task breakdown per story; condition-resolution tasks are always task 1 of their story and carry the `condition-resolution` label.

| Task ID | Title | Parent story | Closes |
|---|---|---|---|
| E1-S1-T1 | Verify SQLite `transaction_mode`, `init_command`, `foreign_keys` behaviour against pinned versions | E1-S1 | **C-DR-06** |
| E1-S1-T2 | Configure `DATABASES` per `architecture.md` §3 | E1-S1 | — |
| E1-S5-T1 | Document group-assignment convention in `architecture.md` §8.1 | E1-S5 | **C-DR-05** |
| E1-S5-T2 | Create the four Django Groups | E1-S5 | — |
| E4-S3-T1 | Decide balance-initialisation trigger mechanism; record as new `AD-nn` | E4-S3 | **C-DR-01** |
| E4-S3-T2 | Implement the chosen trigger | E4-S3 | — |
| E4-S7-T1 | Extend `adjust_balance` to accept an `entitlement_days` target; re-examine AD-10 scope | E4-S7 | **C-DR-02** |
| E4-S7-T2 | Add mandatory-note validation and the distinct movement type | E4-S7 | — |
| E5-S2-T1 | Implement `same_leave_year`-against-`SystemSetting` submission guard | E5-S2 | **C-DR-03** |
| E5-S2-T2 | Add test T-01 | E5-S2 | — |
| E6-S1-T1 | State `transaction_mode` scope in `architecture.md` §3; re-rate RK-04 | E6-S1 | **C-DR-04** |
| E6-S7-T1 | Build the two-thread race test against a file-based database | E6-S7 | — |
| E6-S7-T2 | Add transaction-mode-in-effect assertion (T-03) | E6-S7 | **C-DR-06** (verification consumed) |

*(Remaining stories decompose into 2–4 implementation tasks each — model/migration, service function, view/template, test — following the same pattern; omitted here for brevity and generated at Jira-issue-creation time from each story's acceptance criteria.)*

### 10.4 Suggested labels

`epic:E1` … `epic:E8` (one per epic) · `condition-resolution` (the six condition tasks in §10.3) · `domain-layer` (E2) · `concurrency` (E6-S7) · `reporting` (E8) · `admin-only` (E3).

### 10.5 Suggested issue creation order

Follows §6 Implementation Sequence exactly: E2 and E1 first (parallel), then E3, then E4 (after C-DR-01/C-DR-02 tasks are created as its first two sub-tasks), then E5 (after C-DR-03), then E6 (after C-DR-04), then E7, then E8.

---

## 11. Risks and Mitigations

Planning-level risks — timeline, sequencing, and single-developer capacity. Distinct from `architecture.md` §12's design-level risks (RK-01 to RK-10), which this plan does not restate.

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| PR-01 | **Condition concentration in E4.** Two Major conditions (C-DR-01, C-DR-02) both land in the epic `architecture.md` RK-02 already flags as the second-highest design risk. If either resolution task overruns, the entire balance module slips, and E5/E6/E8 all depend on E4. | Medium | High | Both condition tasks are sequenced back-to-back at the *start* of E4 (§6, Orders 5–6), before any other E4 story starts, so a slip is visible early rather than discovered mid-epic. |
| PR-02 | **C-DR-06's verification (E1-S1) surfaces a real platform defect.** If `transaction_mode` does not behave as `architecture.md` AD-09 assumes, the approval-transaction design (E6) needs re-work, discovered only once E6 starts unless the verification runs early. | Medium | High | Verification is scheduled as literally the first task of the first story of the first epic (E1-S1-T1), maximising the time available to redesign AD-09 before E6 is reached. |
| PR-03 | **Single-developer context switching between condition-resolution work and feature work.** Six condition tasks are documentation/decision work interleaved with implementation tasks; switching modes has a real cost for one person. | Low | Low | Each condition task is scoped to close before its story's implementation begins, so the developer resolves the decision, then implements — not interleaved within a single sitting. |
| PR-04 | **R-16 (governance document correction) has no home in this plan.** `design-review.md` names it explicitly as outside both the Architecture Agent's and this plan's authority ("User — outside... authority"). If untracked, it is simply forgotten. | Medium | Low | Recorded here as a standalone action item for the user: correct `agents/architecture-agent.md` §2 from "34 business rules" to "32". Not a story, not a task, not blocking any epic. |
| PR-05 | **Minor recommendations (R-07 to R-15, R-17) depend on an `architecture.md` v1.1 the Architecture Agent has not yet produced.** Several stories above (e.g., E4-S3, E4-S7) reference sections of `architecture.md` that this plan expects to be corrected. If v1.1 is not produced before the corresponding epic starts, the story's acceptance criteria cite a document that has not caught up. | Medium | Medium | Per `design-review.md` §10.4, a full re-review is not required for these corrections — only a revision. Recommend the Architecture Agent produce `architecture.md` v1.1 (addressing R-01 through R-15 and R-17) before Epic E1 begins, so every downstream story cites a stable document. This plan does not perform that revision (PC-05). |
| PR-06 | **E4 and E6 both carry a condition whose resolution requires a genuine architectural decision (C-DR-01, C-DR-02, C-DR-04), not just a documentation fix.** Estimating these as trivial risks understating them the way `design-review.md` DR-07 already caught once (an understated cost-to-change for AD-15). | Low | Medium | E4-S3, E4-S7, and E6-S1 are sized **M**, not **S** (§10.2), explicitly because each produces a new or revised `AD-nn` decision, not merely an edit. |
| PR-07 | **Timeline overrun against C-02/C-03**, inherited from `architecture.md` RK-01. | High | High | Unchanged mitigation: E7 (`notifications`) remains the designated first cut if the schedule slips (§2.3), and E8 (reporting) is the schedule buffer — both are scheduled last and carry no gating condition. |

---

## Appendix — Planning Compliance

| Success criterion (`agents/planning-agent.md` §8) | Status |
|---|---|
| Every epic traces to modules and FR/BR coverage in `architecture.md` §5/§11 | ✅ §3 |
| Every story traces to at least one FR or BR identifier | ✅ §4 |
| Every condition-resolution task cites its `C-DR-nn` and `DR-nn` verbatim | ✅ §7, §10.3 |
| All six Major conditions appear in §7, scheduled before their gated epic | ✅ §7 |
| E1's condition (C-DR-05) and E6's verification condition (C-DR-06, during E1) correctly reflected | ✅ §6 Orders 2–3, 10; §7 |
| R-10 and R-11 epic-list corrections applied before epic breakdown finalised | ✅ §3, §1.2 |
| Every story seed in `architecture.md` §15.5 expanded with acceptance criteria | ✅ §4 |
| Every Verification Method in `architecture.md` §11 resolves to a concrete activity | ✅ §9 |
| Testing plan carries forward every named boundary case, plus R-17's three additions | ✅ §8 |
| All eleven required sections present, in order | ✅ |
| Jira Handoff contains epic/story/task records with no issues created | ✅ §10 |
| Dependency map includes condition-resolution tasks as nodes | ✅ §5 |
| Sizing and sequencing realistic for a single developer | ✅ §2, §6, §11 |
| Planning-level risks distinct from `architecture.md` §12 | ✅ §11 |
| No capability introduced beyond `requirements.md` | ✅ |
