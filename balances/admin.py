from django.contrib import admin

from .models import LeaveBalance, LeaveBalanceMovement


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    """Read-only (DA-09): balances.services is the only write path."""

    list_display = ("employee", "leave_type", "leave_year", "entitlement_days", "consumed_days")
    list_filter = ("leave_type", "leave_year")
    search_fields = ("employee__employee_code", "employee__first_name", "employee__last_name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LeaveBalanceMovement)
class LeaveBalanceMovementAdmin(admin.ModelAdmin):
    list_display = ("balance", "movement_type", "days_delta", "balance_before", "balance_after", "acting_user", "created_at")
    list_filter = ("movement_type",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
