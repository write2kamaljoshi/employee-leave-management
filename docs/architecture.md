# Architecture — Employee Leave Management System

| Field | Value |
|---|---|
| System | Employee Leave Management System (ELMS), Version 1 MVP |
| Document version | 1.0 |
| Date | 21 September 2026 |
| Prepared by | Architecture Agent (Solution Architect) |
| Upstream input | `requirements.md` v3.0 (Baselined) |
| Governance | `agents/architecture-agent.md` v2.0 |
| Status | Ready for design review |

**Baseline consumed:** 47 functional requirements, 32 business rules, 6 non-functional requirements, 8 assumptions, 5 constraints, 1 open item. Retired identifiers (FR-022, A-08, O-01, O-02) are gaps by design and are not treated as missing.

---

## 1. Overview and Architectural Drivers

ELMS replaces an email-and-spreadsheet leave process for a ~2,000-employee IT services organisation. The design is shaped by six drivers, in priority order.

| Driver | Source | Consequence for the design |
|---|---|---|
| **One developer, limited timeline** | C-02, C-03 | Maximise framework-provided functionality. Every hand-built layer must earn its cost. Drives AD-01, AD-04, AD-12. |
| **Correctness of the rules engine** | BR-100 to BR-115 | Business rules isolated in a pure-Python layer with no framework dependency, so they are cheap to test exhaustively. Drives AD-11. |
| **Balance integrity under concurrency** | FR-026, FR-027, FR-045, BR-110, BR-113 | Single authoritative write path, serialised write transactions, and a database-level backstop. Drives AD-05, AD-09, AD-10. |
| **Auditability** | FR-025, FR-080, NFR-004 | Append-only records for both balance movements and request actions. Drives AD-06. |
| **Zero integrations** | requirements §8.3 | No email, no SSO, no external service, no queue. The system is a single self-contained deployable. |
| **Responsive browser UI** | C-04, NFR-005, NFR-006 | Server-rendered HTML with Bootstrap 5. No SPA. Drives AD-03, AD-13. |

**NFR handling summary**

| NFR | Addressed by |
|---|---|
| NFR-001 (3-second page load) | O(1) balance reads (AD-05), mandatory pagination on all list and report views, `select_related` on every cross-entity list query, and the indexes named in §6.9 |
| NFR-002 (RBAC everywhere) | Two-tier enforcement — group gate at the view, object-level guard in the service layer (§8.1) |
| NFR-003 (secure passwords) | Django's default PBKDF2-SHA256 password hasher; no custom credential handling |
| NFR-004 (activity history) | `ActivityLog` for request actions, `LeaveBalanceMovement` for balance changes (§8.3) |
| NFR-005 (modern browsers) | Server-rendered HTML, Bootstrap 5, progressive enhancement only — no framework-specific JS |
| NFR-006 (responsive) | Bootstrap 5 grid, vendored locally (AD-13) |

**Override of `requirements.md` C-05.** C-05 states the technology stack is open to the implementer. This is overridden by `agents/architecture-agent.md` §2 and C-01, which mandate **Python, SQLite, Bootstrap 5, and Pytest**. Only the web framework was left to this agent. The override is recorded here as required; C-05 is otherwise untouched.

---

## 2. Architecture Style and Rationale

### 2.1 Chosen style

**A layered modular monolith**, delivered as a single Django project composed of nine Django applications, with business rules concentrated in a framework-independent domain layer.

```mermaid
flowchart TD
    subgraph Presentation
        V[Views, Forms, Templates<br/>Bootstrap 5]
        ADM[Django Admin]
    end
    subgraph Application
        S[Service Layer<br/>use cases, transactions, authorisation guards]
    end
    subgraph Domain
        D[Pure Python Rules<br/>no Django imports]
    end
    subgraph Data
        M[Django ORM Models]
        DB[(SQLite + WAL)]
    end

    V --> S
    ADM --> M
    S --> D
    S --> M
    M --> DB

    style D fill:#e8f4ea,stroke:#2d6a4f
    style S fill:#eef2fb,stroke:#3253a8
```

### 2.2 Alternatives rejected

| Alternative | Why rejected |
|---|---|
| FastAPI + SQLAlchemy + Jinja2 | Requires hand-building authentication, permission wiring, and every administrative screen. Its async capability solves no problem present in this system — there is no I/O concurrency requirement and SQLite serialises writes regardless. Net cost, no benefit, against C-02/C-03. |
| Django REST API + separate SPA | Doubles validation and authorisation surface, adds a second build pipeline and CORS handling. Disallowed by default under guardrail C-09; no requirement justifies it. |
| Service-per-module / microservices | Nine modules, one developer, one database. Disallowed by C-09. |
| Ledger-only balance (no stored total) | Every balance read becomes an aggregate. FR-071 renders ~6,000 balance rows; repeated aggregation works against NFR-001 with no compensating benefit. See AD-05. |
| Single unified audit table | Balance movements and request actions have genuinely different shapes; unifying them makes most columns nullable. See AD-06. |

### 2.3 Decision Log

| ID | Decision | Rationale | Alternatives rejected |
|---|---|---|---|
| AD-01 | **Django 5.2 LTS** as the web framework | Django Admin satisfies the entire Administration module (FR-002, FR-003, FR-010 to FR-013) with no bespoke screens. `django.contrib.auth` satisfies FR-001, FR-004, FR-005 and NFR-003. Largest single timeline saving available under C-02/C-03. Django 5.1+ also exposes the SQLite `transaction_mode` option that AD-09 depends on. | FastAPI (hand-built auth, permissions, admin); Flask (excluded by governance) |
| AD-02 | Layered modular monolith, single deployable | Matches C-09. Module boundaries are enforced by Django app boundaries and an explicit dependency rule (§4.2) rather than by process boundaries. | Microservices; single undifferentiated app |
| AD-03 | Server-rendered templates, no SPA | ~14 screens, all forms and tables. No offline, real-time, or rich-interaction requirement exists. | REST + SPA |
| AD-04 | **Django Groups as roles**, four fixed groups: `EMPLOYEE`, `MANAGER`, `HR_ADMIN`, `SYS_ADMIN` | FR-003 requires one *or more* roles per user. Groups are natively many-to-many, administered free in Django Admin, and integrate with permission checks. A custom `Role` model would duplicate this. | Custom `Role` + `UserRole` tables; single-role enum field |
| AD-05 | **Stored balance row plus append-only movement ledger.** `LeaveBalance.consumed_days` is the authoritative mutable value; `LeaveBalanceMovement` is the immutable audit trail. Both written inside one service function, in one transaction. | Gives O(1) balance reads for FR-071 and the dashboards (NFR-001) *and* satisfies FR-025's before/after requirement natively. Drift is prevented by a single write path and guarded by a reconciliation test (§9.4). | Ledger-only with derived balance (aggregate on every read); stored total with no ledger (no audit trail, FR-025 unmet) |
| AD-06 | **Two audit tables.** `LeaveBalanceMovement` for balance changes, `ActivityLog` for request lifecycle actions. | FR-025 needs before/after values and a balance reference; FR-080 needs an action verb and a request reference. A single table would leave roughly half its columns null on every row. The movement table is required for AD-05 regardless, so no table is added by this choice. | One polymorphic audit table |
| AD-07 | **BR-103's 15-day cap is a calendar span**, computed as `(end - start).days + 1 ≤ 15`, independent of the deducted day count | BR-103 says "consecutive calendar days" while BR-101/BR-102 deduct non-weekend days only. Read literally, these measure different things: a 15-calendar-day request deducts 11 working days. Implemented literally as written. | Interpreting the cap as 15 deducted days (contradicts the wording of BR-103) |
| AD-08 | **Overlap is inclusive at both endpoints**: `new.start ≤ existing.end AND new.end ≥ existing.start` | BR-115 does not state inclusivity. Inclusive is the safer reading: a request starting on the day an existing one ends is blocked, since both consume that day. | Half-open intervals (would permit same-day boundary collisions) |
| AD-09 | **SQLite in WAL mode with `transaction_mode="IMMEDIATE"`** and a 10-second busy timeout | SQLite has no `SELECT ... FOR UPDATE`. `BEGIN IMMEDIATE` acquires the write lock at transaction start, serialising the entire approval transaction and closing the FR-045 / BR-113 race. WAL permits concurrent readers so reads are unaffected. | Optimistic version column alone (still needs a retry loop); application-level mutex (breaks across processes); assuming row locks (unavailable) |
| AD-10 | **Database `CHECK` constraint** `consumed_days >= 0 AND consumed_days <= entitlement_days` on `LeaveBalance`, plus a conditional-update guard on status transitions | Defence in depth for BR-110. Even a logic defect cannot persist a negative or over-drawn balance; the transaction fails instead. | Application-layer validation only |
| AD-11 | **Pure-Python domain layer** in `core/domain/` with no Django imports | Makes the three highest-risk calculations — working days, available balance, overlap — testable without a database or HTTP request, which is a governance success criterion. | Rules embedded in model methods or views (untestable in isolation) |
| AD-12 | **Django Admin is the Administration module UI** | FR-002, FR-003, FR-010 to FR-013 are all straightforward reference-data maintenance by a System Administrator. Django Admin provides list, create, edit, deactivate, search, and audit-ready forms at near-zero cost. | Hand-built CRUD screens (four entities × four operations of avoidable work) |
| AD-13 | **Bootstrap 5 vendored into `static/`**, not loaded from a CDN | A capstone demonstration must not depend on network availability. Vendoring also removes a third-party runtime dependency, consistent with guardrail C-13. | CDN link |
| AD-14 | **`LeaveType.requires_balance` boolean** drives balance logic, rather than special-casing Unpaid Leave by name | FR-023 and BR-014 make Unpaid Leave the sole balance-free type. A data flag keeps every balance code path uniform and free of name comparisons. | `if leave_type.code == "UNPAID"` branches |
| AD-15 | **Reject requests that consume zero working days, and requests spanning two leave years** | A weekend-only request would deduct nothing while occupying the overlap space; a request crossing 31 December cannot be charged to one leave year, and BR-019 confines Version 1 to a single leave year. Both are enforcement of existing rules, not new scope. Surfaced in §14 for confirmation. | Permitting either (produces a request with no cost, or a balance charged to the wrong year) |
| AD-16 | **Seven functional modules realised as nine Django apps** (seven functional plus `core` and `audit` for cross-cutting concerns) | Matches the governance target of seven modules; `core` and `audit` are the two cross-cutting concerns the governance document already names separately, not additional modules. | Collapsing cross-cutting code into the functional apps (duplication); more apps (needless fragmentation) |
| AD-17 | **Manager authority derives from the hierarchy, not from group membership.** `MANAGER` group membership gates navigation only; the right to decide a specific request requires `request.employee.manager == actor.employee` | FR-048 is an object-level rule. Deriving authority from the hierarchy makes the `MANAGER` group and the reporting structure incapable of contradicting each other on any actual decision. | Group membership as the authority (a manager with no reports could act; a manager not in the group could not) |
| AD-18 | **(C-DR-01)** Balance initialisation (FR-021) is triggered by an overridden `ExtendedUserAdmin.save_formset` (for Employee created via the User inline) and `EmployeeAdmin.save_model` (for Employee created directly), both calling `balances.services.initialise_balances`, rather than a `post_save` signal | Both admin hooks have `request.user` available, so the `INITIAL` movement's `acting_user` (FR-025) is the administrator who performed the creation. A signal handler has no request context and would have to invent a system actor. This is the "narrow, sanctioned" `administration → balances` call the §4.2 Admin exception already anticipated in the module graph (§5.3); §4.2's claim that the Admin exception "touches none of the balance... logic" is corrected by this entry — the Administration module triggers balance initialisation but still never writes `LeaveBalance` directly. | `post_save` signal on `Employee` (loses actor context) |
| AD-19 | **(C-DR-02)** `balances.services.adjust_balance(employee, leave_type, leave_year, field, new_value, actor, note)` dispatches to `adjust_entitlement` or `adjust_consumed` by `field`. AD-10's `CHECK (consumed_days <= entitlement_days)` bounds **both**: an entitlement reduction below the current `consumed_days` is rejected by the same constraint that bounds an over-large consumption | FR-024 requires HR to correct either value, not consumed days only. Reusing AD-10 for the entitlement path means one invariant governs the row regardless of which field changed, instead of two constraints that could drift apart. Each call produces exactly one `ADJUST` movement; for an entitlement change, `balance_before`/`balance_after` hold the entitlement value (not `consumed_days`), noted in the movement's `note`. | A second, entitlement-specific `CHECK`; a new movement-type value per field |

