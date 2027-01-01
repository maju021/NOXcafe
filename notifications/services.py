from typing import Protocol
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from .models import InAppNotification, SMSOutbox

class SMSProvider(Protocol):
    def send(self, phone: str, message: str) -> str:
        """Send one message and return the provider's reference identifier."""

@transaction.atomic
def create_notification(*, cafe, recipient, title, body, kind=InAppNotification.Kind.INFO):
    if not recipient.is_authenticated or len(title) > 140 or len(body) > 500:
        raise ValidationError("اطلاعات اعلان معتبر نیست.")
    return InAppNotification.objects.create(cafe=cafe, recipient=recipient, title=title, body=body, kind=kind)

@transaction.atomic
def queue_customer_sms(*, customer, body, idempotency_key):
    if not customer.sms_consent:
        raise ValidationError("مشتری رضایت دریافت پیامک را ثبت نکرده است.")
    if not body.strip() or len(body) > 500 or not idempotency_key:
        raise ValidationError("متن پیامک یا کلید یکتا معتبر نیست.")
    existing = SMSOutbox.objects.filter(idempotency_key=idempotency_key).first()
    if existing:
        if existing.customer_id != customer.pk or existing.body != body:
            raise ValidationError("کلید پیامک برای درخواست دیگری استفاده شده است.")
        return existing, False
    return SMSOutbox.objects.create(
        customer=customer, phone_snapshot=customer.phone, body=body,
        idempotency_key=idempotency_key,
    ), True

@transaction.atomic
def dispatch_sms(delivery_id, provider: SMSProvider):
    delivery = SMSOutbox.objects.select_for_update().get(pk=delivery_id)
    if delivery.status != SMSOutbox.Status.QUEUED:
        return delivery
    if delivery.attempts >= 5:
        delivery.status = SMSOutbox.Status.FAILED
        delivery.last_error = "retry_limit_reached"
        delivery.save(update_fields=("status", "last_error"))
        return delivery
    delivery.attempts += 1
    try:
        reference = provider.send(delivery.phone_snapshot, delivery.body)
        delivery.status = SMSOutbox.Status.SENT
        delivery.provider_reference = str(reference)[:120]
        delivery.sent_at = timezone.now()
        delivery.last_error = ""
    except Exception as exc:
        delivery.last_error = str(exc)[:240]
        if delivery.attempts >= 5:
            delivery.status = SMSOutbox.Status.FAILED
    delivery.save(update_fields=("attempts", "status", "provider_reference", "sent_at", "last_error"))
    return delivery
