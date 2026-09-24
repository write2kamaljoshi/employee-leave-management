"""Shared employee-fixture helper for tests across apps (not used by production code)."""
import datetime

from django.contrib.auth.models import User

from .models import Employee


def make_employee(username, code, manager=None, joining_date=None):
    user = User.objects.create_user(username, password="x")
    return Employee.objects.create(
        user=user,
        employee_code=code,
        first_name="A",
        last_name="B",
        department="Eng",
        joining_date=joining_date or datetime.date(2024, 1, 1),
        manager=manager,
    )
