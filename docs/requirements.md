# Software Requirements Specification
## Employee Leave Management System (Version 1.0 — MVP)

| Field | Value |
|---|---|
| Document version | 3.0 |
| Date | 18 September 2026 |
| Prepared by | Business Analyst |
| Status | **Baselined — ready for architecture design** |
| Release scope | Version 1 (Simplified MVP) |

> **Revision note (v2.0):** scope simplified from v1.0. Removed attachment/medical-certificate handling, the holiday calendar, half-day leave, advance-notice and backdating rules, pending-balance reservation, and leave submission by HR and System Administrators.
>
> **Revision note (v3.0):** removed pro-rating of entitlement for mid-year joiners, and removed year-end rollover and automatic annual crediting. Requirement identifiers are now baselined: retired IDs are not reused and not renumbered, so gaps in the sequence are expected.

---

## 1. Introduction

### 1.1 Purpose
This document specifies the requirements for Version 1 of the Employee Leave Management System (ELMS), a web application that centralises leave application, approval, balance tracking, and reporting for a mid-sized IT services organisation.

### 1.2 Scope
ELMS replaces the current email-and-spreadsheet process. In Version 1 the system will:

- Maintain employee records, roles, and manager mappings
- Maintain leave types, entitlements, and per-employee leave balances
- Allow employees to apply for, view, and cancel leave requests
- Allow managers to approve or reject requests from their direct reports
- Allow HR Administrators to adjust balances, view all requests, and run reports
- Maintain an activity history of leave request actions

### 1.3 Business Context
The organisation is a mid-sized IT services company of approximately 2,000 employees operating primarily in a single country, with multiple departments and reporting hierarchies.

**Current state:** employees email managers for leave approval; HR maintains leave balances manually in spreadsheets.

**Problems to be solved:**
1. High manual administrative effort
2. No visibility into leave balances for employees or managers
3. Difficulty tracking the status of approvals
4. No reliable audit trail of leave decisions

### 1.4 Definitions and Abbreviations

| Term | Definition |
|---|---|
| ELMS | Employee Leave Management System |
| Leave year | The entitlement period, 1 January to 31 December |
| Entitlement | Total days of a leave type granted to an employee for a leave year |
| Balance | Entitlement remaining and available for use |
| Available balance | Entitlement less days consumed by approved requests |
| Weekend | Saturday and Sunday |
| Direct report | An employee whose assigned manager is the user in question |
| RBAC | Role-Based Access Control |

---

## 2. Overall Description

### 2.1 User Roles

Version 1 defines exactly four roles.

| ID | Role | Responsibilities |
|---|---|---|
| R-01 | Employee | View own leave balance; apply for leave; cancel own pending requests; view own leave history and request status |
| R-02 | Manager | All Employee capabilities; approve or reject leave requests from direct reports; view team leave list |
| R-03 | HR Administrator | Adjust employee leave balances; view all leave requests; generate leave reports |
| R-04 | System Administrator | Manage users and roles; configure leave types; manage system settings |

**Role notes**
- HR Administrator and System Administrator are purely administrative roles. They do not submit leave requests in Version 1.
- The HR Administrator **cannot** approve, reject, or reverse leave requests. Its only write capability against leave data is balance adjustment.
- The System Administrator does not participate in the approval workflow.

### 2.2 Approval Routing

| ID | Rule |
|---|---|
| R-05 | An employee submits a leave request; it is routed to that employee's assigned manager for a decision. |
| R-06 | Approval is single-level. Each request requires exactly one decision by the assigned manager. |

### 2.3 Reporting Hierarchy
- Each employee has exactly one assigned manager.
- The structure is a simple single-level hierarchy (employee → manager).
- Multiple managers per employee are not supported.

### 2.4 Operating Environment
- Browser-based web application
- Responsive user interface
- Supported on current versions of mainstream modern browsers
- Technology stack is not mandated; the choice is open to the implementer

---

## 3. Functional Requirements

### 3.1 Authentication and Access Control

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | The system shall authenticate users with a local username and password. | Must |
| FR-002 | The System Administrator shall create, update, and deactivate user accounts. | Must |
| FR-003 | The System Administrator shall assign one or more roles to a user account. | Must |
| FR-004 | The system shall enforce role-based access control so that each user can access only the functions permitted to their role(s). | Must |
| FR-005 | The system shall allow a user to log out, ending their session. | Must |

