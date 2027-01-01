from django.test import TestCase, RequestFactory, override_settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from .models import Cafe, Role, CafeMembership, TenantDomain
from .middleware import TenantResolutionMiddleware
from .services import require_active_membership

class TenantAccessTests(TestCase):
    def setUp(self):
        self.cafe_a = Cafe.objects.create(name="Cafe A", slug="cafe-a", status=Cafe.Status.ACTIVE)
        self.cafe_b = Cafe.objects.create(name="Cafe B", slug="cafe-b", status=Cafe.Status.ACTIVE)
        self.user = get_user_model().objects.create_user(phone="09123456789", password="Strong-test-password-2027")
        self.role = Role.objects.create(cafe=self.cafe_a, name="Manager", code="manager", permissions=["orders.view"])
        self.membership = CafeMembership.objects.create(
            cafe=self.cafe_a, user=self.user, role=self.role, status=CafeMembership.Status.ACTIVE
        )

    def test_membership_is_scoped_to_its_cafe(self):
        self.assertEqual(require_active_membership(self.user, self.cafe_a), self.membership)
        with self.assertRaises(PermissionDenied):
            require_active_membership(self.user, self.cafe_b)

    def test_permission_is_required(self):
        with self.assertRaises(PermissionDenied):
            require_active_membership(self.user, self.cafe_a, "orders.delete")

    @override_settings(ALLOWED_HOSTS=["a.example.test"])
    def test_only_verified_active_domain_resolves(self):
        TenantDomain.objects.create(cafe=self.cafe_a, hostname="a.example.test", is_verified=False)
        request = RequestFactory().get("/", HTTP_HOST="a.example.test")
        TenantResolutionMiddleware(lambda _r: None).process_request(request)
        self.assertIsNone(request.cafe)
        TenantDomain.objects.filter(hostname="a.example.test").update(is_verified=True)
        request = RequestFactory().get("/", HTTP_HOST="a.example.test")
        TenantResolutionMiddleware(lambda _r: None).process_request(request)
        self.assertEqual(request.cafe, self.cafe_a)
