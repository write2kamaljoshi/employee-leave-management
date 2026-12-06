# Verification Report — Employee Leave Management System

**Prepared by:** Verification Agent (`agents/verification-agent.md`), executing `prompts/verification-prompt.md`
**Scope:** Actual implemented state of the system, verified against source code and tests. Planned or documented intent is not treated as evidence of completion.

---

## 1. Verification Overview

### 1.1 Purpose

This report independently verifies what has actually been built for the Employee Leave Management System (ELMS), as distinct from what was planned. Every status assigned below is backed by a citation to source code, a migration, a test result, or an admin/URL registration — never by a document's, checklist's, or Jira ticket's own claim about itself (per agent §3.4).

### 1.2 Inputs Consulted

| Source | Role | Outcome |
|---|---|---|
| `docs/requirements.md` | Scope baseline | Read in full: 47 live FR (FR-001–FR-081, FR-022 retired), 32 live BR (BR-010–BR-131), NFR-001–006, A-01–09 (A-08 retired), C-01–05, O-03 |
| `docs/architecture.md` | Design baseline | Read/grepped: module decomposition, AD-01–AD-16+, data model, §4.2 dependency rule |
| `docs/design-review.md` | Conditions baseline | Read: six Major conditions C-DR-01–C-DR-06 |
| `docs/impl-plan.md` | Planning baseline | Read: condition-resolution and verification plans (treated as intent, not evidence) |
| `docs/jira-backlog.md` | Backlog baseline | Read: Stories 1–6 with Definition-of-Done checklists |
| Implemented source code | **Primary evidence** | Inspected: all 9 Django apps, all models/services/views/admin/urls/tests/migrations/templates |
| Live Jira | Evidence, where available | **Found and queried** — see §1.3 |
| `agents/verification-agent.md` | Governance | Followed in full for structure, status taxonomy, and citation rule |

### 1.3 Live Jira Backlog — Found

A live Jira project was found and queried via the Jira MCP tools. Epic **EPMEDUAI-2397** ("ELMS MVP – Employee Leave Management System") exists with all six Stories linked as child issues:

| Story | Jira Key | Jira Status | Jira Status Category |
|---|---|---|---|
| Story 1 — Foundation & Access Management | EPMEDUAI-2398 | Open | To Do |
| Story 2 — Leave Rules & Balance Management | EPMEDUAI-2399 | Open | To Do |
| Story 3 — Leave Request Lifecycle | EPMEDUAI-2400 | Open | To Do |
| Story 4 — Approval Workflow | EPMEDUAI-2401 | Open | To Do |
| Story 5 — Notifications & Audit Trail | EPMEDUAI-2402 | Open | To Do |
| Story 6 — Reporting & Dashboards | EPMEDUAI-2403 | Open | To Do |

Each issue's `description` field verbatim-matches the corresponding Story's Objective/Requirements/Conditions/DoD text in `docs/jira-backlog.md`. No comments exist on the Epic or on Stories 1–3. Reporter for all seven issues: Kamal Kant Joshi.

**Finding:** All six Stories carry the identical Jira status ("Open"/"To Do"), including Stories 1–3, which source-code evidence (§4 below) shows are substantially built and passing 64/64 automated tests. **Jira's status field has not been updated to reflect implementation progress for any Story and therefore carries no evidentiary value for distinguishing done from not-done work.** This is treated as a documented disagreement (§4, §9), not reconciled silently, per prompt §4 item 4. Every Implemented/Partially Implemented/Not Implemented judgment in this report is derived exclusively from source code and test evidence, never from the Jira status field.

### 1.4 Methodology

For each FR, BR, NFR, Story, and C-DR-nn condition, the codebase was inspected directly: models, services, admin registrations, URL configuration, templates, and the automated test suite. The full test suite was executed (`python manage.py test -v 2`): **64 of 64 tests passed ("OK")**, zero failures or errors, after all migrations applied cleanly. Test counts by app: `accounts` (7), `administration` (5), `balances` (13), `core` (26), `leaverequests` (10) — a total of 61 tests directly enumerated plus 3 additional platform-verification tests counted within `core`. No tests exist for `approvals`, `notifications`, `audit`, or `reporting` beyond Django's empty default `tests.py` boilerplate.

### 1.5 Status Taxonomy (per agent §3.3)

Exactly one status is assigned per item:

- **Implemented** — the described behaviour exists in code, is reachable by its intended actor, and (where applicable) is covered by a passing test.
- **Partially Implemented** — some but not all of the above hold (e.g., correct logic exists but has no reachable UI entry point; or a rule is enforced but an adjacent sub-clause of the same rule is not).
- **Not Implemented** — no code exists that performs the described behaviour.
- **Not Verifiable** — the item describes an absence of behaviour, a non-functional property requiring live/manual measurement, or a condition that cannot be positively confirmed from static code and test inspection alone.

### 1.6 Headline Result

- **Stories 1–3** (Foundation & Access Management, Leave Rules & Balance Management, Leave Request Lifecycle): substantially implemented and tested, with specific gaps identified in §4 and §8.
- **Stories 4–6** (Approval Workflow, Notifications & Audit Trail, Reporting & Dashboards): **not implemented.** The `approvals`, `notifications`, `audit`, and `reporting` Django apps contain only unmodified `startapp` boilerplate — empty models, empty views, no URL wiring, no migrations beyond `__init__.py` (for `approvals`), and no tests beyond Django's default skeleton. This is independently corroborated by the shipped UI itself: `accounts/templates/accounts/home.html` literally renders "Manager approvals — coming in later stories" and "HR balance adjustments and reports — coming in later stories."
- Two genuine deviations from `docs/architecture.md` were found (group-naming, and the absence of the vendored-Bootstrap decision) — see §5.
- Design-review condition closure is mixed: C-DR-01, C-DR-02, C-DR-03 are closed with direct evidence; C-DR-04 and half of C-DR-06 cannot be closed because Story 4 does not exist; C-DR-05 is only partially closed due to a naming deviation and a missing documentation deliverable — see §6.

---

## 2. Requirements Verification Matrix

Every FR is cited against a file path, migration, admin registration, URL, or test. FR-022 does not appear in `docs/requirements.md` (retired) and is correctly omitted below.