### 3.2 User and Employee Administration

| ID | Requirement | Priority |
|---|---|---|
| FR-010 | The System Administrator shall maintain employee records (identity details, department, joining date). | Must |
| FR-011 | The System Administrator shall assign each employee exactly one manager. | Must |
| FR-012 | The System Administrator shall configure leave types and their annual entitlement values. | Must |
| FR-013 | The System Administrator shall manage general system settings. | Must |

### 3.3 Leave Balances

| ID | Requirement | Priority |
|---|---|---|
| FR-020 | The system shall maintain a per-employee, per-leave-type balance for the current leave year. | Must |
| FR-021 | The system shall establish an employee's Annual, Sick, and Casual Leave balances at the standard entitlement for the current leave year when the employee record is created. | Must |
| FR-023 | The system shall not maintain a balance for Unpaid Leave. | Must |
| FR-024 | The HR Administrator shall adjust an employee's leave balance for any leave type. | Must |
| FR-025 | The system shall record every balance adjustment, capturing the acting user, the timestamp, and the value before and after adjustment. | Must |
| FR-026 | The system shall deduct the leave days from the employee's balance at the point of approval, and at no earlier point. | Must |
| FR-027 | The system shall restore the leave days to the employee's balance when an approved request is cancelled. | Must |

### 3.4 Leave Application (Employee)

| ID | Requirement | Priority |
|---|---|---|
| FR-030 | An employee shall submit a leave request specifying leave type, start date, end date, and a reason. | Must |
| FR-031 | The system shall calculate and display the number of leave days a request will consume before the employee submits it. | Must |
| FR-032 | The system shall validate a request against all applicable business rules (Section 4) at submission and reject the submission with a clear message if any rule is violated. | Must |
| FR-033 | The system shall set a newly submitted request to status **Pending**. | Must |
| FR-034 | An employee shall view their own leave history, showing all requests with dates, type, days, status, and approver comments. | Must |
| FR-035 | An employee shall view their current balance for each leave type. | Must |
| FR-036 | An employee shall cancel their own request while it is in **Pending** status. | Must |
| FR-037 | An employee shall cancel their own **Approved** request provided the current date is before the leave start date. | Must |
| FR-038 | The system shall not allow an employee to edit a submitted request. | Must |

### 3.5 Leave Approval (Manager)

| ID | Requirement | Priority |
|---|---|---|
| FR-040 | A manager shall view the list of Pending requests from their direct reports awaiting their action. | Must |
| FR-041 | A manager shall view the full detail of a request, including the requester's current balance for that leave type. | Must |
| FR-042 | A manager shall approve a Pending request, setting its status to **Approved**. | Must |
| FR-043 | A manager shall reject a Pending request, setting its status to **Rejected**. | Must |
| FR-044 | The system shall require the manager to enter a comment when rejecting a request. | Must |
| FR-045 | The system shall re-validate the requester's available balance at the point of approval and block the approval, with a clear message, if the balance is no longer sufficient. | Must |
| FR-046 | A manager shall view a list of approved leave for their direct reports, filterable by date range. | Must |
| FR-047 | The system shall not allow a manager to act on a request that is not in **Pending** status. | Must |
| FR-048 | The system shall not allow a manager to act on a request from an employee who is not their direct report. | Must |

### 3.6 Notifications

| ID | Requirement | Priority |
|---|---|---|
| FR-050 | The system shall raise an in-app notification to the manager when a request is submitted for their action. | Must |
| FR-051 | The system shall raise an in-app notification to the employee when their request is approved or rejected. | Must |
| FR-052 | The system shall display unread notifications to the user on login. | Must |

### 3.7 Dashboards

| ID | Requirement | Priority |
|---|---|---|
| FR-060 | The employee dashboard shall display the user's current leave balances for each leave type. | Must |
| FR-061 | The employee dashboard shall display the user's Pending leave requests. | Must |
| FR-062 | The employee dashboard shall display the user's Approved leave requests. | Must |

### 3.8 Reporting (HR Administrator)

