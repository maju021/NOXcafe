from datetime import timedelta
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.utils import timezone
from .models import PlanEntitlement, CafeSubscription, SubscriptionPayment, SubscriptionEvent

@transaction.atomic
def create_subscription(cafe, plan):
    if not plan.is_active:
        raise ValidationError("این پلن در حال حاضر قابل خرید نیست.")
    entitlements = {item.key: item.value for item in PlanEntitlement.objects.filter(plan=plan)}
    return CafeSubscription.objects.create(
        cafe=cafe, plan=plan, price_snapshot_toman=plan.price_toman,
        duration_snapshot_days=plan.duration_days, entitlements_snapshot=entitlements,
    )

@transaction.atomic
def approve_subscription_payment(payment_id, reviewer):
    payment = SubscriptionPayment.objects.select_for_update().select_related("subscription").get(pk=payment_id)
    if payment.status != SubscriptionPayment.Status.PENDING:
        raise ValidationError("این پرداخت قبلاً بررسی شده است.")
    subscription = CafeSubscription.objects.select_for_update().get(pk=payment.subscription_id)
    if payment.amount_toman != subscription.price_snapshot_toman:
        raise ValidationError("مبلغ پرداخت با مبلغ ثبت‌شده اشتراک یکسان نیست.")
    payment.status = SubscriptionPayment.Status.APPROVED
    payment.reviewed_by = reviewer
    payment.reviewed_at = timezone.now()
    payment.save(update_fields=("status", "reviewed_by", "reviewed_at"))
    now = timezone.now()
    start = max(now, subscription.ends_at) if subscription.status == CafeSubscription.Status.ACTIVE and subscription.ends_at and subscription.ends_at > now else now
    subscription.starts_at = start
    subscription.ends_at = start + timedelta(days=subscription.duration_snapshot_days)
    subscription.status = CafeSubscription.Status.ACTIVE
    subscription.save(update_fields=("starts_at", "ends_at", "status"))
    SubscriptionEvent.objects.create(subscription=subscription, event_type="payment_approved", actor=reviewer)
    return subscription

def require_entitlement(cafe, key):
    subscription = CafeSubscription.objects.filter(cafe=cafe, status=CafeSubscription.Status.ACTIVE).order_by("-ends_at").first()
    if not subscription or not subscription.is_current:
        raise PermissionDenied("اشتراک فعال وجود ندارد.")
    value = subscription.entitlements_snapshot.get(key)
    if value is None or value is False:
        raise PermissionDenied("این قابلیت در پلن فعلی فعال نیست.")
    return value
