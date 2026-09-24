import datetime
from types import SimpleNamespace

from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied
from django.db import connection, transaction
from django.test import SimpleTestCase, TestCase, TransactionTestCase
from django.test.utils import CaptureQueriesContext

from administration.test_support import make_employee

from . import domain, guards


def d(iso):
    return datetime.date.fromisoformat(iso)


class CalendarSpanTests(SimpleTestCase):
    def test_single_day_span_is_one(self):
        self.assertEqual(domain.calendar_span(d("2026-03-02"), d("2026-03-02")), 1)

    def test_fourteen_day_span(self):
        self.assertEqual(domain.calendar_span(d("2026-03-02"), d("2026-03-15")), 14)

    def test_fifteen_day_span_at_cap(self):
        self.assertEqual(domain.calendar_span(d("2026-03-02"), d("2026-03-16")), 15)

    def test_sixteen_day_span_over_cap(self):
        self.assertEqual(domain.calendar_span(d("2026-03-02"), d("2026-03-17")), 16)


class CountWorkingDaysTests(SimpleTestCase):
    def test_excludes_weekend_within_range(self):
        # Mon 2026-03-02 .. Fri 2026-03-06: 5 working days, no weekend.
        self.assertEqual(domain.count_working_days(d("2026-03-02"), d("2026-03-06")), 5)

    def test_full_week_including_weekend(self):
        # Mon 2026-03-02 .. Sun 2026-03-08: 7 calendar days, 5 working days.
        self.assertEqual(domain.count_working_days(d("2026-03-02"), d("2026-03-08")), 5)

    def test_weekend_only_span_counts_zero(self):
        # Sat 2026-03-07 .. Sun 2026-03-08.
        self.assertEqual(domain.count_working_days(d("2026-03-07"), d("2026-03-08")), 0)

    def test_single_weekday_counts_one(self):
        self.assertEqual(domain.count_working_days(d("2026-03-02"), d("2026-03-02")), 1)


class PeriodsOverlapTests(SimpleTestCase):
    def test_identical_periods_overlap(self):
        self.assertTrue(domain.periods_overlap(d("2026-03-02"), d("2026-03-06"), d("2026-03-02"), d("2026-03-06")))

    def test_shared_endpoint_overlaps(self):
        # BR-115: overlap is endpoint-inclusive.
        self.assertTrue(domain.periods_overlap(d("2026-03-02"), d("2026-03-06"), d("2026-03-06"), d("2026-03-10")))

    def test_adjacent_non_overlapping_periods(self):
        self.assertFalse(domain.periods_overlap(d("2026-03-02"), d("2026-03-06"), d("2026-03-07"), d("2026-03-10")))

    def test_fully_nested_period_overlaps(self):
        self.assertTrue(domain.periods_overlap(d("2026-03-01"), d("2026-03-10"), d("2026-03-03"), d("2026-03-05")))


class SameLeaveYearTests(SimpleTestCase):
    def test_within_one_calendar_year(self):
        self.assertTrue(domain.same_leave_year(d("2026-03-02"), d("2026-03-06")))

    def test_spanning_year_boundary(self):
        self.assertFalse(domain.same_leave_year(d("2026-12-30"), d("2027-01-02")))


class AvailableBalanceTests(SimpleTestCase):
    def test_available_is_entitlement_minus_consumed(self):
        self.assertEqual(domain.available_balance(20, 5), 15)

    def test_fully_consumed_balance_is_zero(self):
        self.assertEqual(domain.available_balance(20, 20), 0)


class TransitionTableTests(SimpleTestCase):
    def test_pending_can_move_to_any_terminal_or_approved(self):
        for target in ("APPROVED", "REJECTED", "CANCELLED"):
            self.assertTrue(domain.is_transition_allowed("PENDING", target))

    def test_approved_can_only_move_to_cancelled(self):
        self.assertTrue(domain.is_transition_allowed("APPROVED", "CANCELLED"))
        self.assertFalse(domain.is_transition_allowed("APPROVED", "PENDING"))
        self.assertFalse(domain.is_transition_allowed("APPROVED", "REJECTED"))

    def test_rejected_and_cancelled_are_terminal(self):
        for target in ("PENDING", "APPROVED", "REJECTED", "CANCELLED"):
            self.assertFalse(domain.is_transition_allowed("REJECTED", target))
            self.assertFalse(domain.is_transition_allowed("CANCELLED", target))


