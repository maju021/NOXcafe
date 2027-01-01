import uuid
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from tenants.models import Cafe, Branch
from catalog.models import Product

class InventoryPolicy(models.Model):
    cafe = models.OneToOneField(Cafe, on_delete=models.CASCADE, related_name="inventory_policy")
    consume_on_order = models.BooleanField(default=True)
    allow_negative_stock = models.BooleanField(default=False)

class Ingredient(models.Model):
    class Unit(models.TextChoices):
        GRAM = "g", "گرم"
        MILLILITER = "ml", "میلی‌لیتر"
        UNIT = "unit", "عدد"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="ingredients")
    name = models.CharField(max_length=120)
    base_unit = models.CharField(max_length=8, choices=Unit.choices)
    minimum_quantity = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0"))
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("cafe", "name"), name="uq_ingredient_cafe_name")]

    def __str__(self):
        return self.name

class StockLocation(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="stock_locations")
    name = models.CharField(max_length=100)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("branch", "name"), name="uq_stock_location_branch_name")]

    def __str__(self):
        return f"{self.branch.name} / {self.name}"

class StockBalance(models.Model):
    location = models.ForeignKey(StockLocation, on_delete=models.PROTECT, related_name="balances")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="balances")
    quantity = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0"))
    average_cost_toman = models.DecimalField(max_digits=16, decimal_places=4, default=Decimal("0"))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("location", "ingredient"), name="uq_stock_balance_location_ingredient")]

class RecipeItem(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="recipe_items")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="recipe_items")
    quantity = models.DecimalField(max_digits=14, decimal_places=3)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("product", "ingredient"), name="uq_recipe_product_ingredient"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="ck_recipe_quantity_positive"),
        ]

class InventoryMovement(models.Model):
    class Kind(models.TextChoices):
        PURCHASE = "purchase", "ورود خرید"
        CONSUMPTION = "consumption", "مصرف"
        ADJUSTMENT = "adjustment", "اصلاح"
        REVERSAL = "reversal", "برگشت"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    location = models.ForeignKey(StockLocation, on_delete=models.PROTECT, related_name="movements")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="movements")
    kind = models.CharField(max_length=16, choices=Kind.choices)
    quantity_delta = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost_toman = models.DecimalField(max_digits=16, decimal_places=4, default=Decimal("0"))
    reference_key = models.CharField(max_length=160, unique=True)
    note = models.CharField(max_length=240, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [models.CheckConstraint(condition=~Q(quantity_delta=0), name="ck_inventory_movement_nonzero")]

    def save(self, *args, **kwargs):
        if self.pk and InventoryMovement.objects.filter(pk=self.pk).exists():
            raise ValidationError("گردش انبار قابل ویرایش نیست؛ سند اصلاحی ثبت کنید.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("گردش انبار قابل حذف نیست؛ سند برگشت ثبت کنید.")
