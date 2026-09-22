# Design Review — Employee Leave Management System

| Field | Value |
|---|---|
| Review of | `architecture.md` v1.0 |
| Reviewed against | `requirements.md` v3.0 (Baselined) |
| Governance | `agents/design-review-agent.md` v1.0 |
| Reviewer role | Senior Solution Architect and Design Reviewer |
| Review date | 22 September 2026 |
| Document version | 1.0 |
| **Approval status** | **Approved with Conditions** — 0 Blockers, 6 Majors, 9 Minors, 5 Observations |

---

## 1. Review Overview

### 1.1 Scope

A structured review of the ELMS Version 1 architecture prior to implementation. All fourteen mandatory review areas (A1–A14) were covered. Every section of `architecture.md` was read; none was skipped.

### 1.2 Method

`requirements.md` was read first and an independent inventory of identifiers built from it, before `architecture.md` was opened. Coverage was then verified by set difference in both directions rather than by reading the architecture's own matrix totals. The architecture's closing compliance appendix was treated as a set of assertions to be tested, not as evidence.

Three verification passes were run mechanically:

| Pass | Result |
|---|---|
| Identifier recount from `requirements.md` | FR 47, BR 32, NFR 6, A 8, C 5 |
| Set difference, requirements ↔ architecture §11 | Empty in both directions, for both FR and BR |
| Module cross-check, §11 citations ↔ §5 declarations | All 9 cited modules declared; no phantom components |

### 1.3 Headline verdict

The design is **sound in its fundamentals and approved to proceed under conditions**. The layering choice, the isolation of business rules into a dependency-free domain layer, and the decision to delegate the entire Administration module to Django Admin are all correct and well-reasoned for a single-developer MVP. Requirement coverage is genuinely complete — the claim survived independent recount, which is not a given.

Six Major findings prevent unconditional approval. They cluster in one place: **the boundary between Django Admin and the service layer, and the semantics of HR balance adjustment.** The architecture establishes a disciplined single-write-path for balances and then delegates employee creation — the event that must trigger balance creation — to Django Admin, which bypasses that path. The mechanism is never specified. Separately, HR's only adjustment lever writes to `consumed_days`, which makes the one adjustment BR-015 explicitly anticipates record data that misrepresents what happened.

Neither is a design error so much as an unfinished seam. Both are cheap to close and must be closed before implementation reaches those epics.

No finding rises to Blocker. The severities were assigned on consequence and were not adjusted to reach a more comfortable status.

---

## 2. Architecture Summary

*The reviewer's own restatement, written to demonstrate the design was understood.*

ELMS is a **layered Django monolith on SQLite**, serving server-rendered Bootstrap pages. It is deliberately un-clever, and that is its principal virtue.

The structure has four layers with inward-pointing dependencies. A **presentation layer** of Django views, forms, and templates; an **application layer** of service functions that own transactions and authorisation; a **domain layer** of pure Python functions that import nothing from Django; and a **data layer** of ORM models. The domain layer's purity is the load-bearing constraint of the whole design — it is what makes the four rules most likely to be implemented wrongly (working-day counting, calendar-span capping, overlap detection, balance arithmetic) testable exhaustively without a database, and it is mechanically verifiable by grepping for the string `django`.

Code is organised as seven functional Django apps — authentication, administration, balances, requests, approvals, reporting, notifications — plus two cross-cutting apps for the domain rules and the request audit trail.

**Reference-data administration is delegated wholesale to Django Admin.** Users, roles, employees, the manager mapping, leave types, and settings are all maintained through the generic admin interface rather than bespoke screens. Roles are Django Groups. Authentication and password hashing are `django.contrib.auth` untouched. This is where the timeline saving comes from, and it is the single highest-leverage decision in the document.

The data model is eight tables. `Employee` carries a self-referencing manager foreign key. `LeaveBalance` holds a snapshotted entitlement and a mutable consumed count, with a database `CHECK` constraint bounding the latter. `LeaveRequest` stores its computed day counts immutably at submission, so a later change to the calculator cannot retroactively alter a decided request. Two append-only tables provide the audit trail: `LeaveBalanceMovement` for every balance change with before and after values, and `ActivityLog` for request lifecycle actions. Balance is a **stored total backed by a ledger** — redundant by design, for O(1) reads on a 6,000-row report, with a reconciliation test as the guard.

The approval path is the safety-critical transaction. Because pending requests do not reserve balance, two individually-affordable approvals can overdraw. SQLite offers no row lock, so the design serialises writes at the database by configuring `BEGIN IMMEDIATE` transactions, wrapping the status change, the balance movement, the audit entry, and the notification into one atomic unit, with a `CHECK` constraint as the last line of defence.

Authorisation is two-tier: Django group membership gates which screens a user can reach, and object-level guards in the service layer decide whether *this* user may act on *this* row. Manager authority derives from the reporting hierarchy rather than from group membership, so the two cannot contradict each other on an actual decision.

---

## 3. Requirement Coverage Assessment

### 3.1 Independent recount

| Identifier class | Claimed by architecture | Verified by this review | Verdict |
|---|---|---|---|
| Functional requirements | 47 | **47** | ✅ Match |
| Business rules | 32 | **32** | ✅ Match |
| Non-functional requirements | 6 | **6** | ✅ Match |
| Requirements assumptions | 8 | **8** | ✅ Match |
| Requirements constraints | 5 | **5** | ✅ Match |
| Open items | 1 | **1** | ✅ Match |

### 3.2 Forward traceability

Every one of the 47 FR identifiers and 32 BR identifiers in `requirements.md` appears in `architecture.md` §11, mapped to a named component, a layer, and a Verification Method. **Set difference is empty.**

Each cited component was checked against the §5 decomposition. All nine — `core`, `accounts`, `administration`, `balances`, `leaverequests`, `approvals`, `reporting`, `notifications`, `audit` — are declared with a stated responsibility and public interface. **No requirement is mapped to a component that does not exist.**

### 3.3 Reverse traceability

