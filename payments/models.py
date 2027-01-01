from django.conf import settings
from django.db import models
from django.db.models import Q
from django.core.exceptions import ValidationError
from tenants.models import Branch
from orders.models import Order

class CashShift(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="cash_shifts")
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="opened_cash_shifts")
    opening_float_toman = models.PositiveBigIntegerField(default=0)
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="closed_cash_shifts")
    expected_cash_toman = models.PositiveBigIntegerField(null=True, blank=True)
    counted_cash_toman = models.PositiveBigIntegerField(null=True, blank=True)
    expected_card_toman = models.PositiveBigIntegerField(null=True, blank=True)
    counted_card_toman = models.PositiveBigIntegerField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("branch",), condition=Q(closed_at__isnull=True), name="uq_branch_open_cash_shift")]

class CustomerPayment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "نقدی"
        CARD = "card_terminal", "کارت‌خوان"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    shift = models.ForeignKey(CashShift, on_delete=models.PROTECT, related_name="payments")
    amount_toman = models.PositiveBigIntegerField()
    method = models.CharField(max_length=16, choices=Method.choices)
    idempotency_key = models.CharField(max_length=100)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("order", "idempotency_key"), name="uq_payment_order_idempotency"),
            models.CheckConstraint(condition=Q(amount_toman__gt=0), name="ck_payment_amount_positive"),
        ]

    def save(self, *args, **kwargs):
        if self.pk and CustomerPayment.objects.filter(pk=self.pk).exists():
            raise ValidationError("پرداخت ثبت‌شده قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("پرداخت ثبت‌شده قابل حذف نیست؛ سند اصلاحی ثبت کنید.")

class CashMovement(models.Model):
    class Direction(models.TextChoices):
        IN = "in", "دریافت"
        OUT = "out", "پرداخت"

    shift = models.ForeignKey(CashShift, on_delete=models.PROTECT, related_name="movements")
    payment = models.OneToOneField(CustomerPayment, null=True, blank=True, on_delete=models.PROTECT, related_name="cash_movement")
    direction = models.CharField(max_length=3, choices=Direction.choices)
    method = models.CharField(max_length=16, choices=CustomerPayment.Method.choices)
    amount_toman = models.PositiveBigIntegerField()
    reference_key = models.CharField(max_length=120, unique=True)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and CashMovement.objects.filter(pk=self.pk).exists():
            raise ValidationError("گردش صندوق قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("گردش صندوق قابل حذف نیست؛ سند اصلاحی ثبت کنید.")

class CashAdjustment(models.Model):
    shift = models.ForeignKey(CashShift, on_delete=models.PROTECT, related_name="adjustments")
    direction = models.CharField(max_length=3, choices=CashMovement.Direction.choices)
    method = models.CharField(max_length=16, choices=CustomerPayment.Method.choices)
    amount_toman = models.PositiveBigIntegerField()
    reason = models.CharField(max_length=240)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and CashAdjustment.objects.filter(pk=self.pk).exists():
            raise ValidationError("سند اصلاح صندوق قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("سند اصلاح صندوق قابل حذف نیست.")
