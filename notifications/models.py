from django.conf import settings
from django.db import models
from django.db.models import Q
from tenants.models import Cafe
from customers.models import CustomerProfile

class InAppNotification(models.Model):
    class Kind(models.TextChoices):
        INFO = "info", "اطلاع‌رسانی"
        ORDER = "order", "سفارش"
        RESERVATION = "reservation", "رزرو"
        SUBSCRIPTION = "subscription", "اشتراک"
        INVENTORY = "inventory", "انبار"

    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="notifications")
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cafe_notifications")
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.INFO)
    title = models.CharField(max_length=140)
    body = models.CharField(max_length=500)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("recipient", "read_at", "created_at"))]

class SMSOutbox(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "در صف"
        SENT = "sent", "ارسال‌شده"
        FAILED = "failed", "ناموفق"

    customer = models.ForeignKey(CustomerProfile, on_delete=models.PROTECT, related_name="sms_messages")
    phone_snapshot = models.CharField(max_length=20)
    body = models.CharField(max_length=500)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    idempotency_key = models.CharField(max_length=160, unique=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    provider_reference = models.CharField(max_length=120, blank=True)
    last_error = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("created_at",)
        constraints = [models.CheckConstraint(condition=Q(attempts__lte=5), name="ck_sms_attempt_limit")]
