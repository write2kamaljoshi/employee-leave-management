# Jira Backlog — Employee Leave Management System (ELMS)

A practical, single-developer backlog for the ELMS capstone: one Epic, six Stories. Consolidated from `requirements.md`, `architecture.md`, `design-review.md`, and `impl-plan.md` — the eight architecture-level epics and six Major design-review conditions are folded into these six stories rather than carried forward as separate tickets.

**Suggested build order:** Story 1 → Story 2 → Story 3 → Story 4 → Story 5 → Story 6. Story 1 and the domain-rules half of Story 2 have no dependencies on each other and may be worked in either order; every later story depends on both.

---

## Epic: ELMS MVP – Employee Leave Management System

**Goal:** Deliver a working Version 1 MVP that replaces the email-and-spreadsheet leave process — authentication and RBAC, leave rules and balance integrity, the request lifecycle, manager approval, notifications and audit trail, and reporting — for a single-developer capstone timeline.

**Scope covered:** all 47 functional requirements, all 32 business rules, all 6 non-functional requirements, and all 6 Major design-review conditions (`C-DR-01` to `C-DR-06`).

---

## Story 1 — Foundation & Access Management

**Objective:** Stand up the project, authentication, and role-based access control, and establish the reference data (employees, leave types, system settings) every other story depends on.

**Requirements Covered:**
FR-001 to FR-005, FR-010 to FR-013, BR-010 to BR-018, NFR-002, NFR-003

**Key Tasks:**
- Scaffold the Django project on SQLite with WAL journal mode and `IMMEDIATE` transactions
- Verify SQLite/Django platform behaviour (`transaction_mode`, multi-statement `init_command`, `foreign_keys=ON`) against the pinned versions
- Implement local username/password login and logout (FR-001, FR-005, NFR-003)
- Create the `Employee` model with a manager self-reference (FR-010, FR-011)
- Define the four role groups and document the group-assignment convention (Manager holds both Employee and Manager; HR/System Administrator hold neither)
- Implement the role-gate decorator and object-level ownership guards (FR-004, NFR-002)
- Create `LeaveType` and `SystemSetting`; seed the four leave types via data migration (FR-012, FR-013, BR-010 to BR-014)
- Configure Django Admin for user, role, and employee administration (FR-002, FR-003, FR-010, FR-011)

**Design Review Conditions Addressed:**
- **C-DR-05** — group-assignment convention documented and implemented before any role-dependent story starts
- **C-DR-06** — platform verification performed here as the project's first task; evidence is consumed and asserted in Story 4's approval race test

**Definition of Done:**
- [ ] User can log in and log out; passwords are hashed, never stored in plain text
- [ ] Role-gate decorator blocks access by group; ownership guards block action on an object the user does not own or manage
- [ ] The four leave types exist with the correct entitlements (20 / 10 / 5 / unlimited), seeded via migration, not manual entry
- [ ] Employee, user, and role administration work end-to-end through Django Admin
- [ ] Platform verification evidence for `transaction_mode` / `init_command` / `foreign_keys` is recorded
- [ ] Group-assignment convention is documented and the four groups exist with the stated membership rule

---

## Story 2 — Leave Rules & Balance Management

**Objective:** Implement the pure leave-rules engine and the balance/ledger model — the single authoritative write path for every balance change.

**Requirements Covered:**
FR-020, FR-021, FR-023, FR-024, FR-025, FR-031, BR-019, BR-100 to BR-103, BR-110 to BR-112, BR-114, BR-115, BR-120, BR-131

**Key Tasks:**
- Implement the working-day calculator, calendar-span cap, and overlap predicate as pure Python functions with no database dependency (BR-100 to BR-103, BR-115)
- Implement the available-balance function and the request state-transition table (BR-111, BR-120, BR-131)
- Create `LeaveBalance` (with the balance `CHECK` constraint) and the append-only `LeaveBalanceMovement` ledger (FR-020, FR-025)
- Resolve and implement the balance-initialisation trigger fired on employee creation
- Implement `apply_movement` as the single write path; initialise balances on employee creation; exclude Unpaid Leave from balance tracking (FR-021, FR-023)
- Implement HR balance adjustment covering both entitlement and consumed-day corrections, with a mandatory note (FR-024, FR-025)
- Add the ledger reconciliation test (sum of movements equals stored balance)

