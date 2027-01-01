from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Max
from .models import Order, OrderItem, OrderEvent
from catalog.models import Product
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
    existing = Order.objects.filter(cafe=cafe, idempotency_key=idempotency_key).first()
    if existing:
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
            for item in items:
                if not isinstance(item.get("quantity"), int) or not 1 <= item["quantity"] <= 99:
                    raise ValidationError("تعداد هر محصول باید بین ۱ تا ۹۹ باشد.")
            last_number = Order.objects.filter(branch=branch).aggregate(value=Max("order_number"))["value"] or 0
            order = Order.objects.create(
                cafe=cafe, branch=branch, order_number=last_number + 1,
                idempotency_key=idempotency_key, guest_name=guest_name[:120],
                guest_phone=guest_phone[:20], table_label=table_label[:40],
            )
            subtotal = 0
            item_rows = []
            for item in items:
                product = products[item["product_id"]]
                quantity = item["quantity"]
                line_total = product.price_toman * quantity
                subtotal += line_total
                item_rows.append(OrderItem(
                    order=order, product=product, product_name_snapshot=product.name,
                    unit_price_toman=product.price_toman, quantity=quantity,
                    line_total_toman=line_total,
                ))
            OrderItem.objects.bulk_create(item_rows)
            order.subtotal_toman = subtotal
            order.total_toman = subtotal
            order.save(update_fields=("subtotal_toman", "total_toman", "updated_at"))
            OrderEvent.objects.create(order=order, from_status="", to_status=Order.Status.NEW, note="order_created")
            return order, True
    except IntegrityError:
        existing = Order.objects.filter(cafe=cafe, idempotency_key=idempotency_key).first()
        if existing:
            return existing, False
        raise

@transaction.atomic
def transition_order(order_id, to_status, actor=None, note=""):
    order = Order.objects.select_for_update().get(pk=order_id)
    allowed = ALLOWED_TRANSITIONS.get(order.status, set())
    if to_status not in allowed:
        raise ValidationError("تغییر وضعیت سفارش مجاز نیست.")
    previous = order.status
    order.status = to_status
    order.save(update_fields=("status", "updated_at"))
    OrderEvent.objects.create(order=order, from_status=previous, to_status=to_status, actor=actor, note=note[:240])
    return order
