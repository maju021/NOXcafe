from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum, Case, When, F, IntegerField
from django.utils import timezone
from orders.models import Order
from .models import CashShift, CustomerPayment, CashMovement, CashAdjustment

@transaction.atomic
def open_cash_shift(branch, actor, opening_float_toman=0):
    if opening_float_toman < 0:
        raise ValidationError("موجودی افتتاحیه نامعتبر است.")
    if CashShift.objects.select_for_update().filter(branch=branch, closed_at__isnull=True).exists():
        raise ValidationError("برای این شعبه شیفت صندوق باز وجود دارد.")
    return CashShift.objects.create(branch=branch, opened_by=actor, opening_float_toman=opening_float_toman)

@transaction.atomic
def record_payment(*, order_id, actor, amount_toman, method, idempotency_key):
    if amount_toman <= 0 or not idempotency_key:
        raise ValidationError("مبلغ یا کلید پرداخت نامعتبر است.")
    order = Order.objects.select_for_update().get(pk=order_id)
    existing = CustomerPayment.objects.filter(order=order, idempotency_key=idempotency_key).first()
    if existing:
        if existing.amount_toman != amount_toman or existing.method != method:
            raise ValidationError("کلید پرداخت برای درخواست دیگری استفاده شده است.")
        return existing, False
    if order.status == Order.Status.CANCELLED:
        raise ValidationError("برای سفارش لغوشده پرداخت ثبت نمی‌شود.")
    shift = CashShift.objects.select_for_update().filter(branch=order.branch, closed_at__isnull=True).first()
    if shift is None:
        raise ValidationError("ابتدا باید شیفت صندوق شعبه باز شود.")
    paid = order.payments.aggregate(total=Sum("amount_toman"))["total"] or 0
    if amount_toman > order.total_toman - paid:
        raise ValidationError("مبلغ پرداخت از مانده سفارش بیشتر است.")
    payment = CustomerPayment.objects.create(
        order=order, shift=shift, amount_toman=amount_toman,
        method=method, idempotency_key=idempotency_key, recorded_by=actor,
    )
    CashMovement.objects.create(
        shift=shift, payment=payment, direction=CashMovement.Direction.IN,
        method=method, amount_toman=amount_toman, reference_key=f"payment:{payment.pk}",
    )
    paid += amount_toman
    order.payment_status = Order.PaymentStatus.PAID if paid == order.total_toman else Order.PaymentStatus.PARTIAL
    order.save(update_fields=("payment_status", "updated_at"))
    return payment, True

@transaction.atomic
def add_cash_adjustment(*, shift_id, actor, direction, method, amount_toman, reason):
    shift = CashShift.objects.select_for_update().get(pk=shift_id, closed_at__isnull=True)
    if amount_toman <= 0 or not reason.strip():
        raise ValidationError("مبلغ و دلیل اصلاح باید معتبر باشند.")
    return CashAdjustment.objects.create(
        shift=shift, actor=actor, direction=direction, method=method,
        amount_toman=amount_toman, reason=reason[:240],
    )

@transaction.atomic
def close_cash_shift(*, shift_id, actor, counted_cash_toman, counted_card_toman):
    shift = CashShift.objects.select_for_update().get(pk=shift_id, closed_at__isnull=True)
    if counted_cash_toman < 0 or counted_card_toman < 0:
        raise ValidationError("مبلغ شمارش‌شده نامعتبر است.")
    movements = shift.movements.values("method", "direction").annotate(
        total=Sum("amount_toman")
    )
    totals = {"cash": 0, "card_terminal": 0}
    for row in movements:
        sign = 1 if row["direction"] == CashMovement.Direction.IN else -1
        totals[row["method"]] += sign * row["total"]
    adjustments = shift.adjustments.values("method", "direction").annotate(total=Sum("amount_toman"))
    for row in adjustments:
        sign = 1 if row["direction"] == CashMovement.Direction.IN else -1
        totals[row["method"]] += sign * row["total"]
    expected_cash = shift.opening_float_toman + totals["cash"]
    shift.expected_cash_toman = max(expected_cash, 0)
    shift.expected_card_toman = max(totals["card_terminal"], 0)
    shift.counted_cash_toman = counted_cash_toman
    shift.counted_card_toman = counted_card_toman
    shift.closed_by = actor
    shift.closed_at = timezone.now()
    shift.save(update_fields=("expected_cash_toman", "expected_card_toman", "counted_cash_toman",
                              "counted_card_toman", "closed_by", "closed_at"))
    return shift
