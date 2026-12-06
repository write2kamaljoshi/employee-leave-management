from django.contrib.auth.models import Group, User
from django.http import HttpResponse
from django.test import RequestFactory, TestCase

from .decorators import role_required
from .helpers import current_employee


class RoleRequiredDecoratorTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.manager_group, _ = Group.objects.get_or_create(name="MANAGER")
        self.manager_user = User.objects.create_user("mgr", password="x")
        self.manager_user.groups.add(self.manager_group)
        self.plain_user = User.objects.create_user("plain", password="x")

    def test_allows_user_in_required_group(self):
        @role_required("MANAGER")
        def view(request):
            return HttpResponse("ok")

        request = self.factory.get("/")
        request.user = self.manager_user
        response = view(request)
        self.assertEqual(response.status_code, 200)

    def test_denies_user_not_in_required_group(self):
        from django.core.exceptions import PermissionDenied

        @role_required("MANAGER")
        def view(request):
            return HttpResponse("ok")

        request = self.factory.get("/")
        request.user = self.plain_user
        with self.assertRaises(PermissionDenied):
            view(request)


class LoginFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("bob", password="Passw0rd!123")

    def test_login_page_loads(self):
        response = self.client.get("/login/")
        self.assertEqual(response.status_code, 200)

    def test_valid_login_redirects_to_home(self):
        response = self.client.post(
            "/login/", {"username": "bob", "password": "Passw0rd!123"}
        )
        self.assertRedirects(response, "/")

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_home_shows_roles_and_employee(self):
        self.client.login(username="bob", password="Passw0rd!123")
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Welcome, bob")


class CurrentEmployeeHelperTests(TestCase):
    def test_returns_none_when_no_employee_profile(self):
        user = User.objects.create_user("noemp", password="x")
        self.assertIsNone(current_employee(user))