Every module in §5 traces to at least one requirement. The two cross-cutting modules were checked specifically, since they are the likeliest place for architecture-for-its-own-sake: `core` is justified by BR-100 to BR-115 plus FR-031, FR-048, FR-081; `audit` by FR-025, FR-080, FR-081 and NFR-004. **Neither is architectural preference.** No unaccounted component was found.

### 3.4 Identifier integrity

| Check | Result |
|---|---|
| Fabricated identifiers (in architecture, not in requirements) | None |
| Retired identifiers resurrected as live requirements | None — FR-022, A-08, O-01, O-02 appear only in the note stating they are retired |
| Requirement IDs altered or renumbered | None |
| Verification Method present for every FR and BR | Yes |

One incidental namespace issue was found during this check and is recorded as **DR-20**.

### 3.5 Verification Method distribution

| Method | FR | BR | Comment |
|---|---|---|---|
| Unit test | 1 | 17 | Correctly concentrated on the business rules |
| Integration test | 37 | 10 | |
| Manual check | 9 | 5 | All are Django Admin screens or confirmations that something does *not* exist — appropriate |

The distribution is sensible. The rules carrying real algorithmic risk are unit-tested; the manual checks are confined to generic admin CRUD and negative confirmations, neither of which rewards automation at this scale.

### 3.6 Coverage verdict

**Coverage is complete and independently confirmed.** This is the strongest part of the document. A-14's requirement — that implementation planning can proceed without re-reading `requirements.md` for coverage — is satisfied.

---

## 4. Strengths

Specific, evidenced, and material. A design with no real strengths would not merit conditional approval.

| # | Strength | Evidence | Why it matters |
|---|---|---|---|
| S-01 | **The domain layer's enforced purity** | §4.2, AD-11; verifiable by grepping `core/domain/` for `django` | The four calculations most likely to be wrong are testable without a database, an HTTP request, or a fixture. This converts the highest-risk part of the system into the cheapest part to test. It is also mechanically auditable, which most "keep business logic separate" claims are not. |
| S-02 | **Django Admin for the entire Administration module** | AD-12, §5.3 | Removes six requirements' worth of CRUD screens from the build. Under a single-developer timeline (C-02, C-03) this is the highest-leverage decision available, and the document takes it without hedging. |
| S-03 | **Defence in depth on the balance invariant** | AD-10, §6.4, §7.3 | BR-110 is enforced at three levels: service validation, transaction serialisation, and a database `CHECK`. Even a logic defect cannot persist an overdrawn balance — the transaction fails instead. Few MVP designs bother with the third layer. |
| S-04 | **Immutable day counts on the request** | §6.5, DA-04 | `calendar_days` and `working_days` are computed once and stored. A later fix to the calculator cannot retroactively change an already-decided request. This is a subtle correctness property that is easy to miss and expensive to retrofit. |
| S-05 | **Manager authority derived from the hierarchy, not group membership** | AD-17, §8.1 | Makes it structurally impossible for the `MANAGER` group and the reporting structure to disagree on any actual decision. The obvious alternative — group membership as authority — has two failure modes this design simply does not have. |
| S-06 | **Honest, specific risk register** | §12, RK-01 to RK-10 | Risks are real, mitigations are concrete, and two are explicitly *accepted* with reasoning (RK-04 SQLite contention, RK-06 admin polish) rather than papered over. RK-01 even names the first feature to cut if the schedule slips. |
| S-07 | **Ambiguities escalated rather than buried** | §14 OQ-01 to OQ-07, AD-07, AD-08 | Where `requirements.md` is genuinely silent — overlap endpoint inclusivity, the BR-103 measurement basis — the architecture decides, states the decision, and flags it with a cost-to-change estimate. It does not pretend the requirement was clear. |
| S-08 | **`requires_balance` as data rather than a name comparison** | AD-14, §6.3 | Unpaid Leave is the only balance-free type. Driving that from a boolean column keeps every balance code path uniform and free of `if code == "UNPAID"` branches. Small decision, disproportionate effect on maintainability. |
| S-09 | **Risk-first build sequence** | §15.3 | The pure rules engine is built first because it has zero dependencies and the highest correctness risk; reporting is last because it degrades gracefully. The sequence is justified per step rather than simply listed. |
| S-10 | **Self-identification of a governance defect** | §14 OQ-07 | The architecture noticed that its own governing document miscounts the business rules (34 claimed, 32 actual) and designed against the 32 that exist. Confirmed correct by this review's recount. |

---

## 5. Risks

Findings of type Risk. Severity is assigned on consequence.

### DR-04 — `transaction_mode="IMMEDIATE"` is global, not scoped to the approval path

| Field | Value |
|---|---|
| **Severity** | **Major** |
| Type | Risk |
| Area | A2, A8 |
| Traces to | §3 (database configuration), AD-09, RK-04, §7.1 |
| Requirement | FR-045, BR-113, NFR-001 |

**Statement.** `transaction_mode="IMMEDIATE"` is set in `DATABASES["default"]["OPTIONS"]`, which applies it to *every* transaction in the application, not only to the approval transaction it was chosen to protect.

**Impact.** Every write — request submission, cancellation, notification insert, balance adjustment, session write — acquires SQLite's exclusive write lock at `BEGIN` and holds it until commit. The design presents this as a targeted mechanism for the FR-045 race (§7.1, AD-09) when it is in fact a system-wide serialisation policy. Two consequences follow. First, RK-04 rates the likelihood of write contention as *Low* on the reasoning that "write volume is genuinely low"; that reasoning was formed before this global scope was accounted for, and the rating may therefore be optimistic. Second, §7.1 places the notification insert inside the approval transaction (see DR-13), which lengthens the window during which the global write lock is held.

**Recommendation.** Either state explicitly that `IMMEDIATE` is a global policy and re-assess RK-04's likelihood in that light, or scope the `IMMEDIATE` behaviour to the approval transaction alone and leave the global default deferred. The Architecture Agent must choose; both are defensible, but the document must not describe a global setting as a local mechanism.

**Condition for approval.** AD-09's scope is stated accurately and RK-04 is re-rated or explicitly reaffirmed against the corrected scope.

