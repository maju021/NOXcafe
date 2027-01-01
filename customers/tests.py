from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Cafe, Branch
from catalog.models import Product
from orders.models import Order
from orders.services import create_order, transition_order
from .models import CustomerProfile, LoyaltyProgram, LoyaltyAccount, Discount
from .services import get_or_create_customer, award_order_points, redeem_discount

class CustomerTests(TestCase):
    def setUp(self):
        self.cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        self.branch = Branch.objects.create(cafe=self.cafe, name="Main", code="main")
        self.product = Product.objects.create(cafe=self.cafe, name="Coffee", slug="coffee", price_toman=100000)
        self.customer = get_or_create_customer(self.cafe, "09123456789", "Guest")

    def test_loyalty_points_awarded_only_after_paid_delivery(self):
        order, _ = create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="order-loyalty",
            items=[{"product_id": self.product.pk, "quantity": 2}])
        with self.assertRaises(ValidationError):
            award_order_points(order.pk, self.customer.pk, "loyalty:order-1")
        LoyaltyProgram.objects.create(cafe=self.cafe, toman_per_point=10000, is_active=True)
        order.status = Order.Status.DELIVERED
        order.payment_status = Order.PaymentStatus.PAID
        order.save()
        ledger, created = award_order_points(order.pk, self.customer.pk, "loyalty:order-1")
        self.assertTrue(created)
        self.assertEqual(ledger.delta_points, 20)
        self.assertEqual(LoyaltyAccount.objects.get(customer=self.customer).points_balance, 20)

    def test_discount_cannot_be_used_across_tenants(self):
        order, _ = create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="order-discount",
            items=[{"product_id": self.product.pk, "quantity": 1}])
        other = Cafe.objects.create(name="Other", slug="other")
        Discount.objects.create(cafe=other, code="SAVE10", kind=Discount.Kind.PERCENT, value=10)
        with self.assertRaises(ValidationError):
            redeem_discount(order_id=order.pk, code="SAVE10", customer_id=self.customer.pk)

    def test_discount_updates_order_total(self):
        order, _ = create_order(cafe=self.cafe, branch_id=self.branch.pk, idempotency_key="order-discount-2",
            items=[{"product_id": self.product.pk, "quantity": 1}])
        Discount.objects.create(cafe=self.cafe, code="SAVE10", kind=Discount.Kind.PERCENT, value=10)
        amount = redeem_discount(order_id=order.pk, code="SAVE10", customer_id=self.customer.pk)
        order.refresh_from_db()
        self.assertEqual(amount, 10000)
        self.assertEqual(order.total_toman, 90000)
