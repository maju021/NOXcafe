import uuid
from django.conf import settings
from django.db import models
from tenants.models import Cafe, Branch
from catalog.models import Product

class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "جدید"
        PREPARING = "preparing", "در حال آماده‌سازی"
        READY = "ready", "آماده"
        DELIVERED = "delivered", "تحویل‌شده"
        CANCELLED = "cancelled", "لغوشده"

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", "پرداخت‌نشده"
        PARTIAL = "partial", "پرداخت ناقص"
        PAID = "paid", "پرداخت‌شده"
        REFUNDED = "refunded", "برگشت‌خورده"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cafe = models.ForeignKey(Cafe, on_delete=models.PROTECT, related_name="orders")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="orders")
    order_number = models.PositiveIntegerField()
    idempotency_key = models.CharField(max_length=100)
    request_fingerprint = models.CharField(max_length=64, default="0" * 64, editable=False)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    payment_status = models.CharField(max_length=12, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    guest_name = models.CharField(max_length=120, blank=True)
    guest_phone = models.CharField(max_length=20, blank=True)
    table_label = models.CharField(max_length=40, blank=True)
    subtotal_toman = models.PositiveBigIntegerField(default=0)
    discount_toman = models.PositiveBigIntegerField(default=0)
    total_toman = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=("cafe", "idempotency_key"), name="uq_order_cafe_idempotency"),
            models.UniqueConstraint(fields=("branch", "order_number"), name="uq_order_branch_number"),
        ]
        indexes = [models.Index(fields=("branch", "status", "created_at"))]

    def __str__(self):
        return f"{self.branch.name} / #{self.order_number}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="items")
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL, related_name="order_items")
    product_name_snapshot = models.CharField(max_length=140)
    unit_price_toman = models.PositiveBigIntegerField()
    quantity = models.PositiveSmallIntegerField()
    line_total_toman = models.PositiveBigIntegerField()

class OrderEvent(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="events")
    from_status = models.CharField(max_length=16, blank=True)
    to_status = models.CharField(max_length=16)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
