import datetime

from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from administration.models import LeaveType
from administration.services import current_leave_year
from administration.test_support import make_employee
from balances import services as balance_services
from balances.models import LeaveBalance

from . import services, urls as leaverequests_urls
from .models import LeaveRequest


def d(iso):
    return datetime.date.fromisoformat(iso)


class LeaveRequestTestBase(TestCase):
    def setUp(self):
        self.year = current_leave_year()
        self.employee = make_employee("lrtestemp", "LR100")
        self.annual = LeaveType.objects.get(code="ANNUAL")
        self.unpaid = LeaveType.objects.get(code="UNPAID")
        LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.annual, leave_year=self.year,
            entitlement_days=20, consumed_days=0,
        )


class LeaveYearRuleTests(LeaveRequestTestBase):
    """C-DR-03: a request outside the configured leave year is rejected with a named rule."""

    def test_request_outside_current_leave_year_is_rejected(self):
        other_year = self.year + 1
        start = d(f"{other_year}-03-02")  # a Monday
        end = d(f"{other_year}-03-04")
        violations = services.validate_submission(self.employee, self.unpaid, start, end, "test")
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].rule_id, "C-DR-03")


class ValidateSubmissionMultipleViolationsTests(LeaveRequestTestBase):
    """FR-032: every applicable violation is returned, not just the first."""

    def test_overlapping_oversized_underfunded_request_reports_every_violation(self):
        services.submit_request(self.employee, self.annual, d("2026-03-02"), d("2026-03-06"), "existing")
        balance = LeaveBalance.objects.get(employee=self.employee, leave_type=self.annual, leave_year=self.year)
        balance_services.adjust_consumed(balance, new_consumed_days=19, acting_user=self.employee.user, note="setup")

        violations = services.validate_submission(
            self.employee, self.annual, d("2026-03-04"), d("2026-03-25"), "too much"
        )
        rule_ids = {v.rule_id for v in violations}
        self.assertIn("BR-103", rule_ids)  # exceeds 15 calendar days
        self.assertIn("BR-115", rule_ids)  # overlaps the existing pending request
        self.assertIn("BR-112", rule_ids)  # insufficient balance
        self.assertEqual(len(violations), 3)


class SubmitRequestTests(LeaveRequestTestBase):
    def test_valid_submission_is_always_pending(self):
        request = services.submit_request(self.employee, self.annual, d("2026-03-02"), d("2026-03-06"), "vacation")
        self.assertEqual(request.status, LeaveRequest.PENDING)

    def test_invalid_submission_raises_and_creates_nothing(self):
        with self.assertRaises(services.RuleViolationError):
            services.submit_request(self.employee, self.annual, d("2026-03-06"), d("2026-03-02"), "bad")
        self.assertEqual(LeaveRequest.objects.count(), 0)


class CancelRequestTests(LeaveRequestTestBase):
    def test_pending_request_can_always_be_cancelled(self):
        request = services.submit_request(self.employee, self.annual, d("2026-03-02"), d("2026-03-06"), "vacation")
        services.cancel_request(request, self.employee)
        request.refresh_from_db()
        self.assertEqual(request.status, LeaveRequest.CANCELLED)
        self.assertIsNotNone(request.cancelled_at)

    def test_approved_request_before_start_date_can_be_cancelled_and_restores_balance(self):
        future_start = datetime.date.today() + datetime.timedelta(days=30)
        while future_start.weekday() >= 5:
            future_start += datetime.timedelta(days=1)
        future_end = future_start + datetime.timedelta(days=2)

        request = services.submit_request(self.employee, self.annual, future_start, future_end, "vacation")
        balance = LeaveBalance.objects.get(employee=self.employee, leave_type=self.annual, leave_year=self.year)
        balance_services.consume(balance, request.working_days, self.employee.user, note="simulated approval", leave_request=request)
        request.status = LeaveRequest.APPROVED
        request.save(update_fields=["status"])
        balance.refresh_from_db()
        consumed_after_approval = balance.consumed_days
        self.assertGreater(consumed_after_approval, 0)

        services.cancel_request(request, self.employee)

        request.refresh_from_db()
        balance.refresh_from_db()
        self.assertEqual(request.status, LeaveRequest.CANCELLED)
        self.assertEqual(balance.consumed_days, 0)

    def test_approved_request_on_or_after_start_date_cannot_be_cancelled(self):
        # A fixed past weekday within the current leave year (2026-01-05 is a Monday),
        # so start_date <= today() holds regardless of which day this test runs on.
        past_date = d(f"{self.year}-01-05")
        request = services.submit_request(self.employee, self.annual, past_date, past_date, "past day")
        request.status = LeaveRequest.APPROVED
        request.save(update_fields=["status"])

        with self.assertRaises(services.RuleViolationError) as ctx:
            services.cancel_request(request, self.employee)
        self.assertEqual(ctx.exception.violations[0].rule_id, "BR-125")

        request.refresh_from_db()
        self.assertEqual(request.status, LeaveRequest.APPROVED)


class NoEditOrResubmitRouteTests(TestCase):
    """DoD: no edit/resubmit route exists for a leave request."""

    def test_only_list_create_and_cancel_routes_exist(self):
        names = {p.name for p in leaverequests_urls.urlpatterns}
        self.assertEqual(names, {"list", "create", "cancel"})

    def test_no_edit_or_resubmit_url_name_resolves(self):
        for name in ("edit", "update", "resubmit"):
            with self.assertRaises(NoReverseMatch):
                reverse(f"leaverequests:{name}", args=[1])
