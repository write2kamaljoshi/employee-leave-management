from django.contrib import admin

from .models import LeaveRequest


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    """Read-only (DA-09): the lifecycle is driven by leaverequests.services, not Admin."""

    list_display = ("employee", "leave_type", "start_date", "end_date", "status", "submitted_at")
    list_filter = ("status", "leave_type")
    search_fields = ("employee__employee_code", "employee__first_name", "employee__last_name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
