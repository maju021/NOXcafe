from django.test import TestCase
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from tenants.models import Cafe, Branch
from catalog.models import Product
from orders.services import create_order
from .models import CashShift, CustomerPayment
from .services import open_cash_shift, record_payment, close_cash_shift

class PaymentTests(TestCase):
    def setUp(self):
        cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        self.branch = Branch.objects.create(cafe=cafe, name="Main", code="main")
        self.user = get_user_model().objects.create_user(phone="09123456789", password="Strong-test-password-2027")
        product = Product.objects.create(cafe=cafe, name="Coffee", slug="coffee", price_toman=100000)
        self.order, _ = create_order(cafe=cafe, branch_id=self.branch.pk, idempotency_key="order-1",
                                     items=[{"product_id": product.pk, "quantity": 1}])
        self.shift = open_cash_shift(self.branch, self.user, 50000)

    def test_payment_is_idempotent_and_updates_order(self):
        args = {"order_id": self.order.pk, "actor": self.user, "amount_toman": 100000,
                "method": CustomerPayment.Method.CASH, "idempotency_key": "pay-1"}
        payment, created = record_payment(**args)
        duplicate, created_again = record_payment(**args)
        self.assertTrue(created)
        self.assertFalse(created_again)
        self.assertEqual(payment.pk, duplicate.pk)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_status, "paid")

    def test_overpayment_is_rejected(self):
        with self.assertRaises(ValidationError):
            record_payment(order_id=self.order.pk, actor=self.user, amount_toman=100001,
                           method=CustomerPayment.Method.CASH, idempotency_key="pay-over")

    def test_shift_closing_calculates_expected_cash(self):
        record_payment(order_id=self.order.pk, actor=self.user, amount_toman=100000,
                       method=CustomerPayment.Method.CASH, idempotency_key="pay-close")
        closed = close_cash_shift(shift_id=self.shift.pk, actor=self.user,
                                  counted_cash_toman=150000, counted_card_toman=0)
        self.assertEqual(closed.expected_cash_toman, 150000)
        self.assertIsNotNone(closed.closed_at)
