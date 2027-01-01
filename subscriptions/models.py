import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from tenants.models import Cafe

class Plan(models.Model):
    class Code(models.TextChoices):
        BASIC = "basic", "پایه"
        STANDARD = "standard", "متوسط"
        PROFESSIONAL = "professional", "حرفه‌ای"

    code = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=80)
    price_toman = models.PositiveBigIntegerField()
    duration_days = models.PositiveSmallIntegerField()
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("sort_order", "price_toman")

    def __str__(self):
        return self.name

class PlanEntitlement(models.Model):
    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="entitlements")
    key = models.CharField(max_length=100)
    value = models.JSONField(default=dict)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("plan", "key"), name="uq_plan_entitlement_key")]

class CafeSubscription(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending_payment", "در انتظار پرداخت"
        ACTIVE = "active", "فعال"
        EXPIRED = "expired", "منقضی"
        SUSPENDED = "suspended", "تعلیق‌شده"
        CANCELLED = "cancelled", "لغوشده"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cafe = models.ForeignKey(Cafe, on_delete=models.PROTECT, related_name="subscriptions")
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name="subscriptions")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    price_snapshot_toman = models.PositiveBigIntegerField()
    duration_snapshot_days = models.PositiveSmallIntegerField()
    entitlements_snapshot = models.JSONField(default=dict)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("cafe", "status", "ends_at"))]

    @property
    def is_current(self):
        now = timezone.now()
        return self.status == self.Status.ACTIVE and self.starts_at and self.ends_at and self.starts_at <= now < self.ends_at

class SubscriptionPayment(models.Model):
    class Method(models.TextChoices):
        IN_PERSON = "in_person", "حضوری"
        CARD_TRANSFER = "card_transfer", "کارت‌به‌کارت"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"

    subscription = models.ForeignKey(CafeSubscription, on_delete=models.PROTECT, related_name="payments")
    amount_toman = models.PositiveBigIntegerField()
    method = models.CharField(max_length=20, choices=Method.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    tracking_code = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class SubscriptionEvent(models.Model):
    subscription = models.ForeignKey(CafeSubscription, on_delete=models.PROTECT, related_name="events")
    event_type = models.CharField(max_length=40)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