---

### DR-03 — No validation that a request's leave year matches the year for which balances exist

| Field | Value |
|---|---|
| **Severity** | **Major** |
| Type | Risk |
| Area | A2, A5 |
| Traces to | §6.5, §7.2, DA-02, AD-15 |
| Requirement | BR-016, BR-019, FR-020, FR-032 |

**Statement.** `same_leave_year(start, end)` verifies only that a request's start and end dates fall in the same calendar year. Nothing verifies that this year is the year for which the employee actually has `LeaveBalance` rows.

**Impact.** `LeaveBalance` is keyed on `(employee, leave_type, leave_year)` and rows are created only for the year current when the employee record was created (FR-021). BR-019 confines Version 1 to a single leave year, and DA-02 stores the current leave year as a `SystemSetting` — but no rule connects the request to it. An employee submitting a request with dates in the following year passes `same_leave_year`, then reaches a balance lookup that finds no row. The behaviour at that point is undefined: depending on implementation it is an unhandled exception, a silent pass with no deduction, or a spurious "insufficient balance" message. None of these is acceptable, and the first is reachable through ordinary use — a December submission for January leave is a completely normal action.

**Recommendation.** Add a submission-time rule requiring the request's derived `leave_year` to equal the configured current leave year, with a clear rejection message. This is enforcement of BR-019, not new scope.

**Condition for approval.** The rule is added to `validate_submission` and mapped in the §8.4 enforcement table before Epic E5 is implemented.

---

### DR-06 — Platform behaviours asserted without evidence

| Field | Value |
|---|---|
| **Severity** | **Major** |
| Type | Risk |
| Area | A3, A9 |
| Traces to | §3 (illustrative configuration), §6.11, AD-09 |
| Requirement | FR-045, BR-113 |

**Statement.** Two platform behaviours the design depends on are stated as fact without verification, and one of them appears to be wrong.

**Impact.** Two distinct issues:

1. **Multi-statement `init_command`.** The configuration passes three PRAGMAs in one semicolon-separated string. SQLite's `execute()` runs a single statement; whether Django's SQLite backend splits or scripts this input determines whether the second and third PRAGMAs run at all. If only the first executes, `synchronous` and `foreign_keys` are silently not applied — a failure with no error message.
2. **`PRAGMA foreign_keys=ON`.** §6.11 states that "SQLite does not enforce foreign keys by default" and implies the design must set it. Django's SQLite backend has enabled foreign key constraints on every new connection for many releases. If that is so, the PRAGMA is redundant and the stated rationale is incorrect — which matters because an incorrect rationale in a reviewed document propagates.

AD-09's correctness depends on `transaction_mode` behaving as described. That specific option is the newest of the three and the one the whole FR-045 mitigation rests on.

**Recommendation.** Verify all three behaviours against the pinned Django and SQLite versions before Epic E1 closes, and record the evidence. Where the behaviour differs, correct the mechanism and AD-09's rationale. If multi-statement `init_command` is not supported, split the PRAGMAs into whatever form the backend does support.

**Condition for approval.** Verification is completed during Epic E1 and the configuration is corrected if any assertion fails. A design whose central safety mechanism rests on an unverified platform option cannot be accepted on trust.

---

### DR-13 — Notification write inside the approval transaction

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Risk |
| Area | A2, A7 |
| Traces to | §7.1 (sequence diagram), §5.8 |
| Requirement | FR-051, FR-045 |

**Statement.** The notification insert is placed inside the approval transaction, alongside the status change, balance movement, and audit entry.

**Impact.** Two effects, both modest. A failure inserting a notification — a non-critical side effect — rolls back an otherwise valid approval. And given DR-04's global write lock, every additional statement inside the transaction extends the period during which all other writes are blocked. Neither is severe at this scale, but the coupling is gratuitous: FR-051 requires that the employee be notified, not that the notification be atomic with the decision.

**Recommendation.** State whether the notification is intentionally inside the transaction. If atomicity is wanted, say why; if not, move it after commit. Either is fine; the silence is what should be fixed.

---

### DR-14 — NFR-001 verified by manual timing

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Risk |
| Area | A6, A8 |
| Traces to | §11.3 |
| Requirement | NFR-001 |

**Statement.** NFR-001's 3-second page-load target is verified by "integration test (query-count assertions) + manual timing".

**Impact.** Query-count assertions catch N+1 regressions, which is the right instinct and the likeliest cause of failure here. But nothing asserts the 3-second threshold itself, so a genuine performance regression on the 6,000-row balance report would be caught only if someone happened to notice. For a capstone this is acceptable; it should be a stated acceptance, not an implicit one.

**Recommendation.** Either add a timing assertion on the FR-071 report against a seeded 2,000-employee dataset, or state explicitly that NFR-001 is verified by observation and accepted as such.

---

### DR-15 — No notification when an employee cancels a pending request

| Field | Value |
|---|---|
| **Severity** | Observation |
| Type | Risk |
| Area | A10 |
| Traces to | §5.8, §7.1 |
| Requirement | FR-050, FR-051 |

**Statement.** FR-050 and FR-051 cover notification on submission and on decision. Cancellation generates an `ActivityLog` entry (FR-080) but no notification.

**Impact.** A request silently disappears from a manager's pending queue. The manager is never told. This is a genuine usability gap.

**Recommendation.** **None — and deliberately so.** `requirements.md` does not require it, and recommending it would breach RC-03 by adding product scope in a design review. Recorded here so the gap is a known, accepted characteristic of Version 1 rather than an oversight discovered in testing. The correct route is a requirements change, not a design change.

---

### DR-16 — Deactivating an employee with open requests is undefined

| Field | Value |
|---|---|
| **Severity** | Observation |
| Type | Risk |
| Area | A5 |
| Traces to | §6.2 (`Employee.is_active`) |
| Requirement | FR-002, FR-010 |

**Statement.** `Employee.is_active` and user deactivation (FR-002) exist, but nothing defines what happens to that employee's Pending or Approved requests, or to a manager's direct reports when the manager is deactivated.

