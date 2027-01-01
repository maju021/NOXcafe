from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Cafe, Branch
from .models import Ingredient, StockLocation, InventoryMovement
from .services import record_stock_movement

class InventoryTests(TestCase):
    def setUp(self):
        cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        branch = Branch.objects.create(cafe=cafe, name="Main", code="main")
        self.location = StockLocation.objects.create(branch=branch, name="Main stock")
        self.ingredient = Ingredient.objects.create(cafe=cafe, name="Coffee beans", base_unit="g")

    def test_weighted_average_and_idempotency(self):
        args = {"location_id": self.location.pk, "ingredient_id": self.ingredient.pk,
                "kind": InventoryMovement.Kind.PURCHASE, "quantity_delta": "100",
                "unit_cost_toman": "10", "reference_key": "purchase-1"}
        _, created = record_stock_movement(**args)
        _, duplicate = record_stock_movement(**args)
        self.assertTrue(created)
        self.assertFalse(duplicate)
        from .models import StockBalance
        balance = StockBalance.objects.get(location=self.location, ingredient=self.ingredient)
        self.assertEqual(balance.quantity, Decimal("100"))
        self.assertEqual(balance.average_cost_toman, Decimal("10.0000"))

    def test_negative_stock_is_rejected_by_default(self):
        with self.assertRaises(ValidationError):
            record_stock_movement(location_id=self.location.pk, ingredient_id=self.ingredient.pk,
                kind=InventoryMovement.Kind.CONSUMPTION, quantity_delta="-1", reference_key="consume-1")

    def test_ledger_cannot_be_deleted(self):
        movement, _ = record_stock_movement(location_id=self.location.pk, ingredient_id=self.ingredient.pk,
            kind=InventoryMovement.Kind.PURCHASE, quantity_delta="10", unit_cost_toman="2", reference_key="purchase-2")
        with self.assertRaises(ValidationError):
            movement.delete()


    def test_order_consumes_recipe_and_cancellation_reverses_it(self):
        from catalog.models import Product
        from orders.services import create_order, transition_order
        from orders.models import Order
        from .models import RecipeItem, StockBalance
        product = Product.objects.create(cafe=self.location.branch.cafe, name="Latte", slug="latte", price_toman=100000)
        RecipeItem.objects.create(product=product, ingredient=self.ingredient, quantity=Decimal("10"))
        record_stock_movement(location_id=self.location.pk, ingredient_id=self.ingredient.pk,
            kind=InventoryMovement.Kind.PURCHASE, quantity_delta="100", unit_cost_toman="5",
            reference_key="stock-for-latte")
        order, _ = create_order(cafe=self.location.branch.cafe, branch_id=self.location.branch_id,
            idempotency_key="latte-order", items=[{"product_id": product.pk, "quantity": 2}])
        balance = StockBalance.objects.get(location=self.location, ingredient=self.ingredient)
        self.assertEqual(balance.quantity, Decimal("80"))
        transition_order(order.pk, Order.Status.CANCELLED)
        balance.refresh_from_db()
        self.assertEqual(balance.quantity, Decimal("100"))
