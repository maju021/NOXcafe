from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError, PermissionDenied
from tenants.models import Cafe
from .models import Plan, PlanEntitlement, SubscriptionPayment, CafeSubscription
from .services import create_subscription, approve_subscription_payment, require_entitlement

class SubscriptionTests(TestCase):
    def setUp(self):
        self.cafe = Cafe.objects.create(name="Cafe", slug="cafe", status=Cafe.Status.ACTIVE)
        self.admin = get_user_model().objects.create_superuser(phone="09123456780", password="Strong-test-password-2027")
        self.plan = Plan.objects.create(code="basic", name="پایه", price_toman=5_000_000, duration_days=180)
        PlanEntitlement.objects.create(plan=self.plan, key="branches.max_count", value=1)

    def test_subscription_snapshots_plan_terms(self):
        sub = create_subscription(self.cafe, self.plan)
        self.plan.price_toman = 9_000_000
        self.plan.save()
        self.assertEqual(sub.price_snapshot_toman, 5_000_000)
        self.assertEqual(sub.entitlements_snapshot["branches.max_count"], 1)

    def test_payment_approval_activates_subscription_once(self):
        sub = create_subscription(self.cafe, self.plan)
        payment = SubscriptionPayment.objects.create(subscription=sub, amount_toman=5_000_000, method="in_person")
        active = approve_subscription_payment(payment.pk, self.admin)
        self.assertEqual(active.status, CafeSubscription.Status.ACTIVE)
        with self.assertRaises(ValidationError):
            approve_subscription_payment(payment.pk, self.admin)

    def test_entitlement_requires_active_subscription(self):
        with self.assertRaises(PermissionDenied):
            require_entitlement(self.cafe, "branches.max_count")