**Impact.** Undefined behaviour in an edge case that `requirements.md` does not address either. A deactivated manager could leave requests with no reachable approver.

**Recommendation.** None required for Version 1 — it is genuinely outside the requirements. Flagged so it is not mistaken for a design omission.

---

## 6. Gaps and Concerns

### DR-01 — Balance initialisation mechanism undefined; Django Admin bypasses the service layer

| Field | Value |
|---|---|
| **Severity** | **Major** |
| Type | Gap |
| Area | A2, A5, A7 |
| Traces to | §5.3, §5.4, §4.2, AD-12, DA-09 |
| Requirement | FR-021 |

**Statement.** FR-021 requires balances to be established when an employee record is created. `balances.services.initialise_balances(employee, leave_year)` exists, and §5.3 states that `administration` "depends on `balances` to trigger initial balance creation on employee creation" — but the triggering mechanism is never specified, and employee creation happens in Django Admin, which writes models directly and never calls the service layer.

**Impact.** This is the sharpest seam in the document. AD-12 delegates employee creation to Django Admin. §4.2 grants Admin a sanctioned exception to the layering rule on the grounds that it "performs reference-data maintenance only and touches none of the balance or request-lifecycle logic" — but employee creation *does* touch balance logic, because FR-021 hangs off it. DA-09 mitigates the Admin exception by registering request and balance tables read-only, which does not help here: `EmployeeAdmin` is writable by necessity, and it is the writable one that must trigger a balance side effect.

As written, an employee created through Django Admin gets no leave balances, and FR-021 is unmet. The obvious fix — a `post_save` signal on `Employee` — works, but it reintroduces a Data→Application dependency that §4.2's dependency rule forbids, so it cannot simply be assumed; the architecture must decide and record it.

**Recommendation.** Specify the mechanism explicitly and reconcile it with §4.2. A `post_save` signal, an overridden `EmployeeAdmin.save_model` calling the service, or a stated narrow exception to the dependency rule are all viable. The choice needs an `AD-nn` entry, because it is a genuine architectural decision at a layer boundary, and §4.2's claim that the Admin exception is safe needs amending.

**Condition for approval.** The mechanism is specified, recorded as a decision, and §4.2's safety claim corrected before Epic E4 is implemented.

---

### DR-02 — HR adjustment can only write `consumed_days`, which misrepresents pro-rating

| Field | Value |
|---|---|
| **Severity** | **Major** |
| Type | Gap |
| Area | A2, A5, A9 |
| Traces to | §6.4, §7.3, DA-03, DA-07, AD-10 |
| Requirement | FR-024, FR-025, FR-071, BR-015 |

**Statement.** `entitlement_days` is snapshotted at creation and has no stated adjustment path (DA-03). HR's only lever is the intended new **consumed** value (DA-07). BR-015 explicitly anticipates the case this cannot serve.

**Impact.** BR-015 states that employees joining mid-year receive the full standard entitlement and that "the HR Administrator may adjust the balance manually where required" — the clear intent being to reduce a mid-year joiner's effective entitlement. With only `consumed_days` writable, HR must record a joiner who has taken no leave as having consumed 10 days in order to show 10 days available.

That corrupts three things at once. FR-025's audit trail records a `CONSUME`-equivalent movement for leave never taken. FR-071's balance report shows entitlement 20, consumed 10 — which any reader will interpret as ten days used. And the semantic meaning of `consumed_days`, which the entire ledger in §6.6 is built to explain, becomes unreliable.

The AD-10 `CHECK (consumed_days <= entitlement_days)` constraint compounds it: HR cannot record a legitimate correction where an employee was granted more leave than their entitlement and it must now be recognised. The constraint is right for the approval path and wrong as an absolute bound on HR correction.

**Recommendation.** Permit HR to adjust `entitlement_days` as well as `consumed_days`, with both changes captured as distinct `LeaveBalanceMovement` types carrying before and after values. Then reconsider whether AD-10's constraint should bound HR adjustment, or only the approval path.

**Condition for approval.** FR-024's adjustment semantics are extended to cover entitlement, and AD-10's scope is re-examined, before Epic E4 is implemented.

---

### DR-05 — Group-assignment convention for Manager users is unstated

| Field | Value |
|---|---|
| **Severity** | **Major** |
| Type | Gap |
| Area | A4, A7 |
| Traces to | §8.1, AD-04, AD-17 |
| Requirement | FR-003, R-02, A-06 |

**Statement.** §8.1 states that leave submission requires `EMPLOYEE` group membership plus an `Employee` profile, and that HR and System Administrator accounts are provisioned without `EMPLOYEE` membership. It never states which groups a Manager holds.

**Impact.** R-02 gives Manager "all Employee capabilities", and A-06 confirms a manager submits leave as an employee, routed to their own manager. If a Manager user is provisioned into the `MANAGER` group alone, the §8.1 rule denies them leave submission, and R-02 and A-06 are both unmet. The design is almost certainly intended to give managers both groups, but a provisioning convention that determines whether a requirement is satisfied cannot be left implicit — particularly when the requirement is satisfied only by a convention no document states.

**Impact is compounded** by the fact that group assignment happens by hand in Django Admin (FR-003, AD-12). There is no code path to get it wrong consistently; there is only an administrator following an unwritten rule.

**Recommendation.** State the group-assignment convention explicitly: Manager users hold both `EMPLOYEE` and `MANAGER`; HR and System Administrator users hold neither `EMPLOYEE` nor `MANAGER`. Add it to §8.1 and note it in the E1 or E3 story seeds so it is captured as a setup task rather than tribal knowledge.

**Condition for approval.** The convention is documented in §8.1 before Epic E1 is implemented.

---

### DR-07 — Cost-to-change for AD-15 is understated

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Concern |
| Area | A9, A11 |
| Traces to | §14 OQ-03, §6.5, §6.11, AD-15 |
| Requirement | BR-101, BR-102 |

**Statement.** §14 estimates the cost of reversing OQ-03 (rejecting zero-working-day requests) as "One guard". But the rule is also enforced by `CHECK (working_days >= 1)` on `LeaveRequest`, and §6.11 notes that Django rebuilds SQLite tables to alter constraints.