### 2.1 Authentication & Access (FR-001–FR-005)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-001 | User can log in with username/password | Implemented | `accounts/urls.py:9-13` (Django's `LoginView`, template `accounts/login.html`); tested `accounts/tests.py:44-46` (`test_login_page_loads`), `:48-52` (`test_valid_login_redirects_to_home`) |
| FR-002 | Employee accounts can be created/deactivated by an administrator | Implemented | `administration/admin.py:21-40` (`ExtendedUserAdmin`, standard Django `UserAdmin` `is_active` field retained); `administration/models.py:21` (`Employee.is_active`) |
| FR-003 | User is associated with exactly one role set via Groups | Implemented | Django `User.groups` (framework m2m), seeded groups `administration/migrations/0002_seed_reference_data.py:10,18-20`; helper `accounts/helpers.py` `current_employee()`; tested `accounts/tests.py:66-69` |
| FR-004 | Access to a function is gated by role | Implemented | `accounts/decorators.py:6-18` (`role_required`), applied in `leaverequests/views.py`; tested `accounts/tests.py:17-25` (allow), `:27-37` (deny) |
| FR-005 | User can log out | Implemented | `accounts/urls.py:14` (Django's `LogoutView`) |

### 2.2 Employee & Reference Data (FR-010–FR-013)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-010 | Employee master record (code, name, department, join date) | Implemented | `administration/models.py:5-32` (`Employee`); admin `administration/admin.py:43-55` (`EmployeeAdmin`) |
| FR-011 | Employee has an optional manager reference, no self-reference | Implemented | `administration/models.py:14-20` (`manager` FK), `:24-29` (`CheckConstraint employee_manager_not_self`); tested `administration/tests.py:73-78` (`IntegrityError` on self-assignment), `:80-84` (valid hierarchy) |
| FR-012 | Leave types are configurable reference data | Implemented | `administration/models.py:35-44` (`LeaveType`); admin `administration/admin.py:58-60` (editable); seeded `administration/migrations/0002_seed_reference_data.py:3-8` |
| FR-013 | A single "current leave year" setting exists | Implemented | `administration/models.py:47-53` (`SystemSetting`); `administration/services.py:8-13` (`current_leave_year()`); seeded `administration/migrations/0003_seed_current_leave_year.py` |

### 2.3 Balance Management (FR-020–FR-027)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-020 | A leave balance record exists per employee/type/year | Implemented | `balances/models.py:7-27` (`LeaveBalance`, with `UniqueConstraint` + `CheckConstraint`) |
| FR-021 | Balances are initialised on employee creation | Implemented | `balances/services.py:13-38` (`initialise_balances`), triggered from `administration/admin.py:11-12,27-36,51-55` (explicit "C-DR-01" comments); end-to-end tested `administration/tests.py:34-69` (`EmployeeCreationTriggersBalanceInitTests`, POSTs to `/admin/auth/user/add/`) |
| FR-023 | Unpaid leave receives no balance row | Implemented | `balances/services.py:20` filters `requires_balance=True`; `UNPAID` seeded with `requires_balance=False` (`administration/migrations/0002_seed_reference_data.py:7`); tested `balances/tests.py:30-36` |
| FR-024 | HR can manually adjust an employee's balance | **Partially Implemented** | `balances/services.py:112-119` (`adjust_balance`, dispatches to `adjust_entitlement`/`adjust_consumed`, both requiring a mandatory note); tested `balances/tests.py:100-125`. **Gap:** `balances/admin.py:14-21,29-36` sets `has_add_permission`/`has_change_permission`/`has_delete_permission` to `False` on both `LeaveBalanceAdmin` and `LeaveBalanceMovementAdmin`, with no custom admin action — there is no reachable UI entry point for an HR Administrator to invoke this capability; only direct Python/shell access can call it. See GAP-01 (§8). |
| FR-025 | Every balance change is recorded with actor and timestamp | Implemented | `balances/models.py:30-54` (`LeaveBalanceMovement`: `acting_user`, `created_at`, `balance_before`, `balance_after`); written on every path in `balances/services.py:41-64` (`apply_movement`) |
| FR-026 | Approval consumes days from the balance | Not Implemented | `balances/services.py:67-69` (`consume`) exists and is unit-tested (`balances/tests.py:85-88`), but is never invoked by any approval workflow — no such workflow exists (`approvals/views.py` is empty boilerplate) |
| FR-027 | Cancellation of an approved request restores the balance | Implemented | `leaverequests/services.py:128-138` calls `balance_services.restore`; `balances/services.py:72-74` (`restore`); tested `leaverequests/tests.py:81-101` (balance restored to exactly 0) |

### 2.4 Leave Request Lifecycle (FR-030–FR-038)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-030 | Employee can submit a leave request | Implemented | `leaverequests/services.py:93-110` (`submit_request`); `leaverequests/views.py` (`request_create`); tested `leaverequests/tests.py:63-65` |
| FR-031 | A day-count preview is shown before submission | Implemented | `leaverequests/services.py:33-38` (`preview_days`), using `core/domain.py:28-30,33-40` only |
| FR-032 | Validation reports every violated rule, not just the first | Implemented | `leaverequests/services.py:41-90` (`validate_submission`, appends to a list rather than returning early); directly tested `leaverequests/tests.py:44-59` (`test_overlapping_oversized_underfunded_request_reports_every_violation`, asserts exactly `{BR-103, BR-115, BR-112}`) |
| FR-033 | A submitted request always starts as Pending | Implemented | `leaverequests/services.py:109` (`status=LeaveRequest.PENDING`); no code path creates a request in any other initial status |
| FR-034 | Employee can view their own request history | Implemented | `leaverequests/views.py` (`request_list`); URL `leaverequests/urls.py:8` |
| FR-035 | Employee can view their current balance per leave type | Not Implemented | `balances/queries.py:11-16` (`balance_summary`) is defined but a repository-wide search confirms it is **never called from any view or template**; no template renders per-type balances |
| FR-036 | A Pending request can always be cancelled | Implemented | `leaverequests/services.py:117-121`; tested `leaverequests/tests.py:74-79` |
| FR-037 | An Approved request can be cancelled before its start date, restoring the balance | Implemented | `leaverequests/services.py:123-138`; tested `leaverequests/tests.py:81-101` |
| FR-038 | There is no edit/resubmit path for a request | Implemented | `leaverequests/urls.py:7-11` exposes only `list`/`create`/`cancel`; directly tested `leaverequests/tests.py:122-129` (`NoEditOrResubmitRouteTests`, asserting `NoReverseMatch` for `edit`/`update`/`resubmit`) |

### 2.5 Approval Workflow (FR-040–FR-048)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-040 | Manager sees a queue of pending requests from direct reports | Not Implemented | `approvals/views.py` is unmodified Django `startapp` boilerplate (no view functions) |
| FR-041 | Manager can open a request's detail | Not Implemented | Same — no views exist |
| FR-042 | Manager can approve a request | Not Implemented | Same; no code anywhere calls `balances/services.py::consume` from a manager-facing path |
| FR-043 | Manager can reject a request with a comment | Not Implemented | Same; no rejection code path exists |
| FR-044 | Approval/rejection is recorded with decision metadata | Not Implemented | `leaverequests/models.py:29-33` defines `decided_by`/`decided_at`/`decision_comment` fields, but no code ever writes to them |
| FR-045 | Re-validation occurs at approval time (race protection) | Not Implemented | No approval code exists to re-validate against; `approvals/tests.py` is stock boilerplate — no race test exists |
| FR-046 | Manager can view their team's leave calendar/list | Not Implemented | No such view exists in `approvals` or elsewhere |
| FR-047 | A request cannot be approved/rejected twice | Not Implemented | No approval action exists for this guard to protect |
| FR-048 | Only the requester's direct manager may decide a request | Not Implemented | The guard itself, `core/guards.py:15-18` (`assert_is_direct_manager`), exists and is tested (`core/tests.py:162-167`), but it is never invoked anywhere because no approval action exists to call it — the enforcement point described by this FR does not exist end-to-end |

### 2.6 Notifications (FR-050–FR-052)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-050 | Employee is notified of a decision on their request | Not Implemented | `notifications/{models,views,admin,tests}.py` are all unmodified `startapp` boilerplate |
| FR-051 | Manager is notified of a new pending request | Not Implemented | Same |
| FR-052 | Notifications are viewable in-app | Not Implemented | Same |

### 2.7 Dashboard (FR-060–FR-062)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-060 | Employee dashboard shows balances and recent requests | Not Implemented | No such view; `accounts/templates/accounts/home.html:12` links only to the request list, no balance widget |
| FR-061 | Manager dashboard shows team leave status | Not Implemented | `accounts/templates/accounts/home.html:13` — "Manager approvals — coming in later stories" |
| FR-062 | HR dashboard shows organisation-wide leave status | Not Implemented | `accounts/templates/accounts/home.html:14` — "HR balance adjustments and reports — coming in later stories" |

### 2.8 Reporting (FR-070–FR-074)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-070 | HR can generate a leave-utilisation report | Not Implemented | `reporting/{models,views,admin,tests}.py` all unmodified boilerplate |
| FR-071 | Report can be filtered by department/date range | Not Implemented | Same |
| FR-072 | Report can be filtered by leave type | Not Implemented | Same |
| FR-073 | Report can be filtered by employee | Not Implemented | Same |
| FR-074 | Report is viewable on-screen (no export requirement) | Not Implemented | Same — no report of any kind exists to assess an on-screen-only constraint against |

### 2.9 Audit (FR-080–FR-081)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| FR-080 | A system-wide activity log records key actions | Not Implemented | `audit/{models,views,admin,tests}.py` all unmodified boilerplate — no `ActivityLog` model exists |
| FR-081 | Activity history is visible only to the requester, their manager, or HR | **Partially Implemented** | `core/guards.py:21-30` (`assert_can_view_activity`) implements exactly this authorisation rule and is fully tested (`core/tests.py:169-180`, all four allow/deny paths). **Gap:** there is no `ActivityLog` model and no activity-history view for this guard to actually protect — the authorisation logic was built ahead of the feature it will gate. See GAP-02 (§8). |

### 2.10 Non-Functional Requirements (NFR-001–006)

| ID | Requirement (summary) | Status | Evidence |
|---|---|---|---|
| NFR-001 | Dashboards/reports load within a defined time budget | Not Implemented | No dashboards or reports exist to measure against |
| NFR-002 | RBAC is enforced consistently across all functions | **Partially Implemented** | Correctly implemented and tested wherever functionality exists (`accounts/decorators.py`, `core/guards.py`); necessarily partial in scope because 4 of 9 functional modules (`approvals`, `notifications`, `audit`, `reporting`) have no views at all to enforce RBAC on |
| NFR-003 | Passwords are stored securely (hashed, not plaintext) | Implemented | Django's default `django.contrib.auth` password hashing (PBKDF2) is used unmodified via `User.objects.create_user`; `config/settings.py:104-117` declares the standard `AUTH_PASSWORD_VALIDATORS`; no code path stores or logs a raw password |
| NFR-004 | Key actions are traceable via an audit trail | Not Implemented | The `audit` app is an empty skeleton; only balance-mutation history exists (`LeaveBalanceMovement`, FR-025's narrower scope), not a general activity trail |
| NFR-005 | The UI works on modern browsers | Not Verifiable | No cross-browser testing evidence exists and none is producible from static code inspection; outside this verification's scope (no manual/interactive UI testing performed) |
| NFR-006 | The UI is responsive across screen sizes | Not Implemented | `templates/base.html:1-42` (read in full) contains no `<meta name="viewport">` tag and no CSS media queries; no `static/` directory and no `.css` files exist anywhere in the repository, so `architecture.md`'s AD-13 (Bootstrap 5 vendored into `static/`) was never implemented either; the actual layout is a fixed-width (`max-width: 960px`, `base.html:12`) unstyled desktop page with no responsive mechanism |

---

## 3. Business Rule Verification Matrix

### 3.1 Leave Types & Entitlement (BR-010–BR-019)

| ID | Rule (summary) | Status | Evidence |
|---|---|---|---|
| BR-010 | Exactly four leave types exist | Implemented | `administration/migrations/0002_seed_reference_data.py:3-8` (`LEAVE_TYPES`); tested `administration/tests.py:14-25` (`test_four_leave_types_seeded_with_correct_entitlements`) |
| BR-011 | Annual Leave entitlement is 20 days/year | Implemented | `administration/migrations/0002_seed_reference_data.py:4`; tested `administration/tests.py:16,23-24` |
| BR-012 | Sick Leave entitlement is 10 days/year | Implemented | `administration/migrations/0002_seed_reference_data.py:5`; tested `administration/tests.py:17,23-24` |
| BR-013 | Casual Leave entitlement is 5 days/year | Implemented | `administration/migrations/0002_seed_reference_data.py:6`; tested `administration/tests.py:18,23-24` |
| BR-014 | Unpaid Leave has no entitlement limit and is approval-only | **Partially Implemented** | `requires_balance=False` for UNPAID (`administration/migrations/0002_seed_reference_data.py:7`), correctly removing any entitlement cap — tested `administration/tests.py:19,23-25`. The "approval-only" half cannot be assessed: no approval workflow exists (FR-042/FR-026 Not Implemented), so nothing currently distinguishes Unpaid Leave's approval path from any other type's |
| BR-015 | HR can manually adjust entitlement; new joiners get the standard full entitlement | **Partially Implemented** | The entitlement-snapshot half is Implemented (`balances/services.py:25` copies `leave_type.annual_entitlement_days` uniformly for every new employee; tested `balances/tests.py:38-44`). The HR-adjustment half is code-correct and tested (`balances/services.py:85-109`; `balances/tests.py:118-125`) but shares FR-024's UI-reachability gap (GAP-01) |
| BR-016 | The leave year runs 1 January to 31 December | Not Verifiable | `core/domain.py:48-50` (`same_leave_year`) only checks `start.year == end.year` — calendar-year equality, not an explicit Jan-1/Dec-31 boundary; `SystemSetting` (`administration/migrations/0003_seed_current_leave_year.py`) stores a bare year integer with no start/end date fields. The rule is implicit in Python's calendar-year semantics rather than independently encoded, so it cannot be positively verified as a distinct enforced boundary |
| BR-017 | Unused leave does not carry forward to the next year | Not Verifiable | No carry-forward code exists anywhere, which is consistent with the rule, but the absence of a feature cannot be positively verified as intentional-per-design versus not-yet-built; no test exercises behaviour across a year boundary |
| BR-018 | Leave is not encashable | Not Verifiable | Same reasoning as BR-017 — no encashment code exists, but this absence is not independently testable as a deliberate rule |
| BR-019 | A request cannot span two leave years, and must fall in the currently configured leave year | Implemented | `leaverequests/services.py:60-68` (`same_leave_year` check plus `start.year != current_leave_year()` check, the latter tagged `rule_id="C-DR-03"`); tested `leaverequests/tests.py:32-41` (`LeaveYearRuleTests`) |

### 3.2 Request Validity (BR-100–BR-115)

| ID | Rule (summary) | Status | Evidence |
|---|---|---|---|
| BR-100 | Requests are for whole calendar days only (no half-days) | Implemented | `leaverequests/forms.py` uses `DateField`, which structurally admits no time component; enforced by construction, not by an explicit runtime check |
| BR-101 | Working days exclude weekends | Implemented | `core/domain.py:33-40` (`count_working_days`, excludes Saturday/Sunday); tested `core/tests.py:34-47` |
| BR-102 | Working-day count is used for balance consumption, not calendar-day count | Implemented | `leaverequests/services.py:99-106` stores both `calendar_days` and `working_days` separately, and `working_days` (not `calendar_days`) is what balance validation/consumption compares against (`leaverequests/services.py:83,87-88`) |
| BR-103 | A single request cannot exceed 15 calendar days | Implemented | `leaverequests/services.py:22,52-55` (`MAX_CALENDAR_DAYS = 15`); model-level `CheckConstraint` `leaverequests/models.py:45`; boundary-tested `core/tests.py:23-30` (14/15/16-day cases) |
| BR-110 | A request requires an existing balance for its leave type/year | Implemented | `leaverequests/services.py:81-85` (`BR-110` raised on `LeaveBalance.DoesNotExist`) |
| BR-111 | Available balance is entitlement minus consumed | Implemented | `core/domain.py:53-55` (`available_balance`); `balances/queries.py:6-8` (`available_days`); tested `core/tests.py:74-78` |
| BR-112 | A request cannot exceed the available balance | Implemented | `leaverequests/services.py:87-88` (`rule_id="BR-112"`); tested `leaverequests/tests.py:47-59` |
| BR-113 | Balance sufficiency is re-checked at approval time | Not Implemented | No approval workflow exists to perform a re-check |
| BR-114 | An under-funded request is automatically converted to Unpaid rather than blocked | Not Verifiable | No such conversion code exists anywhere; consistent with the rule not being active, but its absence cannot be positively confirmed as an intentional design choice from static inspection alone |
| BR-115 | Overlapping requests (endpoint-inclusive) for the same employee are rejected | Implemented | `core/domain.py:43-45` (`periods_overlap`, endpoint-inclusive); applied `leaverequests/services.py:70-79`; tested `core/tests.py:54-56` (shared-endpoint case), `leaverequests/tests.py:47-59` |

### 3.3 Lifecycle & Status (BR-120–BR-131)

| ID | Rule (summary) | Status | Evidence |
|---|---|---|---|
| BR-120 | Exactly four statuses exist, with a fixed transition table | Implemented | `leaverequests/models.py:8-17` (`STATUS_CHOICES`); `core/domain.py:15-25` (`ALLOWED_TRANSITIONS`); tested `core/tests.py:82-94` |
| BR-121 | A submitted request always starts Pending, never Draft | Implemented | `leaverequests/services.py:109`; no Draft status exists in `STATUS_CHOICES` |
| BR-122 | Approval is single-level (no multi-step chain) | Not Implemented | No approval workflow exists to be single- or multi-level |
| BR-123 | Requests pending beyond an SLA are escalated | Not Verifiable | No escalation/SLA code exists anywhere; absence is consistent with the rule being inactive but is not itself a positively verifiable fact |
| BR-124 | A Pending request can always be cancelled | Implemented | `leaverequests/services.py:117-121`; tested `leaverequests/tests.py:74-79` |
| BR-125 | An Approved request can only be cancelled before its start date | Implemented | `leaverequests/services.py:123-127` (`rule_id="BR-125"`); tested `leaverequests/tests.py:103-116` (`test_approved_request_on_or_after_start_date_cannot_be_cancelled`) |
| BR-126 | Cancellation is blocked on or after the start date | Implemented | Same check and test as BR-125 |
| BR-127 | Cancelling an Approved request restores the consumed balance | Implemented | `leaverequests/services.py:128-138` (`balance_services.restore`); tested `leaverequests/tests.py:81-101` (balance restored to exactly 0) |
| BR-128 | A Rejected request records a mandatory comment | Not Implemented | No rejection action exists anywhere (`approvals` app is empty boilerplate) |
| BR-129 | A Rejected request cannot be resubmitted | **Partially Implemented** | The terminal-state rule itself is coded and unit-tested at the domain layer (`core/domain.py:23`, `REJECTED: set()`; tested `core/tests.py:91-94`), but since rejection (BR-128/FR-043) is Not Implemented, no `LeaveRequest` can ever reach `REJECTED` status in the running system — the rule is correctly encoded but currently unreachable end-to-end |
| BR-130 | No edit route exists for a submitted request | Implemented | `leaverequests/urls.py:7-11`; tested `leaverequests/tests.py:122-129` |
| BR-131 | Terminal statuses (Rejected, Cancelled) permit no further transitions; Approved permits only a transition to Cancelled | Implemented | `core/domain.py:20-25` (`ALLOWED_TRANSITIONS`); tested `core/tests.py:86-94` |

---

## 4. Jira Story Verification

For each Story, the recorded Jira status is stated first (all six show "Open"/"To Do" — see §1.3), followed by the independently verified code status and a line-by-line comparison against the Story's Definition-of-Done in `docs/jira-backlog.md`. Per prompt §4 item 4, every disagreement is reported explicitly rather than reconciled silently.

### Story 1 — Foundation & Access Management (EPMEDUAI-2398)

**Jira status:** Open / To Do. **Verified status: Partially Implemented.**

| DoD item | Result | Evidence |
|---|---|---|
| Login/logout with hashed passwords | Met | §2.1 FR-001/FR-005; `accounts/tests.py:44-52` |
| Role-based access gate and ownership guards | Met | §2.1 FR-004; `core/guards.py`; `core/tests.py:144-180` |
| Four leave types seeded with correct entitlements | Met | §3.1 BR-010–013; `administration/tests.py:14-25` |
| Admin CRUD for employee records, end-to-end | Met | §2.2 FR-010; `administration/admin.py:43-55` |
| Platform verification evidence recorded (transaction mode, PRAGMAs) | Met | `core/tests.py:97-141` (`PlatformVerificationTests`) |
| Group-assignment convention documented | **Not Met** | A repository-wide search for the string "convention" returns zero matches — no such documentation exists anywhere in the repository |

**Disagreement with recorded DoD:** the Story's DoD is not fully satisfied — one of six items ("group-assignment convention documented") has no corresponding artifact anywhere in the codebase. In addition, an undocumented deviation exists between the implemented group names (`EMPLOYEE`, `MANAGER`, `HR`, `SYSADMIN` — `administration/migrations/0002_seed_reference_data.py:10`) and `docs/architecture.md`'s AD-04, which specifies `EMPLOYEE`, `MANAGER`, `HR_ADMIN`, `SYS_ADMIN` (see §5.2). Jira's "Open" status also disagrees with the substantial, tested implementation found in code — the ticket has not been progressed to reflect actual work.

### Story 2 — Leave Rules & Balance Management (EPMEDUAI-2399)

**Jira status:** Open / To Do. **Verified status: Partially Implemented.**

| DoD item | Result | Evidence |
|---|---|---|
| Domain-rule functions unit tested with boundary cases | Met | `core/tests.py:19-78` (calendar span 14/15/16-day boundary, weekend exclusion, endpoint-inclusive overlap, available-balance) |
| `consumed_days <= entitlement_days` enforced by a CHECK constraint | Met | `balances/models.py:20-23`; tested `balances/tests.py:64-72` (`IntegrityError`) |
| Every balance change produces exactly one ledger row, no write outside the single write-path | Met | `balances/services.py:1-5` (module docstring, AD-05); `apply_movement` (`:41-64`) is the sole mutation path used by every caller |
| Employee creation initialises Annual/Sick/Casual only, no Unpaid row | Met | `balances/tests.py:30-36` |
| HR can adjust both entitlement and consumed days, with a mandatory note | **Met in code, not reachable in the UI** | `balances/services.py:85-119`; tested `balances/tests.py:100-125` — but `balances/admin.py:14-21,29-36` blocks all add/change/delete on both balance admin classes with no custom action (GAP-01, §8) |
| Ledger reconciliation invariant (`sum(days_delta, excl. INITIAL) * -1 == consumed_days`) holds | Met | `balances/tests.py:127-140` (`test_reconciliation_sum_of_deltas_matches_consumed_days`) |

**Disagreement with recorded DoD:** the DoD line for HR balance adjustment is checked as satisfied in intent, but the capability it describes has no reachable entry point for the HR Administrator actor — the underlying engine and its tests are complete, but the feature is not operable end-to-end. Jira's "Open" status likewise disagrees with the near-complete, tested state of this Story's code.

### Story 3 — Leave Request Lifecycle (EPMEDUAI-2400)

**Jira status:** Open / To Do. **Verified status: Implemented.**

| DoD item | Result | Evidence |
|---|---|---|
| Requests outside the current leave year are rejected with a named rule | Met | `leaverequests/tests.py:32-41` (`LeaveYearRuleTests`, asserts `rule_id == "C-DR-03"`) |
| Validation surfaces every violated rule, not just the first | Met | `leaverequests/tests.py:44-59` (asserts exactly `{BR-103, BR-115, BR-112}` simultaneously) |
| Submitting a request always results in Pending status | Met | `leaverequests/tests.py:63-65` |
| Cancellation: Pending always cancellable; Approved cancellable only before start date with balance restored; on/after start date blocked | Met | `leaverequests/tests.py:74-116` |
| No edit/resubmit route exists | Met | `leaverequests/tests.py:122-129` (`NoReverseMatch` for `edit`/`update`/`resubmit`) |

**Disagreement with recorded DoD:** none — every DoD item is met and directly evidenced by a passing test. The only disagreement is Jira's "Open" status against a fully implemented and tested Story.

### Story 4 — Approval Workflow (EPMEDUAI-2401)

**Jira status:** Open / To Do. **Verified status: Not Implemented.**

All DoD items are unmet. `approvals/models.py`, `approvals/views.py`, `approvals/admin.py`, and `approvals/tests.py` are unmodified Django `startapp` boilerplate; `approvals/migrations/` contains only `__init__.py` (no `0001_initial.py`, meaning no table has ever been defined); `config/urls.py:4-8` does not include an `approvals` URLconf. No disagreement to report — Jira's "Open" status and the verified code status agree for this Story alone.

### Story 5 — Notifications & Audit Trail (EPMEDUAI-2402)

**Jira status:** Open / To Do. **Verified status: Not Implemented.**

All DoD items are unmet. `notifications/{models,views,admin,tests}.py` and `audit/{models,views,admin,tests}.py` are unmodified boilerplate; neither is wired into `config/urls.py`. One partial exception is noted: `core/guards.py:21-30` (`assert_can_view_activity`, FR-081) implements and tests the authorisation rule this Story's audit half will eventually need, ahead of the feature itself — this is groundwork, not a Story 5 deliverable, and does not change the Story's overall Not Implemented status. No disagreement to report against Jira's "Open" status.

### Story 6 — Reporting & Dashboards (EPMEDUAI-2403)

**Jira status:** Open / To Do. **Verified status: Not Implemented.**

All DoD items are unmet. `reporting/{models,views,admin,tests}.py` is unmodified boilerplate, not wired into `config/urls.py`; no dashboard view exists for any role. Corroborated first-party by `accounts/templates/accounts/home.html:13-14`, which literally renders "Manager approvals — coming in later stories" and "HR balance adjustments and reports — coming in later stories" for the Manager/HR roles. No disagreement to report against Jira's "Open" status.

---

## 5. Architecture Alignment Assessment

### 5.1 Module Decomposition

The nine Django apps specified by `docs/architecture.md` all exist and are registered in `config/settings.py:40-48` (`INSTALLED_APPS`): `core`, `accounts`, `administration`, `balances`, `leaverequests`, `approvals`, `reporting`, `notifications`, `audit`. Structural alignment is therefore Implemented at the module-decomposition level even for the four apps with no functional content — the skeleton matches the plan; the behaviour inside four of the nine does not exist yet.

The dependency rule (architecture.md §4.2: `core` must not import from any other app) holds: `core/domain.py` imports only the standard library (`typing`), and `core/guards.py` imports only `django.core.exceptions`. Neither imports any project app.

### 5.2 Deviation 1 — Group Naming (AD-04)

`docs/architecture.md`'s AD-04 specifies four fixed Django Groups: `EMPLOYEE`, `MANAGER`, `HR_ADMIN`, `SYS_ADMIN`. The implemented system instead seeds and consistently uses `EMPLOYEE`, `MANAGER`, `HR`, `SYSADMIN` (`administration/migrations/0002_seed_reference_data.py:10`; referenced identically in `core/guards.py:28`, `accounts/views.py:14-15`, `core/tests.py:152`). The code is internally consistent — every reference uses the same (deviating) names — but it does not match the architecture document. This is a genuine, unreconciled deviation, not an error in one file. See GAP-09 (§8).

### 5.3 Deviation 2 — Vendored Bootstrap Not Implemented (AD-13)

`docs/architecture.md`'s AD-13 specifies Bootstrap 5 vendored into a `static/` directory. No `static/` directory and no `.css` file of any kind exist anywhere in the repository. `templates/base.html:6-20` instead contains a small hand-rolled inline `<style>` block, with no `<meta name="viewport">` tag and no media queries. This is a second unreconciled architecture deviation. See GAP-10 (§8).

### 5.4 Concurrency and Data-Integrity Decisions — Confirmed as Implemented

- **AD-09** (SQLite `transaction_mode='IMMEDIATE'`, `timeout=10`, WAL/synchronous=NORMAL/foreign_keys=ON via `init_command`): implemented exactly as specified, `config/settings.py:88-96`, and empirically confirmed in effect (not just declared) by `core/tests.py:97-141` — see C-DR-06, §6.
- **AD-05** (single write path for `LeaveBalance` mutation): implemented via `balances/services.py`'s module docstring contract and `apply_movement` as the sole mutator; no other module writes `consumed_days`/`entitlement_days`.
- **AD-10** (`consumed_days <= entitlement_days` CHECK constraint): implemented, `balances/models.py:20-23`, tested `balances/tests.py:64-72`.
- **AD-11** (`core` has zero framework dependencies): confirmed by direct inspection of `core/domain.py` and `core/guards.py` imports.
- **AD-15** (a request must cover at least one working day): implemented, `leaverequests/services.py:57-58`; also enforced as a model `CheckConstraint`, `leaverequests/models.py:46`.

### 5.5 Testing Infrastructure Deviation

`requirements.txt` lists only `asgiref`, `Django`, `sqlparse`, and `tzdata` — `pytest`/`pytest-django` is absent, despite `docs/architecture.md` §9 and `docs/impl-plan.md` §9.1 both specifying pytest-django as the test runner with a `tests/domain/...`-style layout. The actual tests live as Django's conventional per-app `tests.py` (`core/tests.py`, `balances/tests.py`, etc.) and run via Django's built-in test runner (`python manage.py test`), not under a `tests/` directory. This is a real, evidenced deviation from the planned testing infrastructure — though the substance of the tests (boundary cases, invariants, end-to-end admin flows) fulfils the same verification intent for Stories 1–3 that the plan describes. See GAP-12 (§8).

### 5.6 Modules With No Architecture to Assess

`approvals`, `notifications`, `audit`, and `reporting` have no implemented behaviour, so no alignment assessment against their architecture sections is possible beyond noting their absence — this is captured as Not Implemented in §2 rather than as an "architecture deviation," since there is no built structure to compare against the plan.

---

## 6. Design Review Condition Assessment

`docs/design-review.md` records six Major conditions. Each is assessed strictly on code/test evidence, not on any document's claim of closure.

| Condition | Status | Evidence |
|---|---|---|
| **C-DR-01** — Balance initialisation must be triggered explicitly at employee-creation time, not by a signal, so the acting user is attributable | **Closed** | `administration/admin.py:21-23,44-45` (`ExtendedUserAdmin.save_formset`, `EmployeeAdmin.save_model`, both with explicit "C-DR-01" comments); end-to-end tested `administration/tests.py:34-69` (`EmployeeCreationTriggersBalanceInitTests`, POSTs to `/admin/auth/user/add/`, asserts balances and an `INITIAL` movement exist with the correct `acting_user`) |
| **C-DR-02** — HR entitlement adjustments must go through the same governed, noted write path as consumed-day adjustments | **Closed** | `balances/services.py:85-109` (`adjust_entitlement`, explicit "C-DR-02" comment, mandatory note, `select_for_update`+`full_clean` inside `transaction.atomic()`); tested `balances/tests.py:111-125` |
| **C-DR-03** — A request outside the currently configured leave year must be rejected with a specifically identifiable rule, not a generic validation failure | **Closed** | `leaverequests/services.py:62-68` (literal `rule_id="C-DR-03"`); directly tested `leaverequests/tests.py:32-41` (`LeaveYearRuleTests`, asserts the exact `rule_id`) |
| **C-DR-04** — The architecture's IMMEDIATE-transaction-mode decision (AD-09) must be revisited for its global-vs-scoped implications once the approval workflow (with concurrent decision-making) exists | **Not Closed** | No revision to `docs/architecture.md`'s AD-09 text was found, and no approval-workflow code exists for such a revision to apply to — this condition cannot be closed until Story 4 is built |
| **C-DR-05** — A documented group-assignment convention must exist, and the group model must be consistent with the architecture baseline | **Partially Closed / Deviating** | The four groups are seeded (`administration/migrations/0002_seed_reference_data.py:10`) and used consistently and correctly throughout the code (`core/guards.py`, `accounts/views.py`), and this usage is tested (`administration/tests.py:27-31`). However: (a) the group names deviate from `docs/architecture.md` AD-04 (§5.2), and (b) no "group-assignment convention" documentation exists anywhere in the repository (zero matches for the string "convention") — the specific deliverable this condition calls for was never produced |
| **C-DR-06** — Empirical evidence must confirm the configured SQLite concurrency settings actually take effect at runtime, and that this evidence is exercised by an approval-workflow race test | **Partially Closed** | The verification half is closed: `core/tests.py:97-141` (`PlatformVerificationTests`, a `TransactionTestCase`) directly confirms `connection.transaction_mode == "IMMEDIATE"`, that entering `transaction.atomic()` issues a literal `BEGIN IMMEDIATE` (via `CaptureQueriesContext`), and that all three `init_command` PRAGMAs are in effect, with an explicit, honest test-runner caveat documented in the test's own docstring. The second half — this evidence being consumed and re-asserted by an approval-workflow race test — cannot exist, because no approval workflow exists (`approvals/tests.py` is stock boilerplate) |

**Summary:** 3 of 6 conditions (C-DR-01, C-DR-02, C-DR-03) are cleanly closed with direct evidence. 1 (C-DR-04) is not closed and cannot be until Story 4 exists. 2 (C-DR-05, C-DR-06) are each closed on one half of their requirement and open on the other.

---

## 7. Implemented Functionality Summary

The following is substantially built, tested, and operable end-to-end through the actual UI/admin surface (not merely present as unit-tested logic):

- **Authentication & access control** — login/logout via Django's built-in auth views, role-gated view access (`role_required`), object-level ownership/manager/HR-visibility guards, all covered by passing tests.
- **Reference data** — four leave types and four role groups seeded via migration, a single configurable "current leave year" setting.
- **Employee lifecycle** — Employee records created/managed via Django Admin, with a self-management-prevention constraint, and automatic leave-balance initialisation (Annual/Sick/Casual only) triggered at creation time with correct actor attribution.
- **Balance engine** — a single, transaction-safe, row-locked write path (`apply_movement`) underlying consumption, restoration, and HR adjustment, with a database-level CHECK constraint preventing over-consumption and a full movement ledger whose reconciliation invariant is directly tested. (The HR-adjustment half of this engine has no UI entry point — see GAP-01.)
- **Leave request lifecycle** — submission with full multi-violation validation (calendar-day cap, working-day floor, leave-year match with a named rule for the C-DR-03 case, overlap detection, balance sufficiency), always-Pending creation, list view, and a cancellation flow (Pending always; Approved only pre-start-date with balance restoration) — with no edit/resubmit path, by design and by test.
- **Platform-level integrity** — the SQLite `IMMEDIATE`-transaction-mode and PRAGMA configuration is empirically confirmed to be in effect at runtime, not merely declared in settings.

This corresponds to Stories 1–3 of the six-Story backlog. All 64 automated tests covering this functionality pass.

Not built at all: manager approval/rejection, any notification, the audit/activity-log trail, all dashboards, and all reporting (Stories 4–6, plus the FR-035 employee balance view and the FR-081 audit-view half within Story 5's scope).

---

## 8. Remaining Backlog

Every Not Implemented or Partially Implemented item from §2–§6 is captured below as a gap, per the §6.4 gap schema.

| Gap ID | Title | Related IDs | Description | Evidence | Recommended Action |
|---|---|---|---|---|---|
| GAP-01 | HR balance adjustment has no UI entry point | FR-024, BR-015, Story 2 | `adjust_balance`/`adjust_entitlement`/`adjust_consumed` are implemented, transaction-safe, and unit-tested, but `balances/admin.py` blocks all add/change/delete with no custom action — only direct Python/shell access can invoke this capability | `balances/admin.py:14-21,29-36`; `balances/services.py:85-119`; `balances/tests.py:100-125` | Add a custom Django Admin action (or a dedicated HR-only view) that calls `adjust_balance` with a mandatory note field |
| GAP-02 | Activity-view guard exists with nothing to guard | FR-081, Story 5 | `assert_can_view_activity` correctly implements and tests the authorisation rule, but no `ActivityLog` model or activity-history view exists for it to protect | `core/guards.py:21-30`; `core/tests.py:169-180`; `audit/models.py` (empty) | Build the `audit` app's `ActivityLog` model and view, wiring this guard in at the view layer |
| GAP-03 | Approval workflow entirely absent | FR-026, FR-040–048, BR-113, BR-122, BR-128, BR-129 (partial), C-DR-04, C-DR-06 (partial), Story 4 | No models, views, URLs, or tests exist beyond Django's `startapp` boilerplate; no manager-facing queue, decision, or race-safety logic exists | `approvals/{models,views,admin,tests}.py`; `approvals/migrations/` (only `__init__.py`); `config/urls.py:4-8` (not wired) | Build Story 4 in full: manager queue view, approve/reject actions calling `balance_services.consume`, decision metadata write, `assert_is_direct_manager` enforcement, and a concurrent-approval race test that exercises C-DR-06 |
| GAP-04 | Notifications entirely absent | FR-050–052, Story 5 (notification half) | No notification model, generation, or in-app view exists | `notifications/{models,views,admin,tests}.py` (stock boilerplate) | Build notification model + generation hooks at submit/approve/reject/cancel time, plus an in-app view |
| GAP-05 | Audit trail entirely absent | FR-080, NFR-004, Story 5 (audit half) | No system-wide `ActivityLog` exists; only balance-mutation history exists via `LeaveBalanceMovement`, which is narrower in scope | `audit/{models,views,admin,tests}.py` (stock boilerplate) | Build the `ActivityLog` model and a write hook on key actions (submit, decide, cancel, adjust) |
| GAP-06 | No dashboards for any role | FR-060–062, Story 6 (dashboard half) | No employee/manager/HR dashboard view exists | `accounts/templates/accounts/home.html:13-14` ("coming in later stories") | Build role-specific dashboard views once their underlying data (balances, approvals, audit) exist |
| GAP-07 | Reporting entirely absent | FR-070–074, Story 6 (reporting half) | No report generation, filtering, or on-screen rendering of any kind exists | `reporting/{models,views,admin,tests}.py` (stock boilerplate) | Build report views once approval/audit data exists to report on |
| GAP-08 | Employee balance view never built | FR-035 | `balance_summary()` is defined but never called by any view or template | `balances/queries.py:11-16` (confirmed unused by repository-wide search) | Add a view/template rendering `balance_summary()` for the logged-in employee, and link it from `home.html` |
| GAP-09 | Group naming deviates from architecture; convention undocumented | AD-04, C-DR-05, Story 1 DoD | Code uses `HR`/`SYSADMIN`; architecture specifies `HR_ADMIN`/`SYS_ADMIN`; no "group-assignment convention" document exists anywhere | `administration/migrations/0002_seed_reference_data.py:10` vs. `docs/architecture.md` AD-04; zero matches for "convention" repository-wide | Either update `docs/architecture.md` AD-04 to match the implemented names, or rename the groups to match AD-04; author the missing convention document either way |
| GAP-10 | No responsive framework or viewport meta tag | AD-13, NFR-006 | No `static/`/`.css` assets exist anywhere; `templates/base.html` has no viewport meta tag or media queries | `templates/base.html:1-42`; absence of any `static/` directory | Either vendor Bootstrap 5 per AD-13, or formally revise AD-13 and add a lightweight responsive stylesheet with a viewport meta tag |
| GAP-11 | Dashboard/report performance budget unassessable | NFR-001 | No dashboards or reports exist to measure load time against | §2.10 | Revisit once GAP-06/GAP-07 are built |
| GAP-12 | Planned pytest-django test runner not adopted | architecture.md §9, impl-plan.md §9.1 | Tests run via Django's built-in runner in per-app `tests.py`, not pytest-django under `tests/` | `requirements.txt` (no pytest/pytest-django); actual test file locations | Either adopt pytest-django to match the plan, or formally revise the architecture/impl-plan testing sections to describe the runner actually in use |
| GAP-13 | C-DR-04 cannot be closed | C-DR-04 | The IMMEDIATE-transaction-mode global-vs-scoped revisit depends on the approval workflow (concurrent decisions) existing | §6 | Resolve as part of building Story 4 (GAP-03) |

---

## 9. Risks and Limitations

- **Scope of this verification.** This report is based on static code, migration, and test inspection plus one full automated test-suite run. No manual or interactive UI testing was performed (per agent scope) — NFR-005 (cross-browser behaviour) and any visual/UX quality of the existing pages remain unassessed.
- **"Not Verifiable" is not "confirmed absent."** Six BR/NFR items (BR-016, BR-017, BR-018, BR-114, BR-123, NFR-005) are marked Not Verifiable because the absence of code is consistent with, but does not prove, the rule being deliberately inactive by design. A future review with product/business input would be needed to confirm intent for each.
- **Dead-code / unreachable-capability risk.** GAP-01 (HR balance adjustment) and GAP-02 (activity-view guard) represent correct, tested logic with no way to reach it from the shipped UI. If left unaddressed, this code risks silent drift from its own tests as the surrounding system evolves without ever being exercised in production.
- **Architecture-document staleness risk.** Two confirmed deviations (GAP-09 group naming, GAP-10 responsive UI) mean `docs/architecture.md` no longer accurately describes the running system in these respects. Any future work planned directly from the architecture document risks being planned against a naming scheme or UI approach that was not actually built.
- **Jira status does not reflect reality.** All six Story tickets show "Open"/"To Do" regardless of actual build state (§1.3). Any stakeholder relying on Jira alone would incorrectly believe no work has started, when in fact three Stories are substantially complete and tested. This creates a project-visibility risk independent of the code itself.
- **Concurrency evidence is platform-level only.** C-DR-06's empirical evidence (`core/tests.py:97-141`) confirms the SQLite transaction configuration is in effect in isolation; it has not been, and cannot yet be, exercised under real concurrent approval contention, because that feature does not exist. The platform-level guarantee is real, but the feature-level guarantee it is meant to support is unproven.
- **Testing-infrastructure divergence.** The planned pytest-django runner (GAP-12) was never adopted; the actual Django-runner tests are substantively equivalent in the cases inspected, but this was not verified for every possible test category the plan anticipated (e.g., no `tests/` directory structure exists to check for missing planned test files that were never written under any runner).

---

## 10. Final Verification Verdict

### 10.1 Status Tally

| Category | Implemented | Partially Implemented | Not Implemented | Not Verifiable | Total |
|---|---|---|---|---|---|
| Functional Requirements (FR) | 22 | 2 | 23 | 0 | 47 |
| Non-Functional Requirements (NFR) | 1 | 1 | 3 | 1 | 6 |
| Business Rules (BR) | 21 | 3 | 3 | 5 | 32 |
| **Requirements + Rules subtotal** | **44** | **6** | **29** | **6** | **85** |
| Jira Stories | 1 (Story 3) | 2 (Stories 1, 2) | 3 (Stories 4, 5, 6) | 0 | 6 |
| Design Review Conditions (C-DR-nn) | 3 (01, 02, 03) | 2 (05, 06) | 1 (04) | 0 | 6 |

Of the 85 FR/NFR/BR items, 51.8% are Implemented, 7.1% Partially Implemented, 34.1% Not Implemented, and 7.1% Not Verifiable. Half of the six Stories (4, 5, 6) have no implementation at all, and both remaining "done" Stories (1, 2) carry an unresolved gap each.

### 10.2 Verdict

**VERIFIED PARTIAL**

The system is not fully implemented against its planned scope, and the gap is neither trivial nor total: a substantial, internally consistent, and thoroughly tested core (Stories 1–3, corresponding to authentication/access, reference data, balance management, and the leave request lifecycle) is genuinely built and operating correctly — evidenced by 64/64 passing tests and direct code citations for every claim in §2–§6. Against that, an equally substantial portion of the planned system (Stories 4–6: approval workflow, notifications, audit trail, dashboards, reporting) has no implementation whatsoever, and two of the "done" Stories each carry a specific, evidenced gap (GAP-01, GAP-02) rather than being cleanly complete. Per §6.6, this arithmetic — a majority-but-not-total Implemented count, a nonzero Partially Implemented count, and a large, non-negligible Not Implemented count concentrated in whole missing Stories — does not permit either a full **Verified** or a **Not Verified** verdict; **Verified Partial** is the correct classification.

**Explicit list of every Not Implemented or Partially Implemented item**, as required for this verdict:

- **FR, Partially Implemented:** FR-024, FR-081
- **FR, Not Implemented:** FR-026, FR-035, FR-040, FR-041, FR-042, FR-043, FR-044, FR-045, FR-046, FR-047, FR-048, FR-050, FR-051, FR-052, FR-060, FR-061, FR-062, FR-070, FR-071, FR-072, FR-073, FR-074, FR-080
- **NFR, Partially Implemented:** NFR-002
- **NFR, Not Implemented:** NFR-001, NFR-004, NFR-006
- **NFR, Not Verifiable:** NFR-005
- **BR, Partially Implemented:** BR-014, BR-015, BR-129
- **BR, Not Implemented:** BR-113, BR-122, BR-128
- **BR, Not Verifiable:** BR-016, BR-017, BR-018, BR-114, BR-123
- **Stories, Partially Implemented:** Story 1 (Foundation & Access Management), Story 2 (Leave Rules & Balance Management)
- **Stories, Not Implemented:** Story 4 (Approval Workflow), Story 5 (Notifications & Audit Trail), Story 6 (Reporting & Dashboards)
- **Design Review Conditions, Not Closed:** C-DR-04
- **Design Review Conditions, Partially Closed:** C-DR-05, C-DR-06

No status above was softened to present a more complete-looking result; each is backed by the specific citation given in §2–§6.
