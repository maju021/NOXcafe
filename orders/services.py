import hashlib
import json
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max
from .models import Order, OrderItem, OrderEvent
from catalog.models import Product, ProductBranchAvailability
from tenants.models import Branch

ALLOWED_TRANSITIONS = {
    Order.Status.NEW: {Order.Status.PREPARING, Order.Status.CANCELLED},
    Order.Status.PREPARING: {Order.Status.READY, Order.Status.CANCELLED},
    Order.Status.READY: {Order.Status.DELIVERED, Order.Status.CANCELLED},
    Order.Status.DELIVERED: set(),
    Order.Status.CANCELLED: set(),
}

def create_order(*, cafe, branch_id, idempotency_key, items, guest_name="", guest_phone="", table_label=""):
    if not idempotency_key or len(idempotency_key) > 100:
        raise ValidationError("کلید یکتای سفارش معتبر نیست.")
    if not items:
        raise ValidationError("سفارش باید حداقل یک قلم داشته باشد.")
    normalized = {
        "branch_id": str(branch_id),
        "items": sorted(
            [{"product_id": str(item.get("product_id")), "quantity": item.get("quantity")} for item in items],
            key=lambda item: item["product_id"],
        ),
        "guest_name": guest_name[:120],
        "guest_phone": guest_phone[:20],
        "table_label": table_label[:40],
    }
    fingerprint = hashlib.sha256(json.dumps(normalized, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    existing = Order.objects.filter(cafe=cafe, idempotency_key=idempotency_key).first()
    if existing:
        if existing.request_fingerprint != fingerprint:
            raise ValidationError("این کلید سفارش قبلاً برای درخواست دیگری استفاده شده است.")
        return existing, False
    try:
        with transaction.atomic():
            branch = Branch.objects.select_for_update().get(pk=branch_id, cafe=cafe, is_active=True)
            product_ids = [item.get("product_id") for item in items]
            if len(product_ids) != len(set(product_ids)):
                raise ValidationError("هر محصول باید در یک قلم با تعداد مشخص ثبت شود.")
            products = {
                product.pk: product for product in Product.objects.select_for_update().filter(
                    cafe=cafe, pk__in=product_ids, is_active=True, is_available=True
                )
            }
            if len(products) != len(product_ids):
                raise ValidationError("یک یا چند محصول نامعتبر یا ناموجود است.")
            configured_ids = set(ProductBranchAvailability.objects.filter(
                product_id__in=product_ids
            ).values_list("product_id", flat=True))
            branch_settings = {
                setting.product_id: setting
                for setting in ProductBranchAvailability.objects.filter(branch=branch, product_id__in=product_ids)
            }
            for product_id in product_ids:
                setting = branch_settings.get(product_id)
                if product_id in configured_ids and (setting is None or not setting.is_available):
                    raise ValidationError("این محصول در شعبه انتخاب‌شده قابل سفارش نیست.")
            for item in items:
                if type(item.get("quantity")) is not int or not 1 <= item["quantity"] <= 99:
                    raise ValidationError("تعداد هر محصول باید بین ۱ تا ۹۹ باشد.")
            last_number = Order.objects.filter(branch=branch).aggregate(value=Max("order_number"))["value"] or 0
            order = Order.objects.create(
                cafe=cafe, branch=branch, order_number=last_number + 1,
                idempotency_key=idempotency_key, request_fingerprint=fingerprint,
                guest_name=guest_name[:120], guest_phone=guest_phone[:20], table_label=table_label[:40],
            )
            subtotal = 0
            item_rows = []
            for item in items:
                product = products[item["product_id"]]
                quantity = item["quantity"]
                setting = branch_settings.get(product.pk)
                unit_price = setting.price_override_toman if setting and setting.price_override_toman is not None else product.price_toman
                line_total = unit_price * quantity
                subtotal += line_total
                item_rows.append(OrderItem(
                    order=order, product=product, product_name_snapshot=product.name,
                    unit_price_toman=unit_price, quantity=quantity, line_total_toman=line_total,
                ))
            OrderItem.objects.bulk_create(item_rows)
            order.subtotal_toman = subtotal
            order.total_toman = subtotal
            order.save(update_fields=("subtotal_toman", "total_toman", "updated_at"))
            OrderEvent.objects.create(order=order, from_status="", to_status=Order.Status.NEW, note="order_created")
            from inventory.models import InventoryPolicy
            from inventory.services import consume_order_inventory
            policy = InventoryPolicy.objects.filter(cafe=cafe).first()
            if policy is None or policy.consume_on_order:
                consume_order_inventory(
                    order, allow_negative=policy.allow_negative_stock if policy else False
                )
            return order, True
    except IntegrityError:
        existing = Order.objects.filter(cafe=cafe, idempotency_key=idempotency_key).first()
        if existing and existing.request_fingerprint == fingerprint:
            return existing, False
        if existing:
            raise ValidationError("این کلید سفارش قبلاً برای درخواست دیگری استفاده شده است.")
        raise

@transaction.atomic
def transition_order(order_id, to_status, actor=None, note=""):
    """Caller must enforce the actor's cafe/branch permission before calling."""
    order = Order.objects.select_for_update().get(pk=order_id)
    allowed = ALLOWED_TRANSITIONS.get(order.status, set())
    if to_status not in allowed:
        raise ValidationError("تغییر وضعیت سفارش مجاز نیست.")
    previous = order.status
    if to_status == Order.Status.CANCELLED:
        from inventory.services import reverse_order_inventory
        reverse_order_inventory(order, actor=actor)
    order.status = to_status
    order.save(update_fields=("status", "updated_at"))
    OrderEvent.objects.create(order=order, from_status=previous, to_status=to_status, actor=actor, note=note[:240])
    return order