**Impact.** Reversing the decision requires a guard change, a constraint change, a table rebuild, and a migration — against a database that by then holds demonstration data. The §14 estimate is the one a reader relies on when deciding whether to revisit the question, and it is wrong by a meaningful factor.

**Recommendation.** Correct OQ-03's cost estimate to reflect the constraint and migration, or move the zero-day rule to the service layer only and leave the constraint out of the initial migration.

---

### DR-08 — FR-031's preview mechanism is left undecided

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Gap |
| Area | A3, A14 |
| Traces to | §3 (JavaScript row), §11.1 FR-031 |
| Requirement | FR-031 |

**Statement.** The stack table describes the day-count preview as "a server round-trip **or** a minimal inline script over the same pure logic".

**Impact.** This leaves an implementation choice open, which the architecture's own output constraint C-18 forbids — "the implementing developer should not have to decide anything structural". The two options differ materially: a round-trip needs a view and a URL; an inline script needs the weekend rule duplicated in JavaScript, which would put a second copy of BR-101 outside the domain layer and undermine S-01.

**Recommendation.** Decide. A server round-trip is the safer choice precisely because it keeps BR-101 in one place; if the inline script is chosen, state how rule duplication is prevented.

---

### DR-09 — `INITIAL` movement semantics undefined and excluded from the invariant

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Gap |
| Area | A5 |
| Traces to | §6.6, AD-05, §9.4 |
| Requirement | FR-021, FR-025 |

**Statement.** `movement_type` includes `INITIAL`, but its `days_delta`, `balance_before`, and `balance_after` values are never defined. The §6.6 reconciliation invariant covers `CONSUME`, `RESTORE`, and `ADJUST` only.

**Impact.** If `INITIAL` records the entitlement credit its delta is positive and large, and excluding it from the invariant is necessary — but then the ledger does not fully reconcile and its exclusion looks arbitrary rather than reasoned. If its delta is zero, the row carries no information and its purpose is unclear. Either way a developer implementing §9.4 must guess, and the reconciliation test is the principal mitigation for RK-02.

**Recommendation.** Define `INITIAL`'s field values explicitly and state why it is excluded from the consumed-days invariant — or drop the type, since `LeaveBalance` creation is already recorded by the row's own existence.

---

### DR-10 — Contradiction on which module owns `LeaveBalanceMovement`

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Concern |
| Area | A7, A14 |
| Traces to | §5.9, §15.1 (E4) |
| Requirement | FR-025 |

**Statement.** §5.9 states that `LeaveBalanceMovement` "lives in `balances` rather than here [`audit`]". §15.1 lists Epic E4's modules as "`balances`, `audit` (movement side)".

**Impact.** Two sections disagree about a module boundary. Minor in isolation, but §15 is the input to Jira planning, so the contradiction propagates into the backlog and may produce stories filed against the wrong module.

**Recommendation.** Correct §15.1 to name `balances` only for E4.

---

### DR-11 — FR-026 assigned to two epics

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Concern |
| Area | A14 |
| Traces to | §15.1 (E5, E6) |
| Requirement | FR-026 |

**Statement.** E5 lists "FR-026(partial)" and E6 lists "FR-026".

**Impact.** FR-026 is "deduct the leave days at the point of approval, and at no earlier point" — it belongs to the approval epic alone. Listing it partially against the request-lifecycle epic is either an error or an unexplained split, and either way the planning agent will produce duplicate or ambiguous stories.

**Recommendation.** Assign FR-026 to E6 only, and if E5 genuinely needs a share, state what part.

---

### DR-12 — `max_consecutive_calendar_days` exceeds what the requirements ask for

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Concern |
| Area | A12 |
| Traces to | §6.3, §14 OQ-01 |
| Requirement | FR-012, BR-103, A-07 |

**Statement.** `LeaveType` carries a per-type `max_consecutive_calendar_days` column. BR-103 states a single flat limit of 15 days for all types, and FR-012 requires configuring only "leave types and their annual entitlement values".

**Impact.** A configurable per-type limit is unrequested capability. The architecture's justification — that it makes OQ-01 a data change rather than a code change — is genuinely clever, and the cost is one integer column. But RC-05 requires over-engineering to be flagged with the same rigour as under-engineering, and this is a small instance of it.

**Recommendation.** Either keep the column and note in §12 that it is deliberate flexibility beyond requirement, or replace it with a single constant and accept that answering OQ-01 differently would be a code change. The reviewer's preference is to keep it — the OQ-01 argument is sound — but the deviation should be acknowledged rather than silent.

---

### DR-17 — C-13 cited to justify vendoring Bootstrap

| Field | Value |
|---|---|
| **Severity** | Observation |
| Type | Concern |
| Area | A9 |
| Traces to | AD-13 |
| Requirement | — |

**Statement.** AD-13 cites guardrail C-13 ("no external or third-party services") as supporting the decision to vendor Bootstrap rather than use a CDN.

**Impact.** None practical — the decision is right and its primary rationale (offline demonstration reliability) is sound. But C-13 concerns runtime service dependencies, not static asset delivery, so the citation stretches a guardrail past its meaning. Worth correcting only because precise use of identifiers is what makes them useful.

**Recommendation.** Drop the C-13 citation; the offline-reliability argument carries the decision on its own.

---

### DR-18 — Grep-based static checks are fragile

| Field | Value |
|---|---|
| **Severity** | Observation |
| Type | Concern |
| Area | A6 |
| Traces to | §9.4 |
| Requirement | — |

**Statement.** Two invariants are enforced by textual search: that `consumed_days` is assigned only in `balances/services.py`, and that no file under `core/domain/` contains `django`.

**Impact.** Both are trivially evadable and both produce false positives on comments. They are nonetheless cheap and better than nothing, and the second in particular guards S-01, the design's most valuable property.

**Recommendation.** None. Keep them, and accept that they are tripwires rather than proofs.

---

