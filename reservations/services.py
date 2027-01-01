from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from tenants.models import Branch
from .models import Reservation, ReservationEvent, BusinessHours, BusinessClosure
from tables.models import CafeTable

@transaction.atomic
def create_reservation(*, cafe, branch_id, guest_name, guest_phone, party_size, starts_at, ends_at, customer_note=""):
    if not guest_name.strip() or not guest_phone.strip():
        raise ValidationError("نام و شماره تماس الزامی است.")
    if type(party_size) is not int or not 1 <= party_size <= 30:
        raise ValidationError("تعداد مهمان باید بین ۱ تا ۳۰ نفر باشد.")
    if timezone.is_naive(starts_at) or timezone.is_naive(ends_at) or ends_at <= starts_at:
        raise ValidationError("بازه زمانی رزرو معتبر نیست.")
    if starts_at <= timezone.now():
        raise ValidationError("زمان رزرو باید در آینده باشد.")
    branch = Branch.objects.select_related("cafe").get(pk=branch_id, cafe=cafe, is_active=True)
    try:
        zone = ZoneInfo(cafe.timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValidationError("منطقه زمانی کافه معتبر نیست.") from exc
    local_start = timezone.localtime(starts_at, zone)
    local_end = timezone.localtime(ends_at, zone)
    if local_start.date() != local_end.date():
        raise ValidationError("رزرو شبانه در نسخه فعلی پشتیبانی نمی‌شود.")
    if BusinessClosure.objects.filter(branch=branch, date=local_start.date()).exists():
        raise ValidationError("این شعبه در تاریخ انتخاب‌شده تعطیل است.")
    hours = BusinessHours.objects.filter(branch=branch, weekday=local_start.weekday(), is_closed=False)
    if not hours.filter(opens_at__lte=local_start.time(), closes_at__gte=local_end.time()).exists():
        raise ValidationError("بازه انتخاب‌شده خارج از ساعات کاری شعبه است.")
    reservation = Reservation.objects.create(
        cafe=cafe, branch=branch, guest_name=guest_name.strip()[:120],
        guest_phone=guest_phone.strip()[:20], party_size=party_size,
        starts_at=starts_at, ends_at=ends_at, customer_note=customer_note[:500],
    )
    ReservationEvent.objects.create(reservation=reservation, from_status="", to_status=Reservation.Status.PENDING)
    return reservation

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
