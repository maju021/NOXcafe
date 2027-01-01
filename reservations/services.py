from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from .models import Reservation, ReservationEvent
from tables.models import CafeTable

@transaction.atomic
def approve_reservation(reservation_id, table_id, actor=None):
    reservation = Reservation.objects.select_for_update().get(pk=reservation_id)
    if reservation.status != Reservation.Status.PENDING:
        raise ValidationError("فقط رزروهای در انتظار قابل تأیید هستند.")
    table = CafeTable.objects.select_for_update().get(pk=table_id, branch=reservation.branch, is_active=True)
    if table.capacity < reservation.party_size:
        raise ValidationError("ظرفیت میز برای تعداد مهمانان کافی نیست.")
    conflict = Reservation.objects.filter(
        table=table, status=Reservation.Status.APPROVED,
        starts_at__lt=reservation.ends_at, ends_at__gt=reservation.starts_at,
    ).exclude(pk=reservation.pk).exists()
    if conflict:
        raise ValidationError("این میز در بازه زمانی انتخاب‌شده رزرو است.")
    previous = reservation.status
    reservation.table = table
    reservation.status = Reservation.Status.APPROVED
    reservation.save(update_fields=("table", "status"))
    ReservationEvent.objects.create(
        reservation=reservation, from_status=previous,
        to_status=Reservation.Status.APPROVED, actor=actor,
    )
    return reservation

@transaction.atomic
def reject_reservation(reservation_id, actor=None, note=""):
    reservation = Reservation.objects.select_for_update().get(pk=reservation_id)
    if reservation.status != Reservation.Status.PENDING:
        raise ValidationError("فقط رزروهای در انتظار قابل رد هستند.")
    reservation.status = Reservation.Status.REJECTED
    reservation.save(update_fields=("status",))
    ReservationEvent.objects.create(
        reservation=reservation, from_status=Reservation.Status.PENDING,
        to_status=Reservation.Status.REJECTED, actor=actor, note=note[:240],
    )
    return reservation