| ID | Requirement | Priority |
|---|---|---|
| FR-070 | The HR Administrator shall view all leave requests across the organisation. | Must |
| FR-071 | The system shall provide a **Leave Balance Report** showing employees and their balance per leave type. | Must |
| FR-072 | The system shall provide a **Leave Requests Report**, filterable by date range and status. | Must |
| FR-073 | The system shall provide an **Employee Leave History Report** for a selected employee. | Must |
| FR-074 | All reports shall be displayed on screen. | Must |

### 3.9 Activity History

| ID | Requirement | Priority |
|---|---|---|
| FR-080 | The system shall record an activity history entry for every leave request action — submit, approve, reject, cancel — capturing the acting user, the action, and the timestamp. | Must |
| FR-081 | The activity history of a request shall be viewable by the requester, their manager, and the HR Administrator. | Must |

---

## 4. Business Rules

### 4.1 Leave Types and Entitlements

| ID | Rule |
|---|---|
| BR-010 | The system supports exactly four leave types: Annual Leave, Sick Leave, Casual Leave, Unpaid Leave. |
| BR-011 | Annual Leave entitlement is 20 days per leave year. |
| BR-012 | Sick Leave entitlement is 10 days per leave year. |
| BR-013 | Casual Leave entitlement is 5 days per leave year. |
| BR-014 | Unpaid Leave has no entitlement limit and is subject to approval only. |
| BR-015 | Entitlements are identical for all employees. They do not vary by grade, designation, years of service, employment type, or location. Employees joining during the leave year receive the standard full entitlement; the HR Administrator may adjust the balance manually where required. |
| BR-016 | The leave year runs from 1 January to 31 December. |
| BR-017 | Leave carry-forward between leave years is not performed. |
| BR-018 | Leave encashment is not performed. |
| BR-019 | Version 1 operates within a single leave year. Year-end lapse processing and automatic annual crediting are not performed. |

### 4.2 Leave Duration and Day Calculation

| ID | Rule |
|---|---|
| BR-100 | Leave is applied for in full days only. |
| BR-101 | Weekend days falling within a leave period do not count against the leave balance. |
| BR-102 | All non-weekend days within a leave period count against the leave balance. |
| BR-103 | A single leave request shall not exceed 15 consecutive calendar days. |

### 4.3 Balance and Overlap Validation

| ID | Rule |
|---|---|
| BR-110 | An employee shall not have more days of a leave type approved than their available balance for that type. |
| BR-111 | Available balance is entitlement less days consumed by approved requests. Pending requests do not reserve balance. |
| BR-112 | The system shall block submission where the available balance is insufficient for the requested days. |
| BR-113 | The system shall block approval where the available balance is no longer sufficient at the time the manager acts. |
| BR-114 | Automatic conversion of excess days to Unpaid Leave is not performed. |
| BR-115 | A new leave request shall not overlap in dates with any existing request of the same employee that is in **Pending** or **Approved** status. |

### 4.4 Request Lifecycle

| ID | Rule |
|---|---|
| BR-120 | A leave request has exactly one of four statuses: **Pending**, **Approved**, **Rejected**, **Cancelled**. |
| BR-121 | A submitted request enters **Pending** status. There is no Draft status. |
| BR-122 | Approval is single-level. A request requires exactly one approval decision, made by the requester's assigned manager. |
| BR-123 | There is no automatic escalation and no approval SLA. A request remains **Pending** until the manager acts. |
| BR-124 | A **Pending** request may be cancelled by the requester. |
| BR-125 | An **Approved** request may be cancelled by the requester provided the current date is before the leave start date. |
| BR-126 | Cancellation on or after the leave start date is not permitted. |
| BR-127 | On cancellation of an **Approved** request, the deducted balance is restored automatically. |
| BR-128 | A rejection requires a mandatory comment from the manager. |
| BR-129 | A **Rejected** request cannot be resubmitted. The employee must create a new request. |
| BR-130 | A submitted request cannot be edited. The employee must cancel it and create a new request. |
| BR-131 | **Approved**, **Rejected**, and **Cancelled** are terminal statuses. |

#### Status transition diagram

```mermaid
stateDiagram-v2
    [*] --> Pending : Employee submits
    Pending --> Approved : Manager approves
    Pending --> Rejected : Manager rejects (comment required)
    Pending --> Cancelled : Employee cancels
    Approved --> Cancelled : Employee cancels before start date
    Approved --> [*]
    Rejected --> [*]
    Cancelled --> [*]
```