---

## 3. Technology Stack

| Layer | Choice | Version | Justification |
|---|---|---|---|
| Language | Python | 3.12 | Mandated (C-01). 3.12 is current and supported by Django 5.2. |
| Web framework | Django | 5.2 LTS | AD-01. LTS gives the longest support window; 5.1+ is required for the SQLite `transaction_mode` option used by AD-09. |
| ORM | Django ORM | bundled | Bundled with AD-01; migrations, constraints, and admin integration come with it. |
| Database | SQLite | 3.35+ | Mandated (C-01). WAL journal mode, `IMMEDIATE` transactions, `foreign_keys=ON`. |
| Migrations | Django migrations | bundled | Native, versioned, and doubles as the seed mechanism for reference data (§6.10). |
| Templating | Django Template Language | bundled | Sufficient for server-rendered forms and tables; no second template engine needed. |
| CSS | Bootstrap | 5.3, vendored into `static/vendor/bootstrap/` | Mandated (C-01). Vendored per AD-13. Satisfies NFR-006. |
| JavaScript | Bootstrap bundle only, plus small vanilla-JS enhancements | — | No build step, no framework. Day-count preview (FR-031) is a server round-trip or a minimal inline script over the same pure logic. |
| Authentication | `django.contrib.auth` | bundled | FR-001, FR-005. Session-backed login. |
| Password hashing | Django default `PBKDF2PasswordHasher` (SHA-256, iterated) | bundled | NFR-003. No custom credential code. |
| Sessions | Django database-backed sessions | bundled | Single deployable; no cache tier (guardrail C-10). |
| Admin UI | `django.contrib.admin` | bundled | AD-12. Covers the Administration module. |
| Test framework | Pytest | 8.x | Mandated (C-01). |
| Test plugins | `pytest-django` 4.x, `pytest-cov` | — | `pytest-django` supplies the `db` fixture, settings wiring, and `django_db` marker. Configured via `DJANGO_SETTINGS_MODULE` in `pytest.ini`. |
| Test data | Pytest fixtures plus a small factory module; no external factory library | — | The object graph is shallow (Employee → LeaveBalance → LeaveRequest). A dependency is not warranted. |
| Dependency management | `pip` with `requirements.txt` and a pinned `requirements-dev.txt` | — | Simplest mechanism that a single developer can reproduce; no Poetry/uv learning cost. |
| Linting / formatting | Ruff (lint + format) | 0.6+ | One tool replaces flake8, isort, and black. Single configuration block. |
| Local run | `python manage.py runserver` | — | §10. |
| Production-style serving (optional) | Waitress | 3.x | Windows-friendly WSGI server. Optional; not required for the capstone demonstration. |

*Illustrative only — the database configuration that AD-09 depends on:*

```python
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "data" / "elms.sqlite3",
        "OPTIONS": {
            "transaction_mode": "IMMEDIATE",   # AD-09: write lock at BEGIN
            "timeout": 10,                      # busy timeout, seconds
            "init_command": (
                "PRAGMA journal_mode=WAL;"
                "PRAGMA synchronous=NORMAL;"
                "PRAGMA foreign_keys=ON;"
            ),
        },
    }
}
```

---

## 4. Logical Architecture

### 4.1 Layers

| Layer | Contents | May call | May **not** call |
|---|---|---|---|
| **Presentation** | Django views, forms, templates, Bootstrap assets, Django Admin | Application | Domain directly; the database directly |
| **Application (Service)** | Use-case functions, transaction boundaries, authorisation guards, orchestration | Domain, Data | Presentation |
| **Domain** | Pure functions and value objects: working-day calculation, available-balance arithmetic, overlap predicate, state-transition table | *nothing* — standard library only | Django, the ORM, the database, HTTP |
| **Data** | Django models, managers, querysets, constraints, migrations | — | Application, Presentation |

### 4.2 Dependency rule

Dependencies point inward and never cycle: **Presentation → Application → Domain**, with Application → Data for persistence.

The **Domain layer imports nothing from Django.** This is the load-bearing rule of the whole design: it is what makes the three highest-risk calculations unit-testable without a database, which §9 and the governance success criteria both require. A reviewer can verify compliance mechanically — no file under `core/domain/` may contain the string `django`.

Django Admin is the single sanctioned exception to the layering: it talks to models directly, which is the whole point of adopting it (AD-12). This is safe because the Administration module performs reference-data maintenance and, for the one case AD-18 specifies (triggering FR-021 balance initialisation via `balances.services.initialise_balances` on Employee creation), calls into `balances`' own service layer rather than writing `LeaveBalance` itself — it still never writes the balance or request-lifecycle tables directly. Admin classes for `LeaveRequest` and `LeaveBalance` are therefore registered **read-only** (§8.5).

### 4.3 Where business rules live

Every business rule has exactly one authoritative enforcement point. Rules that are pure computation live in the Domain layer. Rules that require persistence context (overlap lookups, balance sufficiency) are evaluated in the Application layer using Domain predicates over data it fetched. Rules that are structural invariants are additionally expressed as database constraints — defence in depth, never the sole enforcement. The complete mapping is §8.4.

---

## 5. Module and Component Decomposition

Seven functional modules plus two cross-cutting concerns, realised as nine Django applications (AD-16).

```mermaid
flowchart TD
    subgraph Functional
        ACC[accounts<br/>Authentication and Session]
        ADMIN[administration<br/>Users, Employees, Leave Types, Settings]
        BAL[balances<br/>Leave Balance Management]
        REQ[leaverequests<br/>Request and Validation]
        APP[approvals<br/>Approval Workflow]
        REP[reporting<br/>Dashboards and Reports]
        NOT[notifications<br/>In-app Notifications]
    end
    subgraph CrossCutting
        CORE[core<br/>Domain rules, RBAC guards]
        AUD[audit<br/>Activity history]
    end

    REQ --> BAL
    REQ --> CORE
    REQ --> AUD
    REQ --> NOT
    APP --> BAL
    APP --> CORE
    APP --> AUD
    APP --> NOT
    APP --> REQ
    BAL --> CORE
    BAL --> AUD
    REP --> BAL
    REP --> REQ
    ADMIN --> BAL
    ACC --> CORE
```

### 5.1 `core` — Domain rules and authorisation primitives *(cross-cutting)*

| Aspect | Detail |
|---|---|
| Responsibility | Hold every pure business calculation and the shared authorisation guards. No models. |
| Requirements covered | Enforcement point for BR-019, BR-100 to BR-103, BR-111, BR-115, BR-120, BR-131; supports FR-004, FR-031, FR-048, FR-081 |
| Depends on | Nothing (standard library only) |
| Public interface | `count_working_days(start, end) -> int`<br/>`calendar_span(start, end) -> int`<br/>`available_balance(entitlement, consumed) -> int`<br/>`periods_overlap(a_start, a_end, b_start, b_end) -> bool`<br/>`same_leave_year(start, end) -> bool`<br/>`is_transition_allowed(from_status, to_status) -> bool`<br/>`ALLOWED_TRANSITIONS` (mapping)<br/>`guards.assert_owns_request(actor, request)`<br/>`guards.assert_is_direct_manager(actor, request)`<br/>`guards.assert_can_view_activity(actor, request)` |

The guard functions take already-loaded objects and raise `PermissionDenied`; they perform no queries, which keeps them unit-testable.

