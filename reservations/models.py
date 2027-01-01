import uuid
from django.conf import settings
from django.db import models
from django.db.models import Q
from tenants.models import Cafe, Branch
from tables.models import CafeTable

class BusinessHours(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="business_hours")
    weekday = models.PositiveSmallIntegerField()
    opens_at = models.TimeField()
    closes_at = models.TimeField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ("weekday", "opens_at")
        constraints = [models.CheckConstraint(condition=Q(weekday__gte=0) & Q(weekday__lte=6), name="ck_hours_weekday_range")]

class BusinessClosure(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="closures")
    date = models.DateField()
    reason = models.CharField(max_length=160, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("branch", "date"), name="uq_branch_closure_date")]

class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار تأیید"
        APPROVED = "approved", "تأییدشده"
        REJECTED = "rejected", "ردشده"
        CANCELLED = "cancelled", "لغوشده"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cafe = models.ForeignKey(Cafe, on_delete=models.PROTECT, related_name="reservations")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="reservations")
    table = models.ForeignKey(CafeTable, null=True, blank=True, on_delete=models.PROTECT, related_name="reservations")
    guest_name = models.CharField(max_length=120)
    guest_phone = models.CharField(max_length=20)
    party_size = models.PositiveSmallIntegerField()
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    customer_note = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("starts_at",)
        constraints = [
            models.CheckConstraint(condition=Q(ends_at__gt=models.F("starts_at")), name="ck_reservation_positive_duration"),
            models.CheckConstraint(condition=Q(party_size__gte=1), name="ck_reservation_party_positive"),
        ]
        indexes = [models.Index(fields=("branch", "starts_at", "status"))]

class ReservationEvent(models.Model):
    reservation = models.ForeignKey(Reservation, on_delete=models.PROTECT, related_name="events")
    from_status = models.CharField(max_length=12, blank=True)
    to_status = models.CharField(max_length=12)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