class PlatformVerificationTests(TransactionTestCase):
    """C-DR-06: empirical evidence that the configured SQLite OPTIONS actually
    take effect (architecture.md §3, §7.2), not just that they are declared.

    Uses TransactionTestCase (not TestCase) because TestCase wraps every test
    in its own outer atomic() block, which would make nested atomic() use a
    SAVEPOINT instead of issuing a fresh BEGIN — hiding the behaviour under test.
    """

    def test_configured_transaction_mode_is_immediate(self):
        self.assertEqual(connection.transaction_mode, "IMMEDIATE")

    def test_entering_atomic_issues_begin_immediate(self):
        with CaptureQueriesContext(connection) as ctx:
            with transaction.atomic():
                pass
        self.assertTrue(
            any(q["sql"].upper().startswith("BEGIN IMMEDIATE") for q in ctx.captured_queries),
            f"Expected a literal BEGIN IMMEDIATE statement; captured: {ctx.captured_queries}",
        )

    def test_all_init_command_pragmas_are_applied(self):
        """All three semicolon-joined PRAGMAs in OPTIONS['init_command'] take
        effect, confirming Django splits and executes the whole string (not
        just the first statement).

        SQLite silently forces journal_mode to 'memory' for an in-memory
        database regardless of what is requested (a SQLite engine limitation,
        not a Django or project misconfiguration); Django's test runner uses
        an in-memory db for sqlite3 unless DATABASES[...]['TEST']['NAME'] is
        set, so that PRAGMA is only checked against 'wal' outside that case.
        """
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA journal_mode")
            journal_mode = cursor.fetchone()[0].lower()
            if connection.is_in_memory_db():
                self.assertEqual(journal_mode, "memory")
            else:
                self.assertEqual(journal_mode, "wal")

            cursor.execute("PRAGMA synchronous")
            self.assertEqual(cursor.fetchone()[0], 1)  # NORMAL

            cursor.execute("PRAGMA foreign_keys")
            self.assertEqual(cursor.fetchone()[0], 1)


class ObjectLevelGuardTests(TestCase):
    """core/guards.py: allow and deny paths for every guard (architecture.md §5.1, §8.1)."""

    def setUp(self):
        self.manager = make_employee("guardmgr", "GD100")
        self.employee = make_employee("guardemp", "GD101", manager=self.manager)
        self.other = make_employee("guardother", "GD102")
        self.hr_user = User.objects.create_user("guardhr", password="x")
        self.hr_user.groups.add(Group.objects.get(name="HR"))
        self.request_stub = SimpleNamespace(employee_id=self.employee.id, employee=self.employee)

    def test_owner_may_act_on_own_request(self):
        guards.assert_owns_request(self.employee, self.request_stub)  # does not raise

    def test_non_owner_is_denied(self):
        with self.assertRaises(PermissionDenied):
            guards.assert_owns_request(self.other, self.request_stub)

    def test_direct_manager_may_decide(self):
        guards.assert_is_direct_manager(self.manager, self.request_stub)  # does not raise

    def test_non_manager_is_denied(self):
        with self.assertRaises(PermissionDenied):
            guards.assert_is_direct_manager(self.other, self.request_stub)

    def test_requester_may_view_activity(self):
        guards.assert_can_view_activity(self.employee.user, self.request_stub)  # does not raise

    def test_manager_may_view_activity(self):
        guards.assert_can_view_activity(self.manager.user, self.request_stub)  # does not raise

    def test_hr_may_view_activity(self):
        guards.assert_can_view_activity(self.hr_user, self.request_stub)  # does not raise

    def test_unrelated_user_is_denied_activity_view(self):
        with self.assertRaises(PermissionDenied):
            guards.assert_can_view_activity(self.other.user, self.request_stub)