### 5.2 `accounts` — Authentication and session

| Aspect | Detail |
|---|---|
| Responsibility | Login, logout, session lifecycle, role-group resolution, post-login landing. |
| Requirements covered | FR-001, FR-004, FR-005 |
| Depends on | `core`, `django.contrib.auth` |
| Public interface | Login/logout views; `role_required(*groups)` view decorator; `current_employee(user)` helper |

### 5.3 `administration` — Users, employees, reference data, settings

| Aspect | Detail |
|---|---|
| Responsibility | System Administrator maintenance of user accounts, role assignment, employee records, the manager mapping, leave types and entitlements, and system settings. Delivered through Django Admin (AD-12). |
| Requirements covered | FR-002, FR-003, FR-010, FR-011, FR-012, FR-013; enforcement point for BR-010 to BR-018 |
| Depends on | `balances` (to trigger initial balance creation on employee creation, FR-021) |
| Public interface | `EmployeeAdmin`, `LeaveTypeAdmin`, `SystemSettingAdmin`, `UserAdmin` (extended with group assignment); `Employee`, `LeaveType`, `SystemSetting` models |

### 5.4 `balances` — Leave balance management

| Aspect | Detail |
|---|---|
| Responsibility | Own the balance value and every mutation of it. The **only** module permitted to write `LeaveBalance` or `LeaveBalanceMovement`. |
| Requirements covered | FR-020, FR-021, FR-023, FR-024, FR-025, FR-026, FR-027; enforcement point for BR-110 to BR-114 |
| Depends on | `core`, `audit` |
| Public interface | `services.initialise_balances(employee, leave_year)`<br/>`services.apply_movement(balance, movement_type, days, actor, request=None, note="")` — the single write path (AD-05)<br/>`services.adjust_balance(employee, leave_type, new_value, actor, note)` (FR-024)<br/>`services.consume(request, actor)` (FR-026)<br/>`services.restore(request, actor)` (FR-027)<br/>`queries.available_days(employee, leave_type, leave_year) -> int`<br/>`queries.balance_summary(employee) -> list` |

Every mutation funnels through `apply_movement`, which writes the movement row and updates `consumed_days` in the same statement pair inside the caller's transaction. No other code path may update `consumed_days`.

### 5.5 `leaverequests` — Leave request and validation

| Aspect | Detail |
|---|---|
| Responsibility | Request submission, validation at submission, employee-side cancellation, employee history views. |
| Requirements covered | FR-030 to FR-038; enforcement point for BR-112, BR-115, BR-121, BR-124 to BR-127, BR-129, BR-130 |
| Depends on | `core`, `balances`, `audit`, `notifications` |
| Public interface | `services.submit_request(employee, leave_type, start, end, reason) -> LeaveRequest`<br/>`services.validate_submission(...) -> list[RuleViolation]`<br/>`services.cancel_request(request, actor)`<br/>`services.preview_days(start, end) -> dict` (FR-031)<br/>`LeaveRequest` model; request list/detail/create/cancel views |

### 5.6 `approvals` — Approval workflow

| Aspect | Detail |
|---|---|
| Responsibility | The manager decision queue and the approve/reject transaction, including the FR-045 re-validation. |
| Requirements covered | FR-040 to FR-045, FR-047, FR-048 |
| Depends on | `core`, `balances`, `leaverequests`, `audit`, `notifications` |
| Public interface | `services.approve_request(request_id, actor)`<br/>`services.reject_request(request_id, actor, comment)`<br/>`queries.pending_for_manager(manager_employee)`<br/>Pending queue and request-decision views |

This module owns the single most safety-critical transaction in the system (§7.1).

### 5.7 `reporting` — Dashboards and reports

| Aspect | Detail |
|---|---|
| Responsibility | Read-only aggregation and presentation. Writes nothing. |
| Requirements covered | FR-035, FR-046, FR-060, FR-061, FR-062, FR-070, FR-071, FR-072, FR-073, FR-074 |
| Depends on | `balances`, `leaverequests` (read-only queries) |
| Public interface | Employee dashboard view; team-leave list view (FR-046); Leave Balance Report; Leave Requests Report; Employee Leave History Report |

All list and report views are paginated (NFR-001).

### 5.8 `notifications` — In-app notifications

| Aspect | Detail |
|---|---|
| Responsibility | Create and display in-app notifications. No email, no external channel (requirements §8.3). |
| Requirements covered | FR-050, FR-051, FR-052 |
| Depends on | Nothing outside its own model |
| Public interface | `services.notify(recipient_user, message, link_url)`<br/>`queries.unread_for(user)`<br/>`Notification` model; notification list view and mark-read action; unread-count context processor |

### 5.9 `audit` — Activity history *(cross-cutting)*

| Aspect | Detail |
|---|---|
| Responsibility | Append-only record of leave request actions, and the read guard on viewing them. |
| Requirements covered | FR-080, FR-081; supports NFR-004 |
| Depends on | `core` (for the view guard) |
| Public interface | `services.log_request_action(request, action, actor, detail="")`<br/>`queries.history_for(request)`<br/>`ActivityLog` model; activity-history partial view |

`LeaveBalanceMovement` (FR-025) lives in `balances` rather than here, because it is simultaneously the balance mechanism and its own audit trail (AD-05, AD-06).

### 5.10 Reverse traceability

Every module above covers at least one requirement, and no component exists without one. The Phase 9 reverse check passes: `core` and `audit` are justified by BR-100 to BR-115 and FR-080/FR-081 respectively, not by architectural preference.

---

## 6. Domain Model and Database Entities

### 6.1 Entity-relationship diagram

```mermaid
erDiagram
    USER ||--o| EMPLOYEE : "profile (1:1)"
    USER }o--o{ GROUP : "roles (FR-003)"
    EMPLOYEE |o--o{ EMPLOYEE : "manager of (FR-011)"
    EMPLOYEE ||--o{ LEAVE_BALANCE : "holds"
    LEAVE_TYPE ||--o{ LEAVE_BALANCE : "typed by"
    EMPLOYEE ||--o{ LEAVE_REQUEST : "submits"
    LEAVE_TYPE ||--o{ LEAVE_REQUEST : "typed by"
    LEAVE_BALANCE ||--o{ LEAVE_BALANCE_MOVEMENT : "audited by"
    LEAVE_REQUEST |o--o{ LEAVE_BALANCE_MOVEMENT : "caused"
    LEAVE_REQUEST ||--o{ ACTIVITY_LOG : "recorded in"
    USER ||--o{ ACTIVITY_LOG : "acted"
    USER ||--o{ NOTIFICATION : "receives"
    SYSTEM_SETTING
```

### 6.2 `Employee`

| Attribute | Type | Null | Constraint / note |
|---|---|---|---|
| `id` | integer | no | PK |
| `user` | FK → `auth.User` | no | `OneToOne`, `on_delete=PROTECT`, unique |
| `employee_code` | varchar(20) | no | unique |
| `first_name` | varchar(80) | no | |
| `last_name` | varchar(80) | no | |
| `department` | varchar(80) | no | |
| `joining_date` | date | no | FR-010 |
| `manager` | FK → `Employee` | **yes** | `on_delete=PROTECT`, `related_name="direct_reports"`. Null only for the hierarchy root. FR-011, A-03. |
| `is_active` | boolean | no | default `True` |

Constraints: `CHECK (manager_id IS NULL OR manager_id <> id)` — no self-management.

### 6.3 `LeaveType`

| Attribute | Type | Null | Constraint / note |
|---|---|---|---|
| `id` | integer | no | PK |
| `code` | varchar(20) | no | unique. `ANNUAL`, `SICK`, `CASUAL`, `UNPAID` (BR-010) |
| `name` | varchar(60) | no | |
| `annual_entitlement_days` | **integer** | no | `CHECK >= 0`. 20 / 10 / 5 / 0 (BR-011 to BR-013). Integer per A-09 and guardrail C-14. |
| `requires_balance` | boolean | no | `False` only for `UNPAID` (AD-14, FR-023, BR-014) |
| `is_active` | boolean | no | default `True` |
| `max_consecutive_calendar_days` | integer | no | default `15` (BR-103, A-07 — see O-03 in §14) |

### 6.4 `LeaveBalance`

| Attribute | Type | Null | Constraint / note |
|---|---|---|---|
| `id` | integer | no | PK |
| `employee` | FK → `Employee` | no | `on_delete=CASCADE` |
| `leave_type` | FK → `LeaveType` | no | `on_delete=PROTECT` |
| `leave_year` | integer | no | e.g. `2026` (BR-016, BR-019) |
| `entitlement_days` | **integer** | no | `CHECK >= 0`. Snapshotted from `LeaveType` at creation (FR-021) so later entitlement changes do not silently rewrite history. |
| `consumed_days` | **integer** | no | `CHECK >= 0` |

Constraints:
- `UNIQUE (employee, leave_type, leave_year)`
- `CHECK (consumed_days <= entitlement_days)` — **AD-10**, the database-level backstop for BR-110

Rows exist only for types where `requires_balance = True`, so Unpaid Leave has no balance row at all (FR-023).

### 6.5 `LeaveRequest`

| Attribute | Type | Null | Constraint / note |
|---|---|---|---|
| `id` | integer | no | PK |
| `employee` | FK → `Employee` | no | `on_delete=PROTECT` |
| `leave_type` | FK → `LeaveType` | no | `on_delete=PROTECT` |
| `start_date` | date | no | BR-100 — dates only, no time component |
| `end_date` | date | no | `CHECK (end_date >= start_date)` |
| `calendar_days` | integer | no | Denormalised span, `CHECK (calendar_days BETWEEN 1 AND 15)` (BR-103, AD-07) |
| `working_days` | **integer** | no | Deducted days, `CHECK (working_days >= 1)` (BR-101, BR-102, AD-15) |
| `leave_year` | integer | no | Derived at submission; single-year requests only (AD-15, BR-019) |
| `reason` | text | no | FR-030 |
| `status` | varchar(10) | no | `PENDING` / `APPROVED` / `REJECTED` / `CANCELLED` (BR-120) |
| `submitted_at` | datetime | no | |
| `decided_by` | FK → `auth.User` | yes | Set on approve/reject |
| `decided_at` | datetime | yes | |
| `decision_comment` | text | yes | Mandatory on reject (BR-128) — enforced in the service layer, not by the column |
| `cancelled_at` | datetime | yes | |

