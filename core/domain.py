"""Pure business calculations: standard library only, no framework or database imports (architecture.md §4.2)."""

from typing import NamedTuple

SATURDAY = 5
SUNDAY = 6


class RuleViolation(NamedTuple):
    """One failed business rule: its ID and a user-facing message (§8.2)."""

    rule_id: str
    message: str

PENDING = "PENDING"
APPROVED = "APPROVED"
REJECTED = "REJECTED"
CANCELLED = "CANCELLED"

ALLOWED_TRANSITIONS = {
    PENDING: {APPROVED, REJECTED, CANCELLED},
    APPROVED: {CANCELLED},
    REJECTED: set(),
    CANCELLED: set(),
}


def calendar_span(start, end):
    """Inclusive number of calendar days from start to end (BR-103)."""
    return (end - start).days + 1


def count_working_days(start, end):
    """Inclusive count of non-weekend days (BR-101, BR-102)."""
    days = calendar_span(start, end)
    return sum(
        1
        for offset in range(days)
        if (start.weekday() + offset) % 7 not in (SATURDAY, SUNDAY)
    )


def periods_overlap(a_start, a_end, b_start, b_end):
    """Endpoint-inclusive overlap test (BR-115)."""
    return a_start <= b_end and b_start <= a_end


def same_leave_year(start, end):
    """A request must not span two leave years (BR-019, AD-15)."""
    return start.year == end.year


def available_balance(entitlement, consumed):
    """Available days remaining (BR-111)."""
    return entitlement - consumed


def is_transition_allowed(from_status, to_status):
    """Whether a status transition is permitted (BR-120, BR-131)."""
    return to_status in ALLOWED_TRANSITIONS.get(from_status, set())
