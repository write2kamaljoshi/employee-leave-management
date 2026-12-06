from django.conf import settings
from django.db import models


class Employee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="employee"
    )
    employee_code = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    department = models.CharField(max_length=80)
    joining_date = models.DateField()
    manager = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="direct_reports",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(manager__isnull=True) | ~models.Q(manager=models.F("id")),
                name="employee_manager_not_self",
            )
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.employee_code})"


class LeaveType(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=60)
    annual_entitlement_days = models.PositiveIntegerField()
    requires_balance = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    max_consecutive_calendar_days = models.PositiveIntegerField(default=15)

    def __str__(self):
        return self.name


class SystemSetting(models.Model):
    key = models.CharField(max_length=60, unique=True)
    value = models.CharField(max_length=255)
    description = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.key