Both `calendar_days` and `working_days` are computed once at submission by the Domain layer and stored. They are never recomputed, so a later change to the calculator cannot retroactively alter a decided request.

### 6.6 `LeaveBalanceMovement`

Append-only. Never updated, never deleted.

| Attribute | Type | Null | Constraint / note |
|---|---|---|---|
| `id` | integer | no | PK |
| `balance` | FK → `LeaveBalance` | no | `on_delete=PROTECT` |
| `leave_request` | FK → `LeaveRequest` | yes | Null for HR adjustments and initial credits |
| `movement_type` | varchar(12) | no | `INITIAL` / `CONSUME` / `RESTORE` / `ADJUST` |
| `days_delta` | integer | no | Signed. Negative consumes, positive restores. |
| `balance_before` | integer | no | FR-025 |
| `balance_after` | integer | no | FR-025 |
| `acting_user` | FK → `auth.User` | no | FR-025 |
| `created_at` | datetime | no | FR-025 |
| `note` | varchar(255) | yes | Justification for `ADJUST` |

Invariant, asserted by test (§9.4): for any balance, `SUM(days_delta) * -1 == consumed_days` across `CONSUME`, `RESTORE`, and `ADJUST` movements.

### 6.7 `ActivityLog`

Append-only.

| Attribute | Type | Null | Constraint / note |
|---|---|---|---|
| `id` | integer | no | PK |
| `leave_request` | FK → `LeaveRequest` | no | `on_delete=CASCADE` |
| `action` | varchar(10) | no | `SUBMIT` / `APPROVE` / `REJECT` / `CANCEL` (FR-080) |
| `actor` | FK → `auth.User` | no | FR-080 |
| `created_at` | datetime | no | FR-080 |
| `detail` | varchar(255) | yes | e.g. the rejection comment |

### 6.8 `Notification` and `SystemSetting`

**`Notification`** — `id`, `recipient` (FK → `auth.User`), `message` (varchar 255), `link_url` (varchar 255, nullable), `is_read` (boolean, default `False`), `created_at` (datetime). FR-050 to FR-052.

**`SystemSetting`** — `key` (varchar 60, unique), `value` (varchar 255), `description` (varchar 255, nullable). FR-013. Holds the current leave year and similar operational values, editable in Django Admin.

### 6.9 Indexes

| Index | Serves |
|---|---|
| `LeaveBalance (employee, leave_type, leave_year)` unique | Balance lookup on submission and approval; FR-071 report |
| `LeaveRequest (employee, status)` | Dashboard panels FR-061, FR-062; overlap pre-filter BR-115 |
| `LeaveRequest (employee, start_date, end_date)` | Overlap detection BR-115 |
| `LeaveRequest (status, start_date)` | Manager queue FR-040; team list FR-046; requests report FR-072 |
| `LeaveRequest (leave_type, status)` | Balance re-validation and reporting filters |
| `LeaveBalanceMovement (balance, created_at)` | Movement history; reconciliation test |
| `ActivityLog (leave_request, created_at)` | FR-081 history display |
| `Notification (recipient, is_read)` | FR-052 unread lookup |

### 6.10 Request state machine

```mermaid
stateDiagram-v2
    [*] --> Pending : submit_request()<br/>guards: BR-103, BR-112, BR-115, AD-15
    Pending --> Approved : approve_request()<br/>guards: FR-047, FR-048, BR-113
    Pending --> Rejected : reject_request()<br/>guard: BR-128 comment required
    Pending --> Cancelled : cancel_request()<br/>guard: BR-124
    Approved --> Cancelled : cancel_request()<br/>guard: BR-125/BR-126 today < start_date
    Approved --> [*]
    Rejected --> [*]
    Cancelled --> [*]
```

`ALLOWED_TRANSITIONS` lives in `core.domain` as data, and `is_transition_allowed` is the single arbiter (BR-120, BR-131). Every state change additionally uses a conditional update — `UPDATE ... WHERE id = ? AND status = 'PENDING'` — and treats a zero row count as a conflict, which makes double-submission of a decision harmless (FR-047).

### 6.11 SQLite-specific notes

- **Type affinity.** SQLite stores `INTEGER` with dynamic typing; the `CHECK` constraints in §6.4 are what actually enforce the integer-balance invariant (A-09, C-14), not the declared type.
- **Dates.** SQLite has no native date type; Django stores dates as ISO-8601 text. All date arithmetic therefore happens in Python (§7.2), never in SQL.
- **Limited `ALTER TABLE`.** Django's SQLite backend rebuilds tables to alter constraints. Schema changes are cheap now and costly once demonstration data exists, so the `CHECK` constraints above are defined in the initial migration rather than added later.
- **`foreign_keys=ON`** — verified against Django 5.2.17 / SQLite 3.45.3 (C-DR-06): Django's SQLite backend enables this unconditionally on every connection regardless of `OPTIONS`; the explicit PRAGMA in §3's `init_command` is redundant but kept for documentation clarity. SQLite the engine does not enforce foreign keys by default; Django's wrapper is what closes that gap.
- **Reference data** (the four `LeaveType` rows, BR-010 to BR-014) is loaded by a data migration, so a fresh clone plus `migrate` yields a working system.

---

## 7. Key Behaviour Designs

### 7.1 Approval transaction and the FR-045 race

**The race.** BR-111 removed pending-balance reservation. Two Pending requests, each individually affordable, can therefore both pass submission validation. If both are approved concurrently the balance can be overdrawn, violating BR-110.

**Why the obvious fix is unavailable.** SQLite has no `SELECT ... FOR UPDATE`. There is no row lock to take.

**The mechanism (AD-09).** `transaction_mode="IMMEDIATE"` makes Django issue `BEGIN IMMEDIATE`, which acquires SQLite's single write lock at the *start* of the transaction rather than at first write. Two concurrent approvals therefore serialise at the database: the second blocks until the first commits, then re-reads the committed balance and correctly fails BR-113. The 10-second busy timeout bounds the wait; a genuine timeout surfaces as a retryable error, not a corrupt balance.

```mermaid
sequenceDiagram
    participant M as Manager (view)
    participant S as approvals.services
    participant G as core.domain.guards
    participant B as balances.services
    participant A as audit / notifications
    participant DB as SQLite (WAL)

    M->>S: approve_request(request_id, actor)
    S->>DB: BEGIN IMMEDIATE (write lock acquired)
    S->>DB: SELECT request (committed state)
    S->>G: assert_is_direct_manager(actor, request)  %% FR-048
    G-->>S: ok
    S->>S: assert status == PENDING                  %% FR-047
    S->>DB: SELECT balance for (employee, type, year)
    S->>S: available = entitlement - consumed        %% BR-111
    alt available < working_days
        S->>DB: ROLLBACK
        S-->>M: blocked — insufficient balance       %% FR-045, BR-113
    else sufficient
        S->>DB: UPDATE request SET status='APPROVED' WHERE id=? AND status='PENDING'
        S->>B: apply_movement(CONSUME, -working_days)
        B->>DB: INSERT movement + UPDATE consumed_days
        Note over DB: CHECK consumed_days <= entitlement_days (AD-10)
        S->>A: log_request_action(APPROVE) + notify(employee)
        A->>DB: INSERT activity log, notification
        S->>DB: COMMIT
        S-->>M: approved
    end
```

Everything between `BEGIN IMMEDIATE` and `COMMIT` is one atomic unit: the status change, the balance movement, the `consumed_days` update, the activity log, and the notification. A failure at any step leaves no partial record.

**What the user sees.** A blocked approval returns the manager to the request detail page with a message naming the leave type, the days requested, and the days actually available. The request stays `PENDING` — it is not auto-rejected, since no requirement authorises that.

### 7.2 Leave-day calculation

Two independent quantities, per AD-07:

- **Calendar span** — `(end - start).days + 1`, capped at 15 (BR-103).
- **Working days** — count of dates in the inclusive range whose weekday is Monday to Friday (BR-101, BR-102). This is the value deducted.

```python
# core/domain/calendar_rules.py — pure, no Django
WEEKEND = (5, 6)  # Saturday, Sunday

def calendar_span(start, end):
    return (end - start).days + 1

def count_working_days(start, end):
    return sum(
        1
        for offset in range(calendar_span(start, end))
        if (start + timedelta(days=offset)).weekday() not in WEEKEND
    )
```

Public holidays are deliberately absent — requirements §8.2 excludes the holiday calendar, so every non-weekend day counts (BR-102).

**Edge cases and their handling**

| Case | Result |
|---|---|
| `start == end`, a weekday | span 1, working 1 — valid |
| `start == end`, a Saturday | span 1, working 0 — **rejected** (AD-15) |
| Saturday to Sunday | span 2, working 0 — **rejected** (AD-15) |
| Friday to Monday | span 4, working 2 — valid |
| Exactly 15 calendar days | valid (boundary, inclusive) |
| 16 calendar days | rejected (BR-103) |
| `end < start` | rejected by form and `CHECK` constraint |
| Spans 31 Dec to 1 Jan | **rejected** — two leave years (AD-15, BR-019) |

### 7.3 Balance integrity

**Single write path.** `balances.services.apply_movement` is the only function that writes `LeaveBalance.consumed_days`, and it always writes a `LeaveBalanceMovement` in the same transaction. Three callers use it — approval consumes (FR-026), cancellation restores (FR-027), HR adjusts (FR-024) — and none of them touch `consumed_days` directly.

**Three layers of protection**