**Design Review Conditions Addressed:**
- **C-DR-01** — balance-initialisation trigger mechanism specified and implemented before balances can be created
- **C-DR-02** — HR adjustment extended to cover entitlement corrections, not consumed-days only

**Definition of Done:**
- [ ] Domain-rule functions (day count, calendar cap, overlap, available balance) are 100% unit-tested with no database access, covering the named boundary cases (14/15/16-day cap, Sat/Sun exclusion, endpoint-inclusive overlap)
- [ ] `LeaveBalance` cannot be persisted with `consumed_days > entitlement_days`
- [ ] Every balance change, of any kind, produces exactly one `LeaveBalanceMovement` row and no direct write exists outside `apply_movement`
- [ ] Creating an employee initialises Annual/Sick/Casual balances at standard entitlement for the current leave year; no balance row is created for Unpaid Leave
- [ ] HR can adjust both entitlement and consumed days, each producing a distinct, auditable movement with a mandatory note
- [ ] Ledger reconciliation test passes

---

## Story 3 — Leave Request Lifecycle

**Objective:** Let employees submit, view, and cancel leave requests, fully validated against every applicable business rule.

**Requirements Covered:**
FR-030, FR-032 to FR-038, BR-121, BR-124 to BR-127, BR-129, BR-130

**Key Tasks:**
- Create the `LeaveRequest` model with its constraints and indexes (FR-030, BR-120)
- Implement the leave-year submission rule (reject a request whose leave year does not match the current configured leave year)
- Implement full submission validation, composing every applicable business rule and returning every violation, not just the first (FR-032)
- Implement the day-count preview shown before submission, using Story 2's calculator as the sole source (FR-031)
- Implement the submit flow (sets status Pending) and the employee's own request-history view (FR-033, FR-034)
- Implement cancellation of a Pending request, and of an Approved request before its start date, restoring balance on the latter (FR-036, FR-037)
- Confirm no edit or resubmit route exists anywhere in the application (FR-038, BR-129, BR-130)

**Design Review Conditions Addressed:**
- **C-DR-03** — leave-year submission rule added before full submission validation is built, closing the gap where a request could target a leave year with no balance row

**Definition of Done:**
- [ ] A request outside the current leave year is rejected with a named-rule message
- [ ] Submission validation surfaces every violated rule, not only the first one found
- [ ] Submitting a valid request always results in status Pending; no other initial status is reachable
- [ ] Cancelling a Pending request, and cancelling an Approved request before its start date (with balance restored), both work; cancellation on/after the start date is blocked
- [ ] No UI control or URL permits editing a submitted request or resubmitting a rejected one

---

## Story 4 — Approval Workflow

**Objective:** Let managers review, approve, and reject requests from their direct reports, with the FR-045 balance race closed.

**Requirements Covered:**
FR-026, FR-040 to FR-045, FR-047, FR-048, BR-113, BR-122, BR-128

**Key Tasks:**
- Resolve whether `transaction_mode="IMMEDIATE"` is a global connection setting or scoped to the approval transaction, and record the decision
- Implement the manager's pending-request queue and the request-detail view showing the requester's current balance (FR-040, FR-041)
- Implement approval: open a write transaction, re-validate available balance, and deduct in the same transaction as the status change (FR-026, FR-042, FR-045, BR-113)
- Implement rejection requiring a mandatory comment (FR-043, FR-044, BR-128)
- Enforce that a decision can only be made once, on a Pending request, by the requester's direct manager (FR-047, FR-048)
- Add the two-thread approval race test against a file-based SQLite database, asserting the configured transaction mode is actually in effect

