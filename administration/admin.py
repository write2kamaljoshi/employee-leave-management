from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User

from balances.services import initialise_balances

from .models import Employee, LeaveType, SystemSetting
from .services import current_leave_year


def _initialise_balances_for(employee, request):
    initialise_balances(employee, current_leave_year(), request.user)


class EmployeeInline(admin.StackedInline):
    model = Employee
    fk_name = "user"
    extra = 0


class ExtendedUserAdmin(UserAdmin):
    """C-DR-01: balance initialisation is triggered here, not by a signal,
    so the acting user (FR-025) is the admin performing the creation."""

    inlines = [EmployeeInline]

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in formset.deleted_objects:
            obj.delete()
        for instance in instances:
            is_new = instance.pk is None
            instance.save()
            if is_new and isinstance(instance, Employee):
                _initialise_balances_for(instance, request)
        formset.save_m2m()


admin.site.unregister(User)
admin.site.register(User, ExtendedUserAdmin)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    """C-DR-01: covers Employee records created directly (not via the User inline)."""

    list_display = ("employee_code", "first_name", "last_name", "department", "manager", "is_active")
    list_filter = ("department", "is_active")
    search_fields = ("employee_code", "first_name", "last_name")

    def save_model(self, request, obj, form, change):
        is_new = obj.pk is None
        super().save_model(request, obj, form, change)
        if is_new:
            _initialise_balances_for(obj, request)


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "annual_entitlement_days", "requires_balance", "is_active")


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "description")