### DR-19 — Governance metadata discrepancy, confirmed

| Field | Value |
|---|---|
| **Severity** | Observation |
| Type | Gap |
| Area | A1 |
| Traces to | §14 OQ-07 |
| Requirement | — |

**Statement.** `agents/architecture-agent.md` §2 records the baseline as 34 business rules; `requirements.md` contains 32.

**Impact.** None on the design. This review's independent recount confirms 32, and confirms the architecture designed against the correct figure. Recorded to close the loop on OQ-07: the architecture was right and the governance document is wrong.

**Recommendation.** Correct `agents/architecture-agent.md` §2 to 32. Outside this reviewer's authority to change (RC-02 forbids editing the architecture; the governance document is likewise not this review's artifact), so raised for the user.

---

### DR-20 — `DA-nn` design assumptions collide with retired requirement `A-08` under substring search

| Field | Value |
|---|---|
| **Severity** | Minor |
| Type | Concern |
| Area | A1, A14 |
| Traces to | §13 (DA-01 to DA-11) |
| Requirement | A-08 (retired) |

**Statement.** Design assumptions are numbered `DA-01` to `DA-11`. A substring search for the retired requirement identifier `A-08` matches `DA-08`.

**Impact.** Found during this review's own identifier-integrity check, where `DA-08` initially registered as a possible resurrection of retired `A-08`. RC-08 makes identifiers the linking key across the whole SDLC, and downstream phases — particularly Jira planning, which will trace IDs mechanically — are likely to use exactly this kind of search. A collision that produces false positives in traceability tooling is a real, if small, defect.

**Recommendation.** Rename the design-assumption prefix to something that cannot collide, such as `ASM-nn`, or require that all identifier searches be anchored. The former is cheaper and permanent.

---

## 7. Review of AD Decisions

All 17 Decision Log entries reviewed. Verdicts per `agents/design-review-agent.md` §3.3.

| AD | Decision | Verdict | Justification |
|---|---|---|---|
| AD-01 | Django 5.2 LTS | **Endorsed** | Correct for this project. The Admin and auth savings are real and material under C-02/C-03, the FastAPI rejection is fairly argued, and the dependency on 5.1+ for `transaction_mode` is correctly identified as a constraint on the version choice. |
| AD-02 | Layered modular monolith | **Endorsed** | Proportionate. Module boundaries are enforced by app boundaries plus an explicit dependency rule rather than asserted. |
| AD-03 | Server-rendered, no SPA | **Endorsed** | ~14 form-and-table screens with no real-time or offline requirement. The alternative would double the validation and authorisation surface for no requirement-driven gain. |
| AD-04 | Django Groups as roles | **Endorsed with note** | Right mechanism — FR-003's many-to-many is native to Groups. Note: the provisioning convention that makes it satisfy R-02 is unstated (**DR-05**). |
| AD-05 | Stored balance plus append-only ledger | **Endorsed with note** | The redundancy is deliberate, justified by FR-071's read pattern, and guarded by a reconciliation test. Accepting a known redundancy with a named mitigation is sound engineering. Note: `INITIAL` movement semantics are undefined and the invariant excludes them (**DR-09**). |
| AD-06 | Two audit tables | **Endorsed** | Convincing. The shapes genuinely differ, the movement table is required for AD-05 regardless, so the decision adds no table. The "half the columns would be null" argument is the right one. |
| AD-07 | BR-103 cap is a calendar span | **Endorsed** | The literal reading of BR-103 is the only defensible one, the consequence (15 calendar days ≈ 11 deducted) is stated plainly, and the ambiguity is escalated as OQ-02 rather than hidden. Exactly how a requirements ambiguity should be handled. |
| AD-08 | Overlap inclusive at both endpoints | **Endorsed** | The safer reading, correctly reasoned — both requests consume the shared day. Escalated as OQ-05. |
| AD-09 | SQLite WAL plus `IMMEDIATE` transactions | **Questioned** | The mechanism is the right one and correctly identifies that no row lock exists. But its scope is misdescribed as local when the configuration is global (**DR-04**), and its correctness rests on an unverified platform option (**DR-06**). The decision is probably right; the rationale does not yet establish it. |
| AD-10 | `CHECK` constraint as balance backstop | **Questioned** | Excellent as protection for the approval path. But applied as an absolute bound it prevents legitimate HR correction, and it is part of why HR adjustment is forced into the wrong column (**DR-02**). The constraint's scope needs reconsidering, not its existence. |
| AD-11 | Pure-Python domain layer | **Endorsed** | The most valuable decision in the document. Mechanically verifiable, and it is what makes the rules engine cheap to test exhaustively. |
| AD-12 | Django Admin as the Administration UI | **Questioned** | The right call on cost, and RK-06 accepts the UX consequence honestly. But §4.2's claim that the Admin exception is safe because it "touches none of the balance logic" is false for employee creation, which FR-021 hangs off (**DR-01**). The decision stands; the safety argument does not. |
| AD-13 | Bootstrap vendored, not CDN | **Endorsed with note** | Right decision, offline reliability is the correct reason. Note: the supporting C-13 citation misapplies that guardrail (**DR-17**). |
| AD-14 | `requires_balance` flag over name comparison | **Endorsed** | Small decision, disproportionate maintainability benefit. Keeps every balance path uniform. |
| AD-15 | Reject zero-working-day and cross-leave-year requests | **Endorsed with note** | Both rejections are correct and are properly escalated as OQ-03 and OQ-04 rather than passed off as requirements. Note: the cost-to-change estimate is understated (**DR-07**), and the cross-year rejection does not by itself close the leave-year gap (**DR-03**). |
| AD-16 | Seven modules as nine Django apps | **Endorsed** | Honest accounting — the two extra apps are the cross-cutting concerns the governance document already names separately, not smuggled-in modules. |
| AD-17 | Manager authority from hierarchy, not group | **Endorsed with note** | The strongest structural decision after AD-11. Eliminates two failure modes by construction. Note: depends on the unstated group convention (**DR-05**). |

**Summary:** 9 Endorsed · 5 Endorsed with note · 3 Questioned · **0 Rejected**

