from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Cafe, Branch
from catalog.models import Product
from .models import Order
from .services import create_order, transition_order

class OrderServiceTests(TestCase):
    def setUp(self):
        self.cafe = Cafe.objects.create(name="Cafe A", slug="cafe-a", status=Cafe.Status.ACTIVE)
        self.other = Cafe.objects.create(name="Cafe B", slug="cafe-b", status=Cafe.Status.ACTIVE)
        self.branch = Branch.objects.create(cafe=self.cafe, name="Main", code="main")
        self.product = Product.objects.create(cafe=self.cafe, name="Espresso", slug="espresso", price_toman=85000)

    def test_order_snapshots_price_and_is_idempotent(self):
        payload = {"cafe": self.cafe, "branch_id": self.branch.pk, "idempotency_key": "request-001",
                   "items": [{"product_id": self.product.pk, "quantity": 2}]}
        order, created = create_order(**payload)
        self.assertTrue(created)
        self.product.price_toman = 99000
        self.product.save()
        duplicate, created_again = create_order(**payload)
        self.assertFalse(created_again)
        self.assertEqual(order.pk, duplicate.pk)
        self.assertEqual(order.total_toman, 170000)
        self.assertEqual(order.items.get().unit_price_toman, 85000)

    def test_reusing_key_with_different_payload_is_rejected(self):
        create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="same-key",
                     items=[{"product_id": self.product.pk, "quantity": 1}])
        with self.assertRaises(ValidationError):
            create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="same-key",
                         items=[{"product_id": self.product.pk, "quantity": 2}])

    def test_cross_tenant_product_is_rejected(self):
        foreign = Product.objects.create(cafe=self.other, name="Tea", slug="tea", price_toman=50000)
        with self.assertRaises(ValidationError):
            create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="bad-001",
                         items=[{"product_id": foreign.pk, "quantity": 1}])

    def test_order_status_transition_is_validated(self):
        order, _ = create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="state-001",
                                items=[{"product_id": self.product.pk, "quantity": 1}])
        transition_order(order.pk, Order.Status.PREPARING)
        with self.assertRaises(ValidationError):
            transition_order(order.pk, Order.Status.DELIVERED)
