from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.test import TestCase

from balances.models import LeaveBalance

from .models import Employee, LeaveType
from .test_support import make_employee


class ReferenceDataSeedTests(TestCase):
    """BR-010 to BR-014: the four leave types, seeded via migration, not manual entry."""

    def test_four_leave_types_seeded_with_correct_entitlements(self):
        expected = {
            "ANNUAL": (20, True),
            "SICK": (10, True),
            "CASUAL": (5, True),
            "UNPAID": (0, False),
        }
        self.assertEqual(LeaveType.objects.count(), 4)
        for code, (entitlement, requires_balance) in expected.items():
            lt = LeaveType.objects.get(code=code)
            self.assertEqual(lt.annual_entitlement_days, entitlement)
            self.assertEqual(lt.requires_balance, requires_balance)

    def test_four_role_groups_seeded(self):
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            {"EMPLOYEE", "MANAGER", "HR", "SYSADMIN"},
        )


class EmployeeCreationTriggersBalanceInitTests(TestCase):
    """C-DR-01: creating an Employee through Django Admin initialises balances."""

    def setUp(self):
        self.admin_user = User.objects.create_superuser("sysadmin1", password="Passw0rd!123")
        self.client.login(username="sysadmin1", password="Passw0rd!123")

    def test_creating_employee_via_user_inline_initialises_balances(self):
        response = self.client.post(
            "/admin/auth/user/add/",
            {
                "username": "newhire",
                "password1": "Passw0rd!123",
                "password2": "Passw0rd!123",
                "employee-TOTAL_FORMS": "1",
                "employee-INITIAL_FORMS": "0",
                "employee-MIN_NUM_FORMS": "0",
                "employee-MAX_NUM_FORMS": "1",
                "employee-0-employee_code": "E900",
                "employee-0-first_name": "New",
                "employee-0-last_name": "Hire",
                "employee-0-department": "Eng",
                "employee-0-joining_date": "2026-01-15",
                "employee-0-is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 302, response.content[:2000])
        employee = Employee.objects.get(employee_code="E900")
        balances = LeaveBalance.objects.filter(employee=employee)
        self.assertEqual(
            set(balances.values_list("leave_type__code", flat=True)),
            {"ANNUAL", "SICK", "CASUAL"},
        )
        movement = balances.get(leave_type__code="ANNUAL").movements.get()
        self.assertEqual(movement.acting_user, self.admin_user)
        self.assertEqual(movement.movement_type, "INITIAL")


class EmployeeModelTests(TestCase):
    def test_employee_cannot_be_own_manager(self):
        employee = make_employee("selfmgr", "E100")
        employee.manager_id = employee.id
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                employee.save()

    def test_manager_self_reference_allows_hierarchy(self):
        manager = make_employee("mgr1", "E101")
        report = make_employee("rep1", "E102", manager=manager)
        self.assertEqual(report.manager, manager)
        self.assertIn(report, manager.direct_reports.all())