No decision is wrong. The three Questioned entries share a pattern worth naming: in each case a correct decision is supported by a rationale that overstates its safety. AD-09 describes a global policy as local, AD-10 applies a path-specific constraint globally, and AD-12 claims an exception is harmless in a case where it is not. The decisions survive; the reasoning needs tightening.

---

## 8. Testing Readiness Assessment

### 8.1 Verdict by level

| Level | Scope | Verdict | Assessment |
|---|---|---|---|
| **L1 Domain** | Pure functions, no database | ✅ **Ready** | Genuinely achievable, not merely claimed. AD-11's purity rule is enforced by a mechanical check, so the four high-risk calculations are testable in isolation. The 45% allocation correctly puts the most test effort where the correctness risk is. |
| **L2 Service** | Use cases, transactions, guards | ✅ **Ready** | In-memory SQLite is appropriate. Service functions take loaded objects and raise, which makes guard testing straightforward. |
| **L3 View** | Routing, permissions, rendering | ✅ **Ready** | Standard Django test client work. Two-tier authorisation means both tiers need view-level tests; §9 implies this without stating it. |
| **L4 Concurrency** | The FR-045 race | ⚠️ **Ready with caveat** | The design is right on the essential point — see §8.3. |

### 8.2 Boundary cases

The named cases were checked for adequacy, not merely for presence.

| Rule | Assessment |
|---|---|
| BR-101 / BR-102 | **Adequate.** Covers Mon–Fri, weekend-only, Fri–Mon, single weekday, single Saturday, month boundary, year boundary. The Fri–Mon case (4 calendar days, 2 working) is the one that catches most off-by-one errors and it is present. |
| BR-103 | **Strong.** 14 / 15 / 16 days covers the boundary correctly, and the "15 calendar days containing 11 working days" case directly tests AD-07's separation of the cap from the deduction. That case is the one a careless implementer would omit. |
| BR-115 | **Strong — the best-specified set in the document.** Ten cases including both same-day boundary directions, all four statuses, and cross-leave-type overlap. This is what a boundary suite should look like. |
| BR-110 / BR-111 / BR-112 | **Adequate but thin.** Exact-balance, one-over, zero-balance, and freed-by-cancellation are the right four. Given DR-02, a case covering HR adjustment against the `CHECK` constraint should be added. |

**Gap:** no boundary case exists for DR-03's scenario — a request whose dates fall in a leave year with no balance row. Once that rule is added, it needs a case.

### 8.3 FR-045 race test

The design is correct on the point that matters most and is most often got wrong: **it uses a file-based database, because an in-memory SQLite database is not shared across connections and the race cannot be reproduced there.** Many attempts at this test fail silently for exactly that reason.

The assertions are the right ones — final state rather than timing: exactly one approval succeeds, `consumed_days` never exceeds `entitlement_days`, the loser stays `PENDING`, exactly one `CONSUME` movement exists. RK-10's concern about flakiness is correctly mitigated by asserting outcomes rather than ordering.

**Caveat.** The test validates the mechanism only if the mechanism is real. Per DR-06, `transaction_mode="IMMEDIATE"` is unverified. A subtle failure mode exists: if the option silently does not apply, the test may still pass, because SQLite's default deferred behaviour would likely cause the second writer to fail with a busy or locked error rather than overdraw. The test would then be green for the wrong reason, and the design would appear validated while its protection was absent.

**Recommendation.** Add an assertion that the configured transaction mode is actually in effect — for example by asserting the connection's configured mode, or by including a case that distinguishes lock contention from a BR-113 balance rejection, since these are different failures with different messages.

### 8.4 Requirements without a viable verification method

None. Every FR and BR carries a method, and each was checked for plausibility rather than presence. The nine FRs marked *manual check* are all Django Admin screens or negative confirmations that a route does not exist; neither rewards automation at this scale, and marking them manual is honest rather than evasive.

### 8.5 Coverage targets

100% of `core/domain/`, ≥90% of services, ≥70% overall. Proportionate, and correctly non-negotiable on the first — that is the rules engine. No concern.

### 8.6 Testing verdict

**The architecture is testable as designed.** This is a genuine strength, traceable directly to AD-11. Three additions are needed: a case for DR-03's leave-year rule once it exists, a case for HR adjustment against the AD-10 constraint, and an assertion that the transaction mode is in effect.

---

## 9. Recommendations

Ordered by severity. Each cites its finding, states what must change and who changes it, and whether it blocks implementation.

### Major — conditions of approval

| # | Finding | Action required | Owner | Blocks |
|---|---|---|---|---|
| R-01 | **DR-01** | Specify how FR-021 balance initialisation is triggered given that Django Admin creates employees without calling the service layer. Record it as a new `AD-nn`, and correct §4.2's claim that the Admin exception touches no balance logic. | Architecture Agent | Epic **E4** |
| R-02 | **DR-02** | Extend FR-024 adjustment semantics so HR can adjust `entitlement_days` as well as `consumed_days`, each as a distinct movement type with before and after values. Re-examine whether AD-10's `CHECK` should bound HR correction or only the approval path. | Architecture Agent | Epic **E4** |
| R-03 | **DR-03** | Add a submission rule requiring the request's derived leave year to equal the configured current leave year, with a clear rejection message. Map it in §8.4. | Architecture Agent | Epic **E5** |
| R-04 | **DR-04** | State that `transaction_mode="IMMEDIATE"` is a global policy, then either re-rate RK-04's likelihood against that scope or scope the setting to the approval transaction. | Architecture Agent | Epic **E6** |
| R-05 | **DR-05** | Document the group-assignment convention in §8.1: Manager users hold both `EMPLOYEE` and `MANAGER`; HR and System Administrator users hold neither. Add it to the E1 or E3 story seeds as a setup task. | Architecture Agent | Epic **E1** |
| R-06 | **DR-06** | Verify, against the pinned Django and SQLite versions, that `transaction_mode` behaves as described, that multi-statement `init_command` executes every PRAGMA, and whether `foreign_keys=ON` is already applied by Django. Correct the configuration and AD-09's rationale where an assertion fails. Record the evidence. | Developer, during Epic E1 | Epic **E6** |

