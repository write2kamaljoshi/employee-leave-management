"""Single write path for LeaveBalance / LeaveBalanceMovement (AD-05).

No other code in the project may write LeaveBalance.consumed_days or
entitlement_days outside of this module.
"""
from django.db import transaction

from administration.models import LeaveType

from .models import LeaveBalance, LeaveBalanceMovement


def initialise_balances(employee, leave_year, acting_user):
    """Create balance rows for the employee's requires_balance leave types (FR-021).

    Unpaid Leave has requires_balance=False and gets no row (FR-023).
    Idempotent: existing rows for (employee, leave_type, leave_year) are left alone.
    """
    created = []
    for leave_type in LeaveType.objects.filter(requires_balance=True, is_active=True):
        balance, was_created = LeaveBalance.objects.get_or_create(
            employee=employee,
            leave_type=leave_type,
            leave_year=leave_year,
            defaults={"entitlement_days": leave_type.annual_entitlement_days, "consumed_days": 0},
        )
        if was_created:
            LeaveBalanceMovement.objects.create(
                balance=balance,
                movement_type="INITIAL",
                days_delta=0,
                balance_before=0,
                balance_after=0,
                acting_user=acting_user,
                note="Initial balance for leave year.",
            )
            created.append(balance)
    return created


def apply_movement(balance, movement_type, days_delta, acting_user, note="", leave_request=None):
    """Move consumed_days by -days_delta and record the ledger row (§6.6).

    days_delta is signed: negative consumes, positive restores, so that
    SUM(days_delta) * -1 == consumed_days holds across CONSUME/RESTORE/ADJUST.
    """
    with transaction.atomic():
        locked = LeaveBalance.objects.select_for_update().get(pk=balance.pk)
        before = locked.consumed_days
        after = before - days_delta
        locked.consumed_days = after
        locked.full_clean()
        locked.save(update_fields=["consumed_days"])
        movement = LeaveBalanceMovement.objects.create(
            balance=locked,
            leave_request=leave_request,
            movement_type=movement_type,
            days_delta=days_delta,
            balance_before=before,
            balance_after=after,
            acting_user=acting_user,
            note=note,
        )
    return movement


def consume(balance, days, acting_user, note="", leave_request=None):
    """FR-026: approval consumes days from the balance."""
    return apply_movement(balance, "CONSUME", -days, acting_user, note=note, leave_request=leave_request)


def restore(balance, days, acting_user, note="", leave_request=None):
    """FR-027: cancellation of an approved request restores days."""
    return apply_movement(balance, "RESTORE", days, acting_user, note=note, leave_request=leave_request)


def adjust_consumed(balance, new_consumed_days, acting_user, note):
    """HR correction of consumed_days (FR-024). note is mandatory."""
    if not note:
        raise ValueError("An adjustment note is required.")
    days_delta = balance.consumed_days - new_consumed_days
    return apply_movement(balance, "ADJUST", days_delta, acting_user, note=note)


def adjust_entitlement(balance, new_entitlement_days, acting_user, note):
    """HR correction of entitlement_days (FR-024, C-DR-02). note is mandatory.

    Unlike adjust_consumed, this does not move consumed_days and so sits
    outside the days_delta ledger invariant; balance_before/balance_after
    record the entitlement value change instead.
    """
    if not note:
        raise ValueError("An adjustment note is required.")
    with transaction.atomic():
        locked = LeaveBalance.objects.select_for_update().get(pk=balance.pk)
        before = locked.entitlement_days
        locked.entitlement_days = new_entitlement_days
        locked.full_clean()
        locked.save(update_fields=["entitlement_days"])
        movement = LeaveBalanceMovement.objects.create(
            balance=locked,
            movement_type="ADJUST",
            days_delta=0,
            balance_before=before,
            balance_after=new_entitlement_days,
            acting_user=acting_user,
            note=note,
        )
    return movement


def adjust_balance(employee, leave_type, leave_year, field, new_value, acting_user, note):
    """HR entry point (FR-024). field is "entitlement" or "consumed" (C-DR-02)."""
    balance = LeaveBalance.objects.get(employee=employee, leave_type=leave_type, leave_year=leave_year)
    if field == "entitlement":
        return adjust_entitlement(balance, new_value, acting_user, note)
    if field == "consumed":
        return adjust_consumed(balance, new_value, acting_user, note)
    raise ValueError(f"Unknown adjustment field: {field!r}")