1. **Structural** — no other code path can update the column (enforced by code review and a test that greps for direct assignment).
2. **Transactional** — movement and balance update are always co-committed.
3. **Declarative** — the `CHECK (consumed_days BETWEEN 0 AND entitlement_days)` constraint (AD-10) makes an overdrawn or negative balance impossible to persist even given a logic defect.

**Why a stored total rather than pure derivation (AD-05).** FR-071 renders a balance report across ~2,000 employees × 3 balance-bearing types ≈ 6,000 rows. A stored `consumed_days` makes that a single indexed scan. The movement ledger still provides the complete audit trail FR-025 requires, and the reconciliation test in §9.4 guards the redundancy.

**Adjustment semantics (FR-024).** HR supplies the intended new consumed value; the service computes the delta, writes an `ADJUST` movement with `balance_before` and `balance_after`, and requires a note. The adjustment is bounded by the same `CHECK` constraint, so HR cannot create an impossible balance.

### 7.4 Overlap detection

```python
# core/domain/overlap.py — pure
def periods_overlap(a_start, a_end, b_start, b_end):
    return a_start <= b_end and a_end >= b_start
```

Inclusive at both endpoints (AD-08). A request starting on the day an existing one ends **is** an overlap and is blocked, because both consume that day.

Applied in `leaverequests.services.validate_submission` against the requester's own `PENDING` and `APPROVED` requests only (BR-115) — `REJECTED` and `CANCELLED` requests are ignored, so a cancelled request frees its dates immediately. Candidate rows are pre-filtered in SQL with `start_date <= new_end AND end_date >= new_start` on the `(employee, start_date, end_date)` index; the pure predicate is the authority.

Overlap is checked across **all** leave types, not per type — an employee cannot be on two kinds of leave simultaneously.

---

## 8. Cross-Cutting Concerns

### 8.1 RBAC — two tiers

| Tier | Mechanism | Covers |
|---|---|---|
| **Role gate** | `@role_required("MANAGER")` view decorator over Django groups (AD-04) | FR-004, NFR-002 — coarse "may this kind of user reach this screen" |
| **Object guard** | `core.domain.guards.*` called in the service layer, raising `PermissionDenied` | FR-048, FR-081 — fine "may *this* user act on *this* row" |

The object guard is in the **service layer, not the view**, so it cannot be bypassed by a second entry point into the same use case. Templates never make authorisation decisions; they only hide links the user cannot follow.

**Manager authority (AD-17).** `MANAGER` group membership decides whether the approval queue appears in the navigation. The right to decide a specific request is `request.employee.manager == actor.employee`, evaluated per request. This is what prevents the group and the hierarchy from disagreeing on any actual decision: a `MANAGER`-group user with no direct reports simply has an empty queue.

**Multi-role resolution (FR-003).** Permissions are the union of the user's groups. The one exclusion is leave submission: it requires `EMPLOYEE` group membership *and* an `Employee` profile. HR Administrator and System Administrator accounts are provisioned without `EMPLOYEE` membership, which is how requirements §2.1 and §8.1 ("Leave submission by HR Administrators and System Administrators" is out of scope) are enforced structurally rather than by a conditional.

**Group-assignment convention (C-DR-05).** Manager users hold **both** `EMPLOYEE` and `MANAGER` — a Manager retains every Employee capability, including submitting their own leave, per R-02 and A-06. HR Administrator and System Administrator users hold **neither** `EMPLOYEE` nor `MANAGER`; this is what makes the "requires `EMPLOYEE` group membership" rule above sufficient, on its own, to keep leave submission out of scope for those two roles.

### 8.2 Validation placement

One authoritative location per rule. Forms may pre-validate for usability, but the service layer always re-validates — a rule enforced only in a form is treated as unenforced.

`validate_submission` returns a list of `RuleViolation(rule_id, message)` objects rather than raising on the first failure, so FR-032's "clear message" can report every problem at once, each traceable to its BR.

### 8.3 Activity history

Two append-only stores (AD-06):

| Store | Records | Requirement |
|---|---|---|
| `ActivityLog` | Request lifecycle: submit, approve, reject, cancel — with actor and timestamp | FR-080, NFR-004 |
| `LeaveBalanceMovement` | Every balance change with before and after values, actor, and timestamp | FR-025, NFR-004 |

Neither is ever updated or deleted. Visibility (FR-081) is guarded by `assert_can_view_activity`, which admits the requester, the requester's manager, and any `HR_ADMIN`.

### 8.4 Rule enforcement map

| Rule | Authoritative enforcement point |
|---|---|
| BR-010 to BR-014 | `LeaveType` seed data migration; `requires_balance` flag (AD-14) |
| BR-015 | Absence of grade/service/location fields on `Employee` |
| BR-016, BR-019 | `leave_year` fields; `same_leave_year()` guard (AD-15); **(C-DR-03)** `leaverequests.services.validate_submission` additionally rejects a request whose derived `leave_year` does not equal `administration.services.current_leave_year()` — closes the gap where a request could target a leave year with no `LeaveBalance` row |
| BR-017, BR-018 | No carry-forward or encashment code exists |
| BR-100 | `DateField` only — no time component |
| BR-101, BR-102 | `core.domain.count_working_days` |
| BR-103 | `core.domain.calendar_span` + `LeaveRequest.calendar_days` CHECK |
| BR-110 | `LeaveBalance` CHECK constraint (AD-10) + service checks |
| BR-111 | `core.domain.available_balance` |
| BR-112 | `leaverequests.services.validate_submission` |
| BR-113 | `approvals.services.approve_request` inside the IMMEDIATE transaction |
| BR-114 | No conversion code exists |
| BR-115 | `core.domain.periods_overlap` via `validate_submission` |
| BR-120, BR-131 | `ALLOWED_TRANSITIONS` + `is_transition_allowed` |
| BR-121 | `submit_request` sets `PENDING`; no other initial status is reachable |
| BR-122 | Single decision path; conditional-update guard |
| BR-123 | No scheduler exists (guardrail C-11) |
| BR-124 to BR-127 | `leaverequests.services.cancel_request` |
| BR-128 | `reject_request` requires a non-empty comment |
| BR-129, BR-130 | No edit or resubmit route exists |

### 8.5 Error handling

| Situation | Behaviour |
|---|---|
| Blocked submission (FR-032) | Re-render the form with every `RuleViolation` message listed; nothing persisted |
| Blocked approval (FR-045) | Transaction rolls back; request stays `PENDING`; manager sees requested-versus-available days |
| Stale decision (FR-047) | Conditional update matches zero rows; manager is told the request was already decided |
| Authorisation failure (FR-048, FR-081) | `PermissionDenied` → 403; the attempt is logged |
| SQLite busy timeout | Surfaced as a transient error with a retry prompt; no partial write is possible |

### 8.6 Configuration

Settings split into `base.py`, `dev.py`, and `test.py`. `SECRET_KEY`, `DEBUG`, and the database path come from environment variables with development defaults. The SQLite file lives under `data/` and is never committed (§10). No secret is ever written into a template or a migration.

### 8.7 Deliberate non-features

Recorded so a reviewer can confirm they are absent by design, per requirements §8: no email, no SSO, no password reset, no file upload, no holiday calendar, no half-day handling, no scheduled job, no report export, no calendar grid view, no HR-system integration, no pending-balance reservation, no cross-year carry-forward.

---

## 9. Testing Strategy

Pytest with `pytest-django`, in four levels.

### 9.1 Levels

| Level | Scope | Database | Approximate share |
|---|---|---|---|
| **L1 Domain** | Pure functions in `core.domain` | **None** | ~45% of tests |
| **L2 Service** | Use cases, transactions, guards | In-memory SQLite | ~35% |
| **L3 View** | Routing, permissions, rendering, forms | In-memory SQLite | ~15% |
| **L4 Concurrency** | The FR-045 race | **File-based** SQLite | ~5% |

L1 is the largest share deliberately: it holds the rules most likely to be wrong and is the cheapest place to test them exhaustively. This is only possible because of AD-11 — no `django` import anywhere under `core/domain/`.

### 9.2 Boundary cases — mandatory

**BR-101 / BR-102 (working days)** — Mon–Fri (5); Sat–Sun (0, rejected); Fri–Mon (4 span, 2 working); single weekday (1); single Saturday (0, rejected); Wed–Wed nine days (9 span, 7 working); range crossing a month boundary; range crossing a year boundary (rejected, AD-15).

**BR-103 (calendar cap)** — 14 days (valid); exactly 15 (valid, boundary); 16 (rejected); 15 days that contain only 11 working days, confirming the cap and the deduction are measured independently (AD-07).

**BR-115 (overlap, AD-08)** — identical ranges; new fully inside existing; existing fully inside new; new starts on existing's end date (**overlap**); new ends on existing's start date (**overlap**); new starts the day after existing ends (no overlap); overlap against `PENDING`; overlap against `APPROVED`; no overlap against `REJECTED` or `CANCELLED`; overlap across different leave types (**overlap**).

**BR-110 / BR-111 / BR-112** — exact-balance request (valid); one day over (rejected); zero balance; balance freed by cancellation becoming reusable.

### 9.3 FR-045 race test (L4)

Two threads, each with its own connection against a **file-based** temporary SQLite database — an in-memory database is not shared across connections, so the race cannot be reproduced there. Both threads approve different Pending requests for the same employee and leave type whose combined days exceed the available balance.

Assertions: exactly one approval succeeds; the other fails with the BR-113 error; final `consumed_days` never exceeds `entitlement_days`; the loser's request remains `PENDING`; exactly one `CONSUME` movement exists.

### 9.4 Invariant tests

| Invariant | Test |
|---|---|
| Ledger reconciles with the stored total (AD-05) | For every balance, `-SUM(days_delta) == consumed_days` |
| No direct balance mutation | Static check that `consumed_days` is assigned only within `balances/services.py` |
| Domain purity (AD-11) | No file under `core/domain/` contains `django` |
| Every module traces to a requirement | The §11 matrix is complete in both directions |

### 9.5 Fixtures and coverage

