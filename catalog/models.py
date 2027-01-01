import uuid
from django.db import models
from tenants.models import Cafe, Branch

class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110)
    description = models.CharField(max_length=240, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("sort_order", "name")
        constraints = [models.UniqueConstraint(fields=("cafe", "slug"), name="uq_category_cafe_slug")]

    def __str__(self):
        return self.name

class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="products")
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.PROTECT, related_name="products")
    name = models.CharField(max_length=140)
    slug = models.SlugField(max_length=150)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="catalog/products/%Y/%m/", blank=True)
    price_toman = models.PositiveBigIntegerField()
    is_active = models.BooleanField(default=True)
    is_available = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("sort_order", "name")
        constraints = [models.UniqueConstraint(fields=("cafe", "slug"), name="uq_product_cafe_slug")]
        indexes = [models.Index(fields=("cafe", "is_active", "is_available"))]

    def __str__(self):
        return self.name

class ProductBranchAvailability(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="branch_settings")
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="product_settings")
    is_available = models.BooleanField(default=True)
    price_override_toman = models.PositiveBigIntegerField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("product", "branch"), name="uq_product_branch_setting")]
