from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Cafe, Branch
from .models import Category, Product, ProductBranchAvailability
from .services import create_product, products_for_branch

class CatalogTests(TestCase):
    def setUp(self):
        self.cafe = Cafe.objects.create(name="Cafe A", slug="cafe-a")
        self.other = Cafe.objects.create(name="Cafe B", slug="cafe-b")
        self.branch = Branch.objects.create(cafe=self.cafe, name="Main", code="main")
        self.category = Category.objects.create(cafe=self.cafe, name="Coffee", slug="coffee")

    def test_product_rejects_foreign_category(self):
        foreign = Category.objects.create(cafe=self.other, name="Tea", slug="tea")
        with self.assertRaises(ValidationError):
            create_product(cafe=self.cafe, name="Tea", slug="tea", price_toman=100, category=foreign)

    def test_product_price_is_integer_toman(self):
        product = create_product(cafe=self.cafe, name="Espresso", slug="espresso", price_toman=85000, category=self.category)
        self.assertEqual(product.price_toman, 85000)
        self.assertEqual(products_for_branch(self.cafe, self.branch).count(), 1)


from datetime import timedelta
from django.urls import reverse
from django.utils import timezone
from subscriptions.models import Plan, CafeSubscription
from orders.models import Order

class PublicMenuTests(TestCase):
    def setUp(self):
        self.cafe = Cafe.objects.create(name="Cafe Public", slug="cafe-public", status=Cafe.Status.ACTIVE)
        self.branch = Branch.objects.create(cafe=self.cafe, name="Main", code="main")
        self.product = Product.objects.create(cafe=self.cafe, name="Latte", slug="latte", price_toman=120000)

    def test_menu_is_public_and_read_only_without_active_order_entitlement(self):
        response = self.client.get(reverse("catalog:public_menu", args=[self.cafe.slug, self.branch.code]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Latte")
        self.assertContains(response, "ثبت سفارش آنلاین فعلاً فعال نیست")

    def test_guest_can_submit_order_with_active_entitlement(self):
        plan = Plan.objects.create(code="online", name="Online", price_toman=100000, duration_days=30)
        now = timezone.now()
        CafeSubscription.objects.create(
            cafe=self.cafe, plan=plan, status=CafeSubscription.Status.ACTIVE,
            price_snapshot_toman=100000, duration_snapshot_days=30,
            entitlements_snapshot={"features.online_orders": True},
            starts_at=now - timedelta(minutes=1), ends_at=now + timedelta(days=30),
        )
        response = self.client.post(
            reverse("catalog:public_menu", args=[self.cafe.slug, self.branch.code]),
            {"idempotency_key": "public-order-1", f"qty_{self.product.pk}": "2",
             "guest_name": "Guest", "guest_phone": "09123456789", "table_label": "4"},
        )
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(cafe=self.cafe)
        self.assertEqual(order.total_toman, 240000)
        self.assertEqual(order.guest_phone, "09123456789")

    def test_expired_subscription_cannot_accept_orders(self):
        response = self.client.post(
            reverse("catalog:public_menu", args=[self.cafe.slug, self.branch.code]),
            {"idempotency_key": "no-sub-order", f"qty_{self.product.pk}": "1"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Order.objects.filter(cafe=self.cafe).exists())

    def test_order_uses_branch_price_override(self):
        ProductBranchAvailability.objects.create(
            product=self.product, branch=self.branch, is_available=True, price_override_toman=95000
        )
        from orders.services import create_order
        order, _ = create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="branch-price",
            items=[{"product_id": self.product.pk, "quantity": 2}])
        self.assertEqual(order.total_toman, 190000)
        self.assertEqual(order.items.get().unit_price_toman, 95000)

    def test_menu_qr_returns_png(self):
        response = self.client.get(reverse("catalog:public_menu_qr", args=[self.cafe.slug, self.branch.code]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(response.content.startswith(b"\\x89PNG"))
