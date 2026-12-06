"""Leave request lifecycle: submission, validation, cancellation (architecture.md §5.5)."""
import datetime

from django.utils import timezone

from administration.services import current_leave_year
from balances import queries as balance_queries
from balances import services as balance_services
from balances.models import LeaveBalance
from core.domain import (
    RuleViolation,
    calendar_span,
    count_working_days,
    is_transition_allowed,
    periods_overlap,
    same_leave_year,
)
from core.guards import assert_owns_request

from .models import LeaveRequest

MAX_CALENDAR_DAYS = 15


class RuleViolationError(Exception):
    """Raised by submit_request/cancel_request when validation fails."""

    def __init__(self, violations):
        super().__init__("; ".join(v.message for v in violations))
        self.violations = violations


def preview_days(start, end):
    """FR-031: day-count preview shown before submission, using core.domain only."""
    return {
        "calendar_days": calendar_span(start, end),
        "working_days": count_working_days(start, end),
    }


def validate_submission(employee, leave_type, start, end, reason):
    """FR-032: evaluates every applicable rule and returns every violation, not just the first."""
    violations = []

    if end < start:
        violations.append(RuleViolation("BR-100", "The end date cannot be before the start date."))
        return violations

    calendar_days = calendar_span(start, end)
    working_days = count_working_days(start, end)

    if calendar_days > MAX_CALENDAR_DAYS:
        violations.append(
            RuleViolation("BR-103", f"A single request cannot exceed {MAX_CALENDAR_DAYS} calendar days.")
        )

    if working_days == 0:
        violations.append(RuleViolation("AD-15", "A request must cover at least one working day."))

    if not same_leave_year(start, end):
        violations.append(RuleViolation("BR-019", "A request cannot span two leave years."))
    elif start.year != current_leave_year():
        violations.append(
            RuleViolation(
                "C-DR-03",
                "This request's leave year does not match the currently configured leave year.",
            )
        )

    candidates = LeaveRequest.objects.filter(
        employee=employee,
        status__in=[LeaveRequest.PENDING, LeaveRequest.APPROVED],
        start_date__lte=end,
        end_date__gte=start,
    )
    if any(periods_overlap(start, end, c.start_date, c.end_date) for c in candidates):
        violations.append(
            RuleViolation("BR-115", "This request overlaps an existing pending or approved request.")
        )

    if leave_type.requires_balance:
        try:
            available = balance_queries.available_days(employee, leave_type, start.year)
        except LeaveBalance.DoesNotExist:
            violations.append(RuleViolation("BR-110", "No leave balance exists for this leave type and year."))
        else:
            if available < working_days:
                violations.append(RuleViolation("BR-112", "Insufficient leave balance for the requested days."))

    return violations


def submit_request(employee, leave_type, start, end, reason):
    """FR-030/FR-033: validate, then create a Pending request (BR-121)."""
    violations = validate_submission(employee, leave_type, start, end, reason)
    if violations:
        raise RuleViolationError(violations)

    days = preview_days(start, end)
    return LeaveRequest.objects.create(
        employee=employee,
        leave_type=leave_type,
        start_date=start,
        end_date=end,
        calendar_days=days["calendar_days"],
        working_days=days["working_days"],
        leave_year=start.year,
        reason=reason,
        status=LeaveRequest.PENDING,
    )


def cancel_request(request, actor_employee):
    """FR-036/FR-037: Pending is always cancellable; Approved only before start_date,
    restoring the balance in that case (BR-124 to BR-127)."""
    assert_owns_request(actor_employee, request)

    if not is_transition_allowed(request.status, LeaveRequest.CANCELLED):
        raise RuleViolationError(
            [RuleViolation("BR-120", "This request cannot be cancelled from its current status.")]
        )

    if request.status == LeaveRequest.APPROVED:
        if request.start_date <= datetime.date.today():
            raise RuleViolationError(
                [RuleViolation("BR-125", "An approved request can only be cancelled before its start date.")]
            )
        if request.leave_type.requires_balance:
            balance = LeaveBalance.objects.get(
                employee=request.employee, leave_type=request.leave_type, leave_year=request.leave_year
            )
            balance_services.restore(
                balance,
                request.working_days,
                actor_employee.user,
                note=f"Cancellation of leave request #{request.id}.",
                leave_request=request,
            )

    request.status = LeaveRequest.CANCELLED
    request.cancelled_at = timezone.now()
    request.save(update_fields=["status", "cancelled_at"])
    return request