Fixtures: `leave_types` (session-scoped, the four seeded types), `employee`, `manager_with_report`, `hr_admin`, `sys_admin`, `balance_with_days`, `pending_request`, `approved_request`. A thin `tests/factories.py` builds the object graph; no external factory library (§3).

Coverage targets: **100%** of `core/domain/`, **≥90%** of service modules, **≥70%** overall. The first target is non-negotiable — it is the rules engine.

---

## 10. Deployment View

### 10.1 Runtime topology

A single Python process serving HTTP, with one SQLite file on local disk. No external service, cache, broker, or container orchestration (guardrails C-10 to C-13).

```mermaid
flowchart LR
    B[Browser<br/>Bootstrap 5 UI] -->|HTTP| D[Django 5.2<br/>runserver / Waitress]
    D --> F[(data/elms.sqlite3<br/>+ -wal, -shm)]
    D --> S[static/<br/>vendored Bootstrap]
```

### 10.2 Local setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate          # schema + LeaveType seed data
python manage.py createsuperuser  # first SYS_ADMIN
python manage.py runserver
```

Tests: `pytest`. Lint and format: `ruff check .` and `ruff format .`.

### 10.3 SQLite file handling

| Concern | Approach |
|---|---|
| Location | `data/elms.sqlite3`, outside the source tree |
| Version control | `data/` is git-ignored, including the `-wal` and `-shm` sidecar files WAL mode creates |
| Backup | Stop the process and copy all three files, or use `sqlite3 .backup` for a consistent online copy |
| Reproducibility | `migrate` on an empty database yields a fully working system, because reference data is a data migration (§6.11) |
| Demonstration data | A `seed_demo` management command creates employees, managers, and sample requests — clearly separated from the reference-data migration |

---

## 11. Requirements Traceability Matrix

Every functional requirement and business rule, mapped to the component and layer that satisfies it, with the method by which it will be verified. The downstream testing and verification phases consume the Verification Method column directly.

### 11.1 Functional requirements

| Requirement | Component | Layer | Verification Method |
|---|---|---|---|
| FR-001 | `accounts` | Presentation + Framework | Integration test |
| FR-002 | `administration` (Django Admin) | Presentation | Manual check |
| FR-003 | `administration` (Django Admin, Groups) | Presentation + Data | Manual check |
| FR-004 | `accounts` + `core.guards` | Presentation + Application | Integration test |
| FR-005 | `accounts` | Framework | Integration test |
| FR-010 | `administration` (`EmployeeAdmin`) | Presentation + Data | Manual check |
| FR-011 | `administration` (`EmployeeAdmin`) | Presentation + Data | Manual check |
| FR-012 | `administration` (`LeaveTypeAdmin`) | Presentation + Data | Manual check |
| FR-013 | `administration` (`SystemSettingAdmin`) | Presentation + Data | Manual check |
| FR-020 | `balances` (`LeaveBalance`) | Data | Integration test |
| FR-021 | `balances.services.initialise_balances` | Application | Integration test |
| FR-023 | `balances` (`LeaveType.requires_balance`) | Data | Unit test |
| FR-024 | `balances.services.adjust_balance` | Application | Integration test |
| FR-025 | `balances` (`LeaveBalanceMovement`) | Data | Integration test |
| FR-026 | `approvals` → `balances.services.consume` | Application | Integration test |
| FR-027 | `leaverequests` → `balances.services.restore` | Application | Integration test |
| FR-030 | `leaverequests.services.submit_request` | Presentation + Application | Integration test |
| FR-031 | `core.domain.count_working_days` | Domain | Unit test |
| FR-032 | `leaverequests.services.validate_submission` | Application | Unit + integration test |
| FR-033 | `leaverequests.services.submit_request` | Application | Integration test |
| FR-034 | `leaverequests` request-list view | Presentation | Integration test |
| FR-035 | `reporting` employee dashboard | Presentation | Integration test |
| FR-036 | `leaverequests.services.cancel_request` | Application | Integration test |
| FR-037 | `leaverequests.services.cancel_request` | Application | Unit + integration test |
| FR-038 | `leaverequests` (no edit route exists) | Presentation | Manual check |
| FR-040 | `approvals.queries.pending_for_manager` | Presentation + Data | Integration test |
| FR-041 | `approvals` request-detail view | Presentation | Integration test |
| FR-042 | `approvals.services.approve_request` | Application | Integration test |
| FR-043 | `approvals.services.reject_request` | Application | Integration test |
| FR-044 | `approvals` decision form + service | Presentation + Application | Integration test |
| FR-045 | `approvals.services.approve_request` (IMMEDIATE txn) | Application | Integration test (concurrency, §9.3) |
| FR-046 | `reporting` team-leave list | Presentation + Data | Integration test |
| FR-047 | `approvals` status guard + conditional update | Application + Data | Unit + integration test |
| FR-048 | `core.guards.assert_is_direct_manager` | Domain + Application | Integration test |
| FR-050 | `notifications.services.notify` | Application | Integration test |
| FR-051 | `notifications.services.notify` | Application | Integration test |
| FR-052 | `notifications` context processor + view | Presentation | Integration test |
| FR-060 | `reporting` employee dashboard | Presentation | Integration test |
| FR-061 | `reporting` employee dashboard | Presentation | Integration test |
| FR-062 | `reporting` employee dashboard | Presentation | Integration test |
| FR-070 | `reporting` all-requests view | Presentation + Data | Integration test |
| FR-071 | `reporting` Leave Balance Report | Presentation + Data | Integration test |
| FR-072 | `reporting` Leave Requests Report | Presentation + Data | Integration test |
| FR-073 | `reporting` Employee Leave History Report | Presentation + Data | Integration test |
| FR-074 | `reporting` (on-screen only, no export) | Presentation | Manual check |
| FR-080 | `audit.services.log_request_action` | Application | Integration test |
| FR-081 | `core.guards.assert_can_view_activity` | Domain + Application | Integration test |

**47 of 47 functional requirements mapped.**

### 11.2 Business rules

| Rule | Component | Layer | Verification Method |
|---|---|---|---|
| BR-010 | `administration` seed migration | Data | Integration test |
| BR-011 | `LeaveType.annual_entitlement_days` = 20 | Data | Integration test |
| BR-012 | `LeaveType.annual_entitlement_days` = 10 | Data | Integration test |
| BR-013 | `LeaveType.annual_entitlement_days` = 5 | Data | Integration test |
| BR-014 | `LeaveType.requires_balance` = False | Data | Unit test |
| BR-015 | `Employee` schema (no grade/service/location fields) | Data | Manual check |
| BR-016 | `leave_year` fields on balance and request | Data | Unit test |
| BR-017 | No carry-forward code exists | — | Manual check |
| BR-018 | No encashment code exists | — | Manual check |
| BR-019 | `core.domain.same_leave_year` | Domain | Unit test |
| BR-100 | `DateField` only, no time component | Data | Unit test |
| BR-101 | `core.domain.count_working_days` | Domain | Unit test |
| BR-102 | `core.domain.count_working_days` | Domain | Unit test |
| BR-103 | `core.domain.calendar_span` + `calendar_days` CHECK | Domain + Data | Unit test |
| BR-110 | `LeaveBalance` CHECK constraint (AD-10) | Data | Unit + integration test |
| BR-111 | `core.domain.available_balance` | Domain | Unit test |
| BR-112 | `leaverequests.services.validate_submission` | Application | Unit test |
| BR-113 | `approvals.services.approve_request` | Application | Integration test (concurrency) |
| BR-114 | No conversion code exists | — | Manual check |
| BR-115 | `core.domain.periods_overlap` | Domain | Unit test |
| BR-120 | `LeaveRequest.status` choices | Data | Unit test |
| BR-121 | `submit_request` sets PENDING | Application | Integration test |
| BR-122 | Single decision path + conditional update | Application | Integration test |
| BR-123 | No scheduler exists (guardrail C-11) | — | Manual check |
| BR-124 | `cancel_request` (Pending branch) | Application | Integration test |
| BR-125 | `cancel_request` (Approved branch) | Application | Unit + integration test |
| BR-126 | `cancel_request` start-date guard | Application | Unit test |
| BR-127 | `balances.services.restore` | Application | Integration test |
| BR-128 | `reject_request` comment requirement | Application | Integration test |
| BR-129 | No resubmit route exists | Presentation | Manual check |
| BR-130 | No edit route exists | Presentation | Manual check |
| BR-131 | `core.domain.ALLOWED_TRANSITIONS` | Domain | Unit test |

**32 of 32 business rules mapped**, each to exactly one authoritative enforcement point.

### 11.3 Non-functional requirements

| NFR | Design decision | Verification Method |
|---|---|---|
| NFR-001 | AD-05 O(1) balance reads; mandatory pagination; `select_related` on list queries; indexes §6.9 | Integration test (query-count assertions) + manual timing |
| NFR-002 | Two-tier RBAC, §8.1 | Integration test |
| NFR-003 | Django PBKDF2-SHA256 hasher, no custom credential code | Integration test |
| NFR-004 | `ActivityLog` + `LeaveBalanceMovement`, both append-only | Integration test |
| NFR-005 | Server-rendered HTML, Bootstrap 5, no framework JS | Manual check |
| NFR-006 | Bootstrap 5 grid, vendored (AD-13) | Manual check |

### 11.4 Reverse traceability

Every component named in §5 traces to at least one requirement above. No component exists without a requirement behind it — the Phase 9 reverse check passes. `core` is justified by BR-100 to BR-115 and FR-031/FR-048/FR-081; `audit` by FR-025, FR-080, FR-081 and NFR-004.

---

## 12. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| RK-01 | **Timeline overrun** against C-03 with a single developer (C-02) | High | High | AD-01 and AD-12 remove the entire Administration UI from the build. §15's build sequence front-loads the rules engine so the riskiest work is done while the budget is intact. `notifications` is the designated first cut if the schedule slips — it duplicates information the dashboard already shows. |
| RK-02 | **Balance drift** between `consumed_days` and the movement ledger (the redundancy AD-05 accepts) | Medium | High | Single write path (`apply_movement`); co-committed writes; the §9.4 reconciliation test; the AD-10 CHECK constraint bounds the damage even if drift occurs. |
| RK-03 | **FR-045 approval race** overdraws a balance | Medium without mitigation | High | AD-09 `BEGIN IMMEDIATE` serialises the whole approval transaction; AD-10 CHECK constraint is the backstop; the §9.3 two-thread test proves it. |
| RK-04 | **SQLite single-writer contention.** All writes serialise; ~2,000 employees (A-02) share one write lock | Low | Medium | Accepted. Write volume is genuinely low — a leave request is a rare per-employee event, and reads dominate. WAL mode keeps readers non-blocking, and the 10-second busy timeout absorbs bursts. Revisit only if the deployment moves beyond the capstone. |
| RK-05 | **FR-071 report performance** against NFR-001 — ~6,000 balance rows | Medium | Medium | Stored `consumed_days` (AD-05) makes it a single indexed scan; mandatory pagination; `select_related("employee", "leave_type")` to prevent N+1; query-count assertion in tests. |
| RK-06 | **Django Admin is not a polished HR UI.** FR-002/FR-003/FR-010–013 are delivered through a generic interface | High | Low | Accepted deliberately. These are System Administrator functions used rarely by a technical user. The saving (RK-01) outweighs the polish. Employee-facing screens are all bespoke and Bootstrap-styled. |
| RK-07 | **Unpaid Leave special case** leaks conditionals through balance logic | Low | Medium | AD-14 replaces name comparisons with the `requires_balance` data flag, so every balance path stays uniform. |
| RK-08 | **AD-07's split interpretation of BR-103** may not match intent — the cap counts calendar days while deduction counts working days | Medium | Medium | Implemented literally as written and recorded as OQ-02 for design review. Changing it later is a one-line change in one pure function plus its tests. |
| RK-09 | **AD-15 rejections are enforcement decisions, not stated requirements.** Zero-working-day and cross-year requests are blocked | Medium | Low | Both are recorded as OQ-03 and OQ-04. Each is a single guard in `validate_submission` and trivially reversible. |
| RK-10 | **Concurrency test flakiness** — thread-timing tests can be unreliable in CI | Medium | Low | The test asserts final state (exactly one approval, balance never overdrawn), not timing or ordering. It uses a file-based database and a barrier to synchronise thread start. |

---

## 13. Assumptions

Design assumptions made by this document. These are **additional to** the requirements assumptions A-01 to A-09, which are not restated here.

| ID | Assumption |
|---|---|
| DA-01 | The `Employee` hierarchy has exactly one root whose `manager` is null. Everyone else has a manager (A-03), so every submitted request has an approver. |
| DA-02 | The current leave year is a `SystemSetting` value (FR-013), read at submission. BR-019 confines Version 1 to one year, so no rollover logic reads it. |
| DA-03 | `LeaveBalance.entitlement_days` is snapshotted from `LeaveType` when the balance row is created. A later entitlement change does not retroactively alter existing balances; HR uses FR-024 to adjust deliberately. |
| DA-04 | `calendar_days` and `working_days` are computed once at submission and stored immutably, so a later change to the calculator cannot alter an already-decided request. |
| DA-05 | Overlap (BR-115) is evaluated across all leave types, not per type — an employee cannot be on two kinds of leave on the same day. |
| DA-06 | Cancelling a request frees its dates immediately for overlap purposes, since BR-115 considers only `PENDING` and `APPROVED` rows. |
| DA-07 | HR balance adjustment (FR-024) takes the intended new consumed value; the service derives the delta and requires a note. |
| DA-08 | Notifications are per-user rows read on page render; there is no push channel, polling endpoint, or unread-count cache. |
| DA-09 | Django Admin registrations for `LeaveRequest`, `LeaveBalance`, `LeaveBalanceMovement`, and `ActivityLog` are **read-only**, so the Administration module cannot bypass the service layer's rules. |
| DA-10 | A single Django process serves the application. AD-09's lock discipline is correct across processes regardless, so this is a deployment simplification rather than a correctness dependency. |
| DA-11 | Requests are approved or rejected by a human; no timeout, default, or automatic decision exists (BR-123). |

---

## 14. Open Questions

Genuine decisions for the user. Each is currently resolved by a stated interpretation, so none blocks implementation — but each would change behaviour if answered differently.

| ID | Question | Current interpretation | Cost to change |
|---|---|---|---|
| OQ-01 | **O-03 carried forward:** does the 15-day maximum apply to Unpaid Leave? | Yes, per A-07. Implemented as `LeaveType.max_consecutive_calendar_days`, so it is per-type data rather than a hard-coded rule — a different answer for Unpaid Leave is a data change, not a code change. | Trivial (one row) |
| OQ-02 | **BR-103 measurement.** The cap counts *calendar* days while BR-101/BR-102 deduct *non-weekend* days, so a 15-calendar-day request deducts about 11. Is the cap meant to be 15 calendar days or 15 deducted days? | Calendar days, read literally from BR-103 (AD-07). | One line in one pure function, plus its tests |
| OQ-03 | **Zero-working-day requests.** A Saturday-to-Sunday request deducts nothing but would occupy overlap space. Should it be rejected? | Rejected (AD-15). | One guard |
| OQ-04 | **Requests spanning two leave years.** A 29 December to 3 January request cannot be charged to a single leave year, and BR-019 confines Version 1 to one. Should it be rejected, or split? | Rejected (AD-15). Splitting would require balance logic across two years, which BR-019 excludes. | One guard |
| OQ-05 | **Overlap endpoint inclusivity.** BR-115 does not state whether a request starting on the day another ends overlaps. | Inclusive both ends — it does overlap (AD-08). | One operator in one pure function |
| OQ-06 | **Manager group versus hierarchy.** FR-003 allows a user in the `MANAGER` group who has no direct reports, and an employee with reports who is not in the group. | Authority derives from the hierarchy; the group gates navigation only (AD-17). A `MANAGER` with no reports sees an empty queue. | Low — one guard and one navigation check |
| OQ-07 | **Baseline metadata discrepancy.** `agents/architecture-agent.md` §2 records the baseline as 34 business rules; `requirements.md` contains 32 (BR-010–019, BR-100–103, BR-110–115, BR-120–131). This document designs against the 32 that exist. | 32 is correct; the governance document's count is off by two. | Documentation only — no design impact |

---

## 15. Jira Planning Handoff

Inputs for the Jira MCP planning phase. Requirement identifiers are preserved verbatim throughout and are the linking key from `requirements.md` through this document into the backlog.

### 15.1 Epic candidates

| Epic | Goal | Modules | Requirements covered | Effort |
|---|---|---|---|---|
| **E1 — Foundation and Access Control** | A running Django project with authentication, role groups, and the employee/user data model | `accounts`, `core.guards`, `Employee` model | FR-001, FR-004, FR-005, FR-010, FR-011, NFR-002, NFR-003 | M |
| **E2 — Leave Domain Rules** | The pure rules engine, fully unit-tested, with no database | `core.domain` | FR-031, BR-019, BR-100, BR-101, BR-102, BR-103, BR-111, BR-115, BR-120, BR-131 | M |
| **E3 — Reference Data and Administration** | System Administrator can maintain users, roles, employees, leave types, and settings | `administration` | FR-002, FR-003, FR-012, FR-013, BR-010 to BR-018 | S |
| **E4 — Leave Balances** | Balance model, the single write path, the movement ledger, and HR adjustment | `balances`, `audit` (movement side) | FR-020, FR-021, FR-023, FR-024, FR-025, BR-110, BR-112, BR-114 | L |
| **E5 — Leave Request Lifecycle** | Employees can submit, view, and cancel requests, with full validation | `leaverequests` | FR-026(partial), FR-027, FR-030, FR-032 to FR-038, BR-121, BR-124 to BR-127, BR-129, BR-130 | L |
| **E6 — Approval Workflow** | Managers can approve and reject, with the FR-045 race closed | `approvals` | FR-026, FR-040 to FR-045, FR-047, FR-048, BR-113, BR-122, BR-128 | L |
| **E7 — Activity History and Notifications** | Append-only request audit trail and in-app notifications | `audit`, `notifications` | FR-050, FR-051, FR-052, FR-080, FR-081, NFR-004 | M |
| **E8 — Dashboards and Reporting** | Employee dashboard, manager team list, and the three HR reports | `reporting` | FR-035, FR-046, FR-060 to FR-062, FR-070 to FR-074, NFR-001 | M |

Eight epics against seven functional modules: E2 and E4 split the rules engine from its persistence, because the pure domain layer has no dependencies and can be completed and fully tested before any balance table exists. That split is what lets the riskiest logic be finished first.

### 15.2 Dependency map

```mermaid
flowchart TD
    E1[E1 Foundation<br/>and Access Control] --> E3[E3 Reference Data<br/>and Administration]
    E1 --> E4[E4 Leave Balances]
    E2[E2 Leave Domain Rules<br/>no dependencies] --> E4
    E2 --> E5[E5 Request Lifecycle]
    E3 --> E4
    E4 --> E5
    E4 --> E6[E6 Approval Workflow]
    E5 --> E6
    E5 --> E7[E7 Audit and<br/>Notifications]
    E6 --> E7
    E4 --> E8[E8 Dashboards<br/>and Reporting]
    E5 --> E8
    E6 --> E8

    style E2 fill:#e8f4ea,stroke:#2d6a4f
    style E6 fill:#fbeaea,stroke:#a83232