---

## 5. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-001 | Performance | Application pages shall load within 3 seconds. |
| NFR-002 | Security | The system shall implement role-based access control across all functions. |
| NFR-003 | Security | Passwords shall be stored securely and never in plain text. |
| NFR-004 | Auditability | Activity history shall be maintained for leave requests. |
| NFR-005 | Compatibility | The application shall work on modern web browsers. |
| NFR-006 | Usability | The user interface shall be responsive and usable across common screen sizes. |

---

## 6. Assumptions

| ID | Assumption |
|---|---|
| A-01 | The organisation operates in a single country. |
| A-02 | Approximately 2,000 employee records will exist in the system. |
| A-03 | The reporting hierarchy is a single level: each employee has exactly one manager. |
| A-04 | Employee records, role assignments, and manager mappings are entered and maintained manually by the System Administrator through the application UI. |
| A-05 | Authentication is local to the application; no corporate directory or single sign-on is involved. |
| A-06 | A Manager who submits their own leave request does so in their capacity as an employee, and the request is routed to their own assigned manager. |
| A-07 | The 15-day maximum per request (BR-103) applies to all four leave types, including Unpaid Leave. |
| A-09 | All leave balances are whole numbers. No requirement in Version 1 produces a fractional balance. |

---

## 7. Constraints

| ID | Constraint |
|---|---|
| C-01 | The project is delivered as a capstone project. |
| C-02 | Development is carried out by a single developer. |
| C-03 | The available timeline is limited; scope is restricted to MVP functionality. |
| C-04 | The solution must be a browser-based web application. |
| C-05 | The technology stack is open to the implementer's choice. |

---

## 8. Out of Scope for Version 1

The following are explicitly excluded from this release.

### 8.1 Roles and Workflow
- Department Head / Senior Manager role
- Auditor / read-only role
- Delegate or proxy approver
- Multi-level approval
- Automatic escalation and approval SLAs
- Multiple managers per employee
- Leave submission by HR Administrators and System Administrators
- HR Administrator approving, rejecting, or reversing leave requests
- Editing of a submitted leave request
- Cancellation of leave on or after the leave start date

### 8.2 Leave Types and Rules
- Maternity Leave, Paternity Leave, Bereavement Leave, Compensatory Off, Work From Home, Sabbatical, Marriage Leave, Study Leave
- Half-day leave
- Hourly or short-duration leave
- Public holiday calendar and exclusion of public holidays from leave-day calculation
- Advance-notice (minimum lead time) rules per leave type
- Backdated leave requests
- Supporting document and medical certificate attachments
- Pro-rating of entitlement for employees joining during the leave year
- Leave carry-forward between leave years
- Year-end lapse processing and automatic annual crediting of balances
- Leave encashment
- Requests exceeding 15 consecutive days (handled manually by HR outside the system)
- Negative balances and automatic conversion of excess leave to Unpaid Leave
- Entitlement variation by grade, service, employment type, or location
- Reservation of leave balance by pending requests

### 8.3 Platform and Integration
- Email notifications
- Calendar (month-grid) view of team leave
- CSV / Excel export of reports
- Self-service password reset and "forgot password"
- Single sign-on or Active Directory integration
- Integration with an existing HR or payroll system
- Bulk import of employee data
- Native mobile applications

---

## 9. Open Items for Confirmation

One point remains open. It is governed by the assumption noted and does not block architecture design.

| ID | Open item | Current assumption |
|---|---|---|
| O-03 | Does the 15-day request maximum apply to Unpaid Leave? | Yes (A-07). |

---

## 10. Traceability Summary

| Business problem (Section 1.3) | Addressed by |
|---|---|
| High manual administrative effort | FR-030 to FR-038, FR-040 to FR-048, FR-070 to FR-074 |
| No visibility into leave balances | FR-020, FR-035, FR-060, FR-071 |
| Difficulty tracking approval status | FR-033, FR-034, FR-040, FR-050 to FR-052, FR-061, FR-062 |
| No reliable audit trail | FR-025, FR-080, FR-081, NFR-004 |