### Minor — should be fixed, does not gate

| # | Finding | Action required | Owner |
|---|---|---|---|
| R-07 | **DR-07** | Correct OQ-03's cost-to-change estimate to include the `CHECK` constraint and SQLite table rebuild, or move the zero-day rule to the service layer only. | Architecture Agent |
| R-08 | **DR-08** | Decide FR-031's preview mechanism. If an inline script is chosen, state how duplication of BR-101 outside the domain layer is prevented. | Architecture Agent |
| R-09 | **DR-09** | Define `INITIAL` movement field values and state why it is excluded from the reconciliation invariant, or remove the type. | Architecture Agent |
| R-10 | **DR-10** | Correct §15.1 so Epic E4 names `balances` only. | Architecture Agent |
| R-11 | **DR-11** | Assign FR-026 to Epic E6 only. | Architecture Agent |
| R-12 | **DR-12** | Acknowledge `max_consecutive_calendar_days` as deliberate flexibility beyond BR-103, or replace it with a constant. | Architecture Agent |
| R-13 | **DR-13** | State whether the notification insert is intentionally inside the approval transaction; move it after commit if not. | Architecture Agent |
| R-14 | **DR-14** | Add a timing assertion for the FR-071 report against a seeded 2,000-employee dataset, or state that NFR-001 is verified by observation and accepted as such. | Architecture Agent |
| R-15 | **DR-20** | Rename the design-assumption prefix from `DA-nn` to a non-colliding form such as `ASM-nn`. | Architecture Agent |
| R-16 | **DR-19** | Correct `agents/architecture-agent.md` §2 from 34 business rules to 32. | User — outside both the Architecture Agent's and this reviewer's authority |
| R-17 | **§8.2, §8.3** | Add three test cases: DR-03's leave-year rule once it exists; HR adjustment against the AD-10 constraint; and an assertion that the configured transaction mode is in effect. | Architecture Agent, in §9 |

### Observations — no action required

DR-15 (no cancellation notification), DR-16 (employee deactivation undefined), DR-17 (C-13 citation), DR-18 (grep-based checks). Recorded so each is a known characteristic rather than a later surprise. **DR-15 in particular must not be actioned** — adding a notification would introduce product scope that `requirements.md` does not contain, which RC-03 forbids. If the gap matters, it is a requirements change.

---

## 10. Final Approval Status

### 10.1 Status

> ## ✅ Approved with Conditions

### 10.2 Finding counts

| Severity | Count |
|---|---|
| **Blocker** | **0** |
| **Major** | **6** |
| Minor | 9 |
| Observation | 5 |
| **Total** | **20** |

Applying `agents/design-review-agent.md` §5.4: zero Blockers with one or more Majors, each carrying a stated condition, yields **Approved with Conditions**. The status follows arithmetically from the counts. No severity was adjusted to reach it.

### 10.3 Conditions

Six conditions, each from a Major finding, each tied to the epic it gates:

| Condition | Finding | Must be satisfied before |
|---|---|---|
| C-DR-01 | DR-01 | Epic **E4** — Leave Balances |
| C-DR-02 | DR-02 | Epic **E4** — Leave Balances |
| C-DR-03 | DR-03 | Epic **E5** — Request Lifecycle |
| C-DR-04 | DR-04 | Epic **E6** — Approval Workflow |
| C-DR-05 | DR-05 | Epic **E1** — Foundation and Access Control |
| C-DR-06 | DR-06 | Epic **E6** — Approval Workflow |

Every condition is concrete enough to become a plan item, as required for the implementation-planning handoff.

### 10.4 What the next phase may proceed with

**May proceed:**

- Implementation planning may begin immediately against `architecture.md` v1.0.
- `impl-plan.md` must carry all six conditions in §10.3 as explicit items, each scheduled before the epic it gates.
- Epics **E2** (Leave Domain Rules) and **E3** (Reference Data and Administration) are unconditionally clear and may be planned and built as specified. E2 is unaffected by every Major finding — a useful property, since it is also first in the build sequence.
- The eight-epic structure, dependency map, and build sequence in §15 are endorsed subject to the two corrections in R-10 and R-11.

**May not proceed:**

- Epic **E1** may not be implemented until C-DR-05 is satisfied. It is a documentation change, so this is not a schedule risk.
- Epic **E4** may not be implemented until C-DR-01 and C-DR-02 are satisfied. These are the two most substantive findings and both concern the balance module.
- Epic **E5** may not be implemented until C-DR-03 is satisfied.
- Epic **E6** may not be implemented until C-DR-04 and C-DR-06 are satisfied. C-DR-06 requires empirical verification against the installed Django and SQLite, which should be done during E1 so it does not become a late blocker.

**Not required:** a re-review. Every condition is a documentation or specification correction, none alters the architecture's structure, style, module boundaries, or technology choices. The Architecture Agent should revise `architecture.md` to v1.1 addressing R-01 through R-15, and note in its revision history which `DR-nn` each change closes. A full second review is warranted only if a revision changes a module boundary, a data-model entity, or an `AD-nn` decision beyond the scope of these recommendations.

### 10.5 Reviewer's closing assessment

This is a competent, well-disciplined architecture that will produce a working system. Its coverage claim survived independent verification, which is the single most important thing a design review can establish. Its two strongest decisions — the pure domain layer and hierarchy-derived manager authority — buy correctness properties cheaply and are the sort of choice that usually gets skipped in an MVP.

The six Majors are worth reading as a group. None is a wrong decision; all six are places where the document's reasoning is less careful than the decision it supports, and four of them sit on the same seam — the boundary between Django Admin and the service layer, and the semantics of the balance column. That is a coherent, localised weakness rather than a diffuse quality problem, and it is correspondingly cheap to fix.

The document's willingness to flag its own open questions, to accept two risks explicitly rather than pretend them away, and to identify an error in its own governing document all suggest the judgement behind it is sound. Approved with conditions.
