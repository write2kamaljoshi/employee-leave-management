from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.helpers import current_employee

from . import services
from .forms import LeaveRequestForm
from .models import LeaveRequest


@login_required
@role_required("EMPLOYEE")
def request_list(request):
    """FR-034: the employee's own request history."""
    employee = current_employee(request.user)
    requests = (
        LeaveRequest.objects.filter(employee=employee)
        .select_related("leave_type")
        .order_by("-submitted_at")
    )
    return render(request, "leaverequests/request_list.html", {"requests": requests})


@login_required
@role_required("EMPLOYEE")
def request_create(request):
    """FR-030/FR-031/FR-033: submission form with a day-count preview."""
    employee = current_employee(request.user)
    preview = None
    if request.method == "POST":
        form = LeaveRequestForm(request.POST)
        if form.is_valid():
            start = form.cleaned_data["start_date"]
            end = form.cleaned_data["end_date"]
            if end >= start:
                preview = services.preview_days(start, end)
            try:
                services.submit_request(
                    employee,
                    form.cleaned_data["leave_type"],
                    start,
                    end,
                    form.cleaned_data["reason"],
                )
            except services.RuleViolationError as exc:
                for violation in exc.violations:
                    messages.error(request, f"{violation.rule_id}: {violation.message}")
            else:
                messages.success(request, "Leave request submitted.")
                return redirect("leaverequests:list")
    else:
        form = LeaveRequestForm()
    return render(request, "leaverequests/request_form.html", {"form": form, "preview": preview})


@login_required
@role_required("EMPLOYEE")
def request_cancel(request, pk):
    """FR-036/FR-037: cancel a Pending or (pre-start-date) Approved request."""
    employee = current_employee(request.user)
    leave_request = get_object_or_404(LeaveRequest, pk=pk)
    if request.method == "POST":
        try:
            services.cancel_request(leave_request, employee)
        except services.RuleViolationError as exc:
            for violation in exc.violations:
                messages.error(request, f"{violation.rule_id}: {violation.message}")
        except PermissionDenied:
            messages.error(request, "You do not own this leave request.")
        else:
            messages.success(request, "Leave request cancelled.")
    return redirect("leaverequests:list")
