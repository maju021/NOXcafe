from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from .models import CustomerProfile, LoyaltyProgram, LoyaltyAccount, LoyaltyLedger, Discount, DiscountRedemption
from orders.models import Order

@transaction.atomic
def get_or_create_customer(cafe, phone, full_name=""):
    phone = phone.strip()
    if not phone:
        raise ValidationError("شماره تماس مشتری الزامی است.")
    customer, _ = CustomerProfile.objects.get_or_create(
        cafe=cafe, phone=phone, defaults={"full_name": full_name[:120]},
    )
    if full_name and not customer.full_name:
        customer.full_name = full_name[:120]
        customer.save(update_fields=("full_name",))
    return customer

@transaction.atomic
def award_order_points(order_id, customer_id, reference_key, actor=None):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != Order.Status.DELIVERED or order.payment_status != Order.PaymentStatus.PAID:
        raise ValidationError("امتیاز فقط پس از تحویل و تسویه کامل سفارش تعلق می‌گیرد.")
    customer = CustomerProfile.objects.get(pk=customer_id, cafe=order.cafe)
    program = LoyaltyProgram.objects.filter(cafe=order.cafe, is_active=True).first()
    if not program or program.toman_per_point <= 0:
        raise ValidationError("باشگاه مشتریان فعال نیست.")
    existing = LoyaltyLedger.objects.filter(reference_key=reference_key).first()
    if existing:
        if existing.customer_id != customer.pk:
            raise ValidationError("کلید امتیاز قبلاً برای مشتری دیگری استفاده شده است.")
        return existing, False
    points = order.total_toman // program.toman_per_point
    if points <= 0:
        return None, False
    account, _ = LoyaltyAccount.objects.get_or_create(customer=customer)
    account = LoyaltyAccount.objects.select_for_update().get(pk=account.pk)
    ledger = LoyaltyLedger.objects.create(
        customer=customer, delta_points=points, event_type="order_earned",
        reference_key=reference_key, actor=actor,
    )
    account.points_balance += points
    account.save(update_fields=("points_balance", "updated_at"))
    return ledger, True

@transaction.atomic
def redeem_discount(*, order_id, code, customer_id=None):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.payment_status != Order.PaymentStatus.UNPAID:
        raise ValidationError("تخفیف فقط پیش از ثبت پرداخت قابل اعمال است.")
    if order.discount_toman or hasattr(order, "discount_redemption"):
        raise ValidationError("برای این سفارش قبلاً تخفیف ثبت شده است.")
    discount = Discount.objects.select_for_update().filter(cafe=order.cafe, code=code.strip(), is_active=True).first()
    if not discount:
        raise ValidationError("کد تخفیف معتبر نیست.")
    now = timezone.now()
    if discount.starts_at and now < discount.starts_at:
        raise ValidationError("کد تخفیف هنوز فعال نشده است.")
    if discount.ends_at and now >= discount.ends_at:
        raise ValidationError("اعتبار کد تخفیف پایان یافته است.")
    if discount.max_redemptions is not None and discount.redemptions.count() >= discount.max_redemptions:
        raise ValidationError("ظرفیت استفاده از کد تخفیف تکمیل شده است.")
    customer = None
    if customer_id:
        customer = CustomerProfile.objects.get(pk=customer_id, cafe=order.cafe)
    if discount.kind == Discount.Kind.PERCENT:
        if not 1 <= discount.value <= 100:
            raise ValidationError("درصد تخفیف نامعتبر است.")
        amount = order.subtotal_toman * discount.value // 100
    else:
        amount = min(discount.value, order.subtotal_toman)
    if amount <= 0:
        raise ValidationError("مبلغ تخفیف باید بیشتر از صفر باشد.")
    DiscountRedemption.objects.create(discount=discount, order=order, customer=customer, amount_toman=amount)
    order.discount_toman = amount
    order.total_toman = order.subtotal_toman - amount
    order.save(update_fields=("discount_toman", "total_toman", "updated_at"))
    return amount
