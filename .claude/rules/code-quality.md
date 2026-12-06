# Code Quality Rules

Source of truth: `docs/architecture.md` §4 (layers), §7.3 (balance integrity), §8 (cross-cutting), §9 (testing).

## Layering (AD-11, architecture §4)
- Dependencies point inward: Presentation (views/forms/templates) -> Application (`services.py`) -> Domain (`core/domain.py`). Application may also call Data (models).
- `core/domain.py` is standard library only. No `django`, ORM, DB or HTTP imports. Pure functions and `NamedTuple`s.
- Views never touch the ORM for writes. They call a service function.
- Templates never make authorisation decisions; they only hide links.

## Business rules
- Every rule has exactly one authoritative enforcement point (architecture §8.4). Forms may pre-validate; the service layer always re-validates.
- `validate_submission` returns **all** `RuleViolation(rule_id, message)` items. Do not raise on the first failure.
- Cite the requirement ID in the docstring or comment of any function implementing it (`FR-`, `BR-`, `NFR-`, `AD-`, `C-DR-`). Preserve IDs verbatim.

## Balance integrity (architecture §7.3)
- `consumed_days` is assigned **only** inside `balances/services.py` via `apply_movement`. Every change writes a `LeaveBalanceMovement` in the same transaction.
- Admin classes for `LeaveRequest` and `LeaveBalance` stay read-only.
- Do not bypass the `CHECK (consumed_days BETWEEN 0 AND entitlement_days)` constraint.

## Authorisation (architecture §8.1)
- Two tiers: `@role_required(...)` on views, object guards from `core/guards.py` in the **service layer**.
- Guards raise `PermissionDenied` and never query; callers load the objects.
- Group convention (C-DR-05): Manager = EMPLOYEE + MANAGER. HR and System Administrator hold neither.

## Tests
- Run with `python manage.py test` (Django runner, per-app `tests.py`). pytest-django is planned but not adopted (GAP-12). Do not add it silently.
- Mandatory boundary cases are listed in architecture §9.2 (working days, 15-day cap, overlap endpoints, exact balance).
- A change to `core/domain.py` needs domain tests. These need no DB.
- Never skip or delete a failing test to make the suite pass.

## Style
- Follow existing module style: short docstring on each public function, citing the requirement.
- No dead code, no speculative abstractions, no new dependencies without updating `requirements.txt` and saying why.
