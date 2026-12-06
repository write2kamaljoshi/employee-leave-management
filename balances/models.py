from django.conf import settings
from django.db import models

from administration.models import Employee, LeaveType


class LeaveBalance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT)
    leave_year = models.IntegerField()
    entitlement_days = models.PositiveIntegerField()
    consumed_days = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "leave_type", "leave_year"],
                name="uniq_balance_employee_type_year",
            ),
            models.CheckConstraint(
                condition=models.Q(consumed_days__lte=models.F("entitlement_days")),
                name="balance_consumed_not_over_entitlement",
            ),
        ]

    def __str__(self):
        return f"{self.employee} / {self.leave_type} / {self.leave_year}: {self.consumed_days}/{self.entitlement_days}"


class LeaveBalanceMovement(models.Model):
    MOVEMENT_TYPES = [
        ("INITIAL", "Initial"),
        ("CONSUME", "Consume"),
        ("RESTORE", "Restore"),
        ("ADJUST", "Adjust"),
    ]

    balance = models.ForeignKey(LeaveBalance, on_delete=models.PROTECT, related_name="movements")
    leave_request = models.ForeignKey(
        "leaverequests.LeaveRequest", null=True, blank=True, on_delete=models.PROTECT, related_name="movements"
    )
    movement_type = models.CharField(max_length=12, choices=MOVEMENT_TYPES)
    days_delta = models.IntegerField()
    balance_before = models.IntegerField()
    balance_after = models.IntegerField()
    acting_user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        indexes = [models.Index(fields=["balance", "created_at"])]

    def __str__(self):
        return f"{self.movement_type} {self.days_delta:+d} on balance #{self.balance_id}"
