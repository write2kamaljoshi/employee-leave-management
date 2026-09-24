"""Object-level authorisation guards (FR-004, FR-048, FR-081; architecture.md §5.1, §8.1).

Each guard takes already-loaded objects and raises PermissionDenied; none
performs its own query. Callers are responsible for loading what they pass in.
"""
from django.core.exceptions import PermissionDenied


def assert_owns_request(actor_employee, request):
    """Only the requester may act on their own leave request."""
    if request.employee_id != actor_employee.id:
        raise PermissionDenied("You do not own this leave request.")


def assert_is_direct_manager(actor_employee, request):
    """FR-048: only the requester's direct manager may decide this request."""
    if request.employee.manager_id != actor_employee.id:
        raise PermissionDenied("You are not the direct manager for this request.")


def assert_can_view_activity(actor_user, request):
    """FR-081: the requester, the requester's manager, or HR may view activity history."""
    employee = getattr(actor_user, "employee", None)
    if employee is not None and (
        request.employee_id == employee.id or request.employee.manager_id == employee.id
    ):
        return
    if actor_user.groups.filter(name="HR").exists():
        return
    raise PermissionDenied("You may not view this activity history.")
