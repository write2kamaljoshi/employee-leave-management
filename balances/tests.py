import datetime

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase

from administration.models import Employee, LeaveType

from . import services
from .models import LeaveBalance, LeaveBalanceMovement


def make_employee(username, code):
    user = User.objects.create_user(username, password="x")
    return Employee.objects.create(
        user=user,
        employee_code=code,
        first_name="A",
        last_name="B",
        department="Eng",
        joining_date=datetime.date(2024, 1, 1),
    )


class InitialiseBalancesTests(TestCase):
    def setUp(self):
        self.hr_user = User.objects.create_user("hr", password="x")
        self.employee = make_employee("emp1", "E200")

    def test_initialises_balances_for_types_requiring_balance_only(self):
        services.initialise_balances(self.employee, 2026, self.hr_user)
        codes = set(
            LeaveBalance.objects.filter(employee=self.employee, leave_year=2026)
            .values_list("leave_type__code", flat=True)
        )
        self.assertEqual(codes, {"ANNUAL", "SICK", "CASUAL"})

    def test_entitlement_snapshotted_from_leave_type(self):
        services.initialise_balances(self.employee, 2026, self.hr_user)
        annual = LeaveBalance.objects.get(
            employee=self.employee, leave_type__code="ANNUAL", leave_year=2026
        )
        self.assertEqual(annual.entitlement_days, 20)
        self.assertEqual(annual.consumed_days, 0)

    def test_creates_one_initial_movement_per_balance(self):
        services.initialise_balances(self.employee, 2026, self.hr_user)
        annual = LeaveBalance.objects.get(employee=self.employee, leave_type__code="ANNUAL", leave_year=2026)
        movements = LeaveBalanceMovement.objects.filter(balance=annual)
        self.assertEqual(movements.count(), 1)
        self.assertEqual(movements.first().movement_type, "INITIAL")

    def test_is_idempotent(self):
        services.initialise_balances(self.employee, 2026, self.hr_user)
        services.initialise_balances(self.employee, 2026, self.hr_user)
        self.assertEqual(LeaveBalance.objects.filter(employee=self.employee, leave_year=2026).count(), 3)


class LeaveBalanceCheckConstraintTests(TestCase):
    def setUp(self):
        self.employee = make_employee("emp2", "E201")
        self.leave_type = LeaveType.objects.get(code="ANNUAL")

    def test_consumed_cannot_exceed_entitlement(self):
        balance = LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type, leave_year=2026,
            entitlement_days=20, consumed_days=20,
        )
        balance.consumed_days = 21
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                balance.save()


class ApplyMovementTests(TestCase):
    def setUp(self):
        self.hr_user = User.objects.create_user("hr2", password="x")
        self.employee = make_employee("emp3", "E202")
        self.leave_type = LeaveType.objects.get(code="ANNUAL")
        self.balance = LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type, leave_year=2026,
            entitlement_days=20, consumed_days=0,
        )

    def test_consume_increases_consumed_days(self):
        services.consume(self.balance, 5, self.hr_user)
        self.balance.refresh_from_db()
        self.assertEqual(self.balance.consumed_days, 5)

    def test_restore_decreases_consumed_days(self):
        services.consume(self.balance, 5, self.hr_user)
        services.restore(self.balance, 2, self.hr_user)
        self.balance.refresh_from_db()
        self.assertEqual(self.balance.consumed_days, 3)

    def test_consume_beyond_entitlement_is_rejected(self):
        with self.assertRaises(Exception):
            services.consume(self.balance, 25, self.hr_user)

    def test_adjust_consumed_requires_note(self):
        with self.assertRaises(ValueError):
            services.adjust_balance(self.employee, self.leave_type, 2026, "consumed", 3, self.hr_user, "")

    def test_adjust_consumed_with_note(self):
        services.adjust_balance(
            self.employee, self.leave_type, 2026, "consumed", 3, self.hr_user, "Correction: manual leave taken in Q1."
        )
        self.balance.refresh_from_db()
        self.assertEqual(self.balance.consumed_days, 3)

    def test_adjust_entitlement_below_consumed_days_is_rejected(self):
        services.consume(self.balance, 10, self.hr_user)
        with self.assertRaises(Exception):
            services.adjust_balance(
                self.employee, self.leave_type, 2026, "entitlement", 5, self.hr_user, "Too low."
            )

    def test_adjust_entitlement_with_note(self):
        services.adjust_balance(
            self.employee, self.leave_type, 2026, "entitlement", 12, self.hr_user,
            "Mid-year joiner: pro-rated entitlement.",
        )
        self.balance.refresh_from_db()
        self.assertEqual(self.balance.entitlement_days, 12)
        self.assertEqual(self.balance.consumed_days, 0)

    def test_reconciliation_sum_of_deltas_matches_consumed_days(self):
        services.consume(self.balance, 5, self.hr_user)
        services.consume(self.balance, 3, self.hr_user)
        services.restore(self.balance, 1, self.hr_user)
        services.adjust_balance(
            self.employee, self.leave_type, 2026, "consumed", 6, self.hr_user, "HR correction."
        )
        self.balance.refresh_from_db()
        total_delta = sum(
            LeaveBalanceMovement.objects.filter(balance=self.balance)
            .exclude(movement_type="INITIAL")
            .values_list("days_delta", flat=True)
        )
        self.assertEqual(total_delta * -1, self.balance.consumed_days)
