from core.domain import available_balance

from .models import LeaveBalance


def available_days(employee, leave_type, leave_year):
    balance = LeaveBalance.objects.get(employee=employee, leave_type=leave_type, leave_year=leave_year)
    return available_balance(balance.entitlement_days, balance.consumed_days)


def balance_summary(employee):
    return list(
        LeaveBalance.objects.filter(employee=employee)
        .select_related("leave_type")
        .order_by("leave_year", "leave_type__code")
    )