```

E2 has no dependencies at all and can start in parallel with E1.

### 15.3 Build sequence

| Order | Epic | Reasoning |
|---|---|---|
| 1 | **E2 — Leave Domain Rules** | Highest correctness risk, zero dependencies. Every rule in it is a pure function testable without a database, so it can reach 100% coverage before any infrastructure exists. Getting this wrong late is expensive; getting it right first costs nothing. |
| 2 | **E1 — Foundation and Access Control** | Everything else needs `User`, `Employee`, and the role groups. |
| 3 | **E3 — Reference Data and Administration** | Cheap (Django Admin) and unblocks E4 by supplying `LeaveType` rows. |
| 4 | **E4 — Leave Balances** | The second-highest-risk area (RK-02). Establishes the single write path and the movement ledger before anything can call them. |
| 5 | **E5 — Request Lifecycle** | First end-to-end user journey. Consumes E2's rules and E4's balances. |
| 6 | **E6 — Approval Workflow** | Contains the FR-045 race (RK-03). Deliberately built after E4 and E5 so the transaction has real balance and request behaviour to serialise against. |
| 7 | **E7 — Audit and Notifications** | Cross-cutting; hooks into lifecycle events that now exist. |
| 8 | **E8 — Dashboards and Reporting** | Pure read layer over settled data. Lowest risk, and the correct schedule buffer — if time runs short, reports degrade gracefully where core workflow would not. |

The principle: **rules engine and balance model before any CRUD screen.** Steps 1 and 4 hold the two risks that would be most expensive to discover late.

### 15.4 PR-sized increments

Each slice is a coherent vertical — schema, logic, and its tests together — never a horizontal layer.

| Epic | Increments |
|---|---|
| E1 | (a) Project skeleton, settings split, SQLite config with WAL and IMMEDIATE · (b) `Employee` model and migration · (c) Login/logout and the post-login landing page · (d) Role groups, `role_required`, and the object guards |
| E2 | (a) `count_working_days` and `calendar_span` with the full BR-101–103 boundary suite · (b) `periods_overlap` with the BR-115 suite · (c) `available_balance` and `same_leave_year` · (d) `ALLOWED_TRANSITIONS` and `is_transition_allowed` |
| E3 | (a) `LeaveType`, `SystemSetting` models and the reference-data migration · (b) Admin registrations, including read-only registrations for request and balance tables (DA-09) |
| E4 | (a) `LeaveBalance` model with the AD-10 CHECK constraint · (b) `LeaveBalanceMovement` and `apply_movement`, the single write path · (c) `initialise_balances` on employee creation · (d) `adjust_balance` plus the §9.4 reconciliation test |
| E5 | (a) `LeaveRequest` model, constraints, indexes · (b) `validate_submission` wiring every BR to E2's functions · (c) Submit flow with the FR-031 day preview · (d) Request list and detail views · (e) Cancel flow for both Pending and Approved branches |
| E6 | (a) Manager pending queue with the FR-048 guard · (b) `approve_request` inside the IMMEDIATE transaction · (c) `reject_request` with the mandatory comment · (d) **The §9.3 two-thread race test** — its own increment, because it is the single most important test in the suite |
| E7 | (a) `ActivityLog` and `log_request_action` on all four actions · (b) FR-081 visibility guard and the history partial · (c) `Notification` model and `notify` · (d) Unread display and mark-read |
| E8 | (a) Employee dashboard, three panels · (b) Manager team-leave list with date filter · (c) Leave Balance Report with pagination · (d) Leave Requests Report with filters · (e) Employee Leave History Report |

### 15.5 Story seeds

Titles only, with requirement IDs. Acceptance criteria are the planning phase's work.

**E1** — Scaffold Django project with SQLite WAL and IMMEDIATE transactions *(AD-09)* · Create Employee model with manager self-reference *(FR-010, FR-011)* · Implement local username/password login *(FR-001, NFR-003)* · Implement logout and session termination *(FR-005)* · Define the four role groups *(FR-003, AD-04)* · Implement role-gate decorator and object guards *(FR-004, FR-048, FR-081, NFR-002)*

**E2** — Implement working-day calculator *(BR-101, BR-102, FR-031)* · Implement calendar-span cap *(BR-103, AD-07)* · Implement overlap predicate *(BR-115, AD-08)* · Implement available-balance function *(BR-111)* · Implement single-leave-year guard *(BR-019, AD-15)* · Define the request state-transition table *(BR-120, BR-131)*

**E3** — Create LeaveType model with entitlement and balance flag *(FR-012, BR-010 to BR-014, AD-14)* · Seed the four leave types via data migration *(BR-010 to BR-013)* · Create SystemSetting model and admin *(FR-013)* · Configure user and role administration *(FR-002, FR-003)* · Configure employee administration *(FR-010, FR-011)* · Register request and balance tables read-only *(DA-09)*

**E4** — Create LeaveBalance model with the balance CHECK constraint *(FR-020, BR-110, AD-10)* · Create LeaveBalanceMovement append-only ledger *(FR-025, AD-05)* · Implement `apply_movement` as the single write path *(FR-026, FR-027, AD-05)* · Initialise balances on employee creation *(FR-021)* · Exclude Unpaid Leave from balance tracking *(FR-023, BR-014)* · Implement HR balance adjustment with mandatory note *(FR-024, DA-07)* · Add the ledger reconciliation test *(RK-02)*

**E5** — Create LeaveRequest model with constraints and indexes *(FR-030, BR-100, BR-120)* · Implement submission validation against all business rules *(FR-032, BR-112, BR-115, BR-103)* · Implement day-count preview before submission *(FR-031)* · Implement submit flow setting Pending status *(FR-033, BR-121)* · Implement employee request history view *(FR-034)* · Implement cancellation of a Pending request *(FR-036, BR-124)* · Implement cancellation of an Approved request before start date *(FR-037, BR-125, BR-126, BR-127)* · Confirm no edit or resubmit route exists *(FR-038, BR-129, BR-130)*

**E6** — Implement manager pending-request queue *(FR-040)* · Implement request detail with requester balance *(FR-041)* · Implement approval with balance re-validation *(FR-042, FR-045, BR-113)* · Implement rejection with mandatory comment *(FR-043, FR-044, BR-128)* · Enforce Pending-only and direct-report-only decisions *(FR-047, FR-048)* · Deduct balance at approval *(FR-026)* · Add the two-thread approval race test *(FR-045, RK-03)*

**E7** — Create ActivityLog model *(FR-080)* · Log all four request actions *(FR-080, NFR-004)* · Implement activity-history visibility guard *(FR-081)* · Create Notification model *(FR-050)* · Notify manager on submission *(FR-050)* · Notify employee on decision *(FR-051)* · Display unread notifications *(FR-052)*

**E8** — Implement employee dashboard with balances, pending, and approved panels *(FR-035, FR-060, FR-061, FR-062)* · Implement manager team-leave list with date filter *(FR-046)* · Implement Leave Balance Report with pagination *(FR-071, NFR-001)* · Implement Leave Requests Report with date and status filters *(FR-072)* · Implement Employee Leave History Report *(FR-073)* · Implement all-requests view for HR *(FR-070)* · Confirm on-screen display only, no export *(FR-074)*

### 15.6 Notes for the planning agent

- Requirement IDs are verbatim. `requirements.md` has intentional gaps — FR-022, A-08, O-01, O-02 are retired, not missing.
- Every story above cites at least one requirement ID. A story with no ID would be scope creep and should be rejected.
- The seven open questions in §14 are user decisions, not stories. Do not create tickets to "investigate" them.
- Design decisions are addressable by `AD-nn` and risks by `RK-nn`, so a review comment or ticket can cite one precisely.
- E2 can start in parallel with E1. Every other epic follows §15.3.

---

## Appendix — Governance Compliance

| Success criterion | Status |
|---|---|
| Every FR mapped to a named component | ✅ 47 of 47 (§11.1) |
| Every BR mapped to one authoritative enforcement point | ✅ 32 of 32 (§11.2, §8.4) |
| Every FR and BR carries a Verification Method | ✅ (§11.1, §11.2) |
| Every NFR met by a specific design decision | ✅ (§1, §11.3) |
| O-03 acknowledged with interpretation | ✅ OQ-01 |
| No component without a requirement | ✅ (§5.10, §11.4) |
| Python, SQLite, Bootstrap 5, Pytest as mandated | ✅ (§3) |
| Framework choice stated with justification | ✅ AD-01 |
| Override of `requirements.md` C-05 recorded | ✅ (§1) |
| Every stack layer concrete with a version | ✅ (§3) |
| No guardrail C-09 to C-14 violated | ✅ Monolith, SQLite only, no broker, no orchestration, no external service, integer balances |
| Module count 9 or fewer | ✅ 7 functional + 2 cross-cutting (AD-16) |
| Dependencies declared and unidirectional | ✅ (§4.2, §5) |
| Business rules independent of framework and ORM | ✅ AD-11, verified by the §9.4 purity test |
| Three calculators unit-testable without a database | ✅ (§9.1 level L1) |
| Boundary cases named for BR-101, BR-102, BR-103 | ✅ (§9.2) |
| FR-045 concurrency has a stated test approach | ✅ (§9.3) |
| Fixture and test-data strategy specified | ✅ (§9.5) |
| FR-045 designed against SQLite's locking model | ✅ AD-09 — `BEGIN IMMEDIATE`, not row locks |
| Leave-day calculation is a pure Python function | ✅ (§7.2), BR-103 interpretation stated in AD-07 |
| Balance-integrity approach chosen and justified | ✅ AD-05 |
| Overlap predicate precise on endpoint inclusivity | ✅ AD-08 |
| Decision Log with an `AD-nn` entry per significant choice | ✅ 17 entries (§2.3) |
| §15 contains all five handoff deliverables | ✅ Epics, dependency map, sequence, PR increments, story seeds |
| Requirement IDs verbatim, retired gaps untouched | ✅ |
| Entities include keys, nullability, constraints | ✅ (§6.2 to §6.8) |
| Request state machine with transitions and guards | ✅ (§6.10) |
| Approval transaction boundary explicit | ✅ (§7.1) |
| Risks include mitigations | ✅ 10 risks (§12) |
| Open questions are genuine user decisions | ✅ 7 (§14) |
| Diagrams in Mermaid: component, ER, approval sequence, epic dependencies | ✅ (§2.1, §5, §6.1, §6.10, §7.1, §10.1, §15.2) |
