from django.test import TestCase
from django.contrib.auth import get_user_model


class UserModelTests(TestCase):
    def test_user_can_be_created_with_phone(self):
        user = get_user_model().objects.create_user(
            phone="09123456789", password="A-strong-test-password-2027"
        )
        self.assertEqual(user.phone, "09123456789")
        self.assertTrue(user.check_password("A-strong-test-password-2027"))
        self.assertFalse(user.is_staff)

    def test_superuser_flags_are_set(self):
        user = get_user_model().objects.create_superuser(
            phone="09123456780", password="A-strong-test-password-2027"
        )
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)


from django.urls import reverse
from tenants.models import Cafe, Role, CafeMembership

class DashboardAccessTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            phone="09123456781", password="Strong-test-password-2027", display_name="Manager"
        )
        self.cafe = Cafe.objects.create(name="My Cafe", slug="my-cafe", status=Cafe.Status.ACTIVE)
        self.role = Role.objects.create(cafe=self.cafe, name="مدیر", code="manager")
        CafeMembership.objects.create(
            cafe=self.cafe, user=self.user, role=self.role, status=CafeMembership.Status.ACTIVE
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_dashboard_shows_only_active_memberships_after_login(self):
        self.client.login(phone="09123456781", password="Strong-test-password-2027")
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "My Cafe")