**Design Review Conditions Addressed:**
- **C-DR-04** — transaction-mode scope resolved before the approval transaction is implemented against it
- **C-DR-06** — the platform verification performed in Story 1 is consumed and asserted here, distinguishing a lock-contention failure from a genuine balance rejection

**Definition of Done:**
- [ ] Manager sees only Pending requests from direct reports
- [ ] Approval re-validates balance at the point of decision and blocks with a clear message if insufficient
- [ ] Rejection without a comment is rejected by the system
- [ ] A second decision on an already-decided request is a no-op with a clear message; action on a non-direct-report is blocked
- [ ] The two-thread race test passes: exactly one approval succeeds, `consumed_days` never exceeds `entitlement_days`, exactly one movement is written, and the transaction-mode assertion holds

---

## Story 5 — Notifications & Audit Trail

**Objective:** Give every request action an audit trail and notify the affected users in-app.

**Requirements Covered:**
FR-050, FR-051, FR-052, FR-080, FR-081, NFR-004

**Key Tasks:**
- Create the `ActivityLog` and `Notification` models (FR-080, FR-050)
- Log all four request actions — submit, approve, reject, cancel — with actor and timestamp (FR-080, NFR-004)
- Implement the activity-history visibility guard: requester, their manager, and HR only (FR-081)
- Notify the manager on submission, and the employee on approval or rejection (FR-050, FR-051)
- Display unread notifications on login and persist read/unread state (FR-052)

**Design Review Conditions Addressed:**
None — no Major finding gates this story.

**Definition of Done:**
- [ ] Every submit/approve/reject/cancel action produces one `ActivityLog` entry with the correct actor and timestamp
- [ ] Activity history is visible only to the requester, their manager, and HR Administrators
- [ ] Submitting a request notifies the assigned manager; a decision notifies the requester
- [ ] Unread notifications appear on login and marking one read persists across sessions

---

## Story 6 — Reporting & Dashboards

**Objective:** Give employees, managers, and HR the read-only views they need: dashboards and the three HR reports.

**Requirements Covered:**
FR-035, FR-046, FR-060 to FR-062, FR-070 to FR-074, NFR-001, NFR-005, NFR-006

**Key Tasks:**
- Implement the employee dashboard: current balances, Pending requests, Approved requests (FR-035, FR-060 to FR-062)
- Implement the manager's team-leave list, filterable by date range (FR-046)
- Implement the Leave Balance Report with pagination, meeting the 3-second load target (FR-071, NFR-001)
- Implement the Leave Requests Report (date/status filters) and the Employee Leave History Report (FR-072, FR-073)
- Implement the HR all-requests view; confirm every report is on-screen only with no export control (FR-070, FR-074)

**Design Review Conditions Addressed:**
None — no Major finding gates this story.

**Definition of Done:**
- [ ] Employee dashboard shows correct balances, Pending requests, and Approved requests for the logged-in user only
- [ ] Manager's team-leave list is filterable by date range and limited to direct reports
- [ ] Leave Balance Report is paginated and loads within 3 seconds against a representative dataset
- [ ] Leave Requests Report and Employee Leave History Report both support their stated filters
- [ ] No report has a CSV/Excel export control; all reporting is on-screen only

---

## Traceability & Conditions Coverage

| Check | Result |
|---|---|
| Functional requirements covered (47 total) | ✅ All 47, distributed across the six stories above |
| Business rules covered (32 total) | ✅ All 32 |
| Non-functional requirements covered (6 total) | ✅ All 6 (NFR-001 → Story 6; NFR-002, NFR-003 → Story 1; NFR-004 → Story 5; NFR-005, NFR-006 → Story 6) |
| Major design-review conditions covered (6 total) | ✅ C-DR-01, C-DR-02 → Story 2; C-DR-03 → Story 3; C-DR-04, C-DR-06 → Story 4; C-DR-05, C-DR-06 (task) → Story 1 |
| Out-of-scope items (per `requirements.md` §8) | Not present in any story above |
