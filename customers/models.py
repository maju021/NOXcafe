from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from tenants.models import Cafe
from orders.models import Order

class CustomerProfile(models.Model):
    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="customers")
    full_name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=20)
    sms_consent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("cafe", "phone"), name="uq_customer_cafe_phone")]
        indexes = [models.Index(fields=("cafe", "phone"))]

    def __str__(self):
        return self.full_name or self.phone

class LoyaltyProgram(models.Model):
    cafe = models.OneToOneField(Cafe, on_delete=models.CASCADE, related_name="loyalty_program")
    toman_per_point = models.PositiveIntegerField(default=10000)
    is_active = models.BooleanField(default=False)

class LoyaltyAccount(models.Model):
    customer = models.OneToOneField(CustomerProfile, on_delete=models.CASCADE, related_name="loyalty_account")
    points_balance = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

class LoyaltyLedger(models.Model):
    customer = models.ForeignKey(CustomerProfile, on_delete=models.PROTECT, related_name="loyalty_entries")
    delta_points = models.IntegerField()
    event_type = models.CharField(max_length=32)
    reference_key = models.CharField(max_length=160, unique=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk and LoyaltyLedger.objects.filter(pk=self.pk).exists():
            raise ValidationError("دفتر امتیاز قابل ویرایش نیست.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("دفتر امتیاز قابل حذف نیست.")

class Discount(models.Model):
    class Kind(models.TextChoices):
        PERCENT = "percent", "درصدی"
        FIXED = "fixed", "مبلغ ثابت"

    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="discounts")
    code = models.CharField(max_length=40)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    value = models.PositiveBigIntegerField()
    max_redemptions = models.PositiveIntegerField(null=True, blank=True)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("cafe", "code"), name="uq_discount_cafe_code")]

class DiscountRedemption(models.Model):
    discount = models.ForeignKey(Discount, on_delete=models.PROTECT, related_name="redemptions")
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="discount_redemption")
    customer = models.ForeignKey(CustomerProfile, null=True, blank=True, on_delete=models.PROTECT)
    amount_toman = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
