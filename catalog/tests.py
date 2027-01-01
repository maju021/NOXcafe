from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Cafe, Branch
from .models import Category, Product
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
