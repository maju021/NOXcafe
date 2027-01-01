from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from .models import Ingredient, StockLocation, StockBalance, InventoryMovement, RecipeItem

@transaction.atomic
def record_stock_movement(*, location_id, ingredient_id, kind, quantity_delta, reference_key,
                          actor=None, unit_cost_toman=Decimal("0"), note="", allow_negative=False):
    delta = Decimal(str(quantity_delta))
    cost = Decimal(str(unit_cost_toman))
    if delta == 0 or not reference_key:
        raise ValidationError("مقدار گردش و کلید مرجع معتبر نیست.")
    existing = InventoryMovement.objects.filter(reference_key=reference_key).first()
    if existing:
        if existing.location_id != location_id or existing.ingredient_id != ingredient_id or existing.quantity_delta != delta:
            raise ValidationError("کلید مرجع قبلاً برای گردش دیگری استفاده شده است.")
        return existing, False
    location = StockLocation.objects.select_for_update().select_related("branch").get(pk=location_id)
    ingredient = Ingredient.objects.get(pk=ingredient_id, cafe_id=location.branch.cafe_id, is_active=True)
    balance, _ = StockBalance.objects.get_or_create(location=location, ingredient=ingredient)
    balance = StockBalance.objects.select_for_update().get(pk=balance.pk)
    new_quantity = balance.quantity + delta
    if new_quantity < 0 and not allow_negative:
        raise ValidationError("موجودی برای این عملیات کافی نیست.")
    if delta > 0 and cost < 0:
        raise ValidationError("بهای واحد نمی‌تواند منفی باشد.")
    if delta > 0:
        if balance.quantity > 0:
            total_value = balance.quantity * balance.average_cost_toman + delta * cost
            balance.average_cost_toman = total_value / new_quantity if new_quantity > 0 else cost
        else:
            balance.average_cost_toman = cost
    movement = InventoryMovement.objects.create(
        location=location, ingredient=ingredient, kind=kind, quantity_delta=delta,
        unit_cost_toman=cost, reference_key=reference_key, actor=actor, note=note[:240],
    )
    balance.quantity = new_quantity
    balance.save(update_fields=("quantity", "average_cost_toman", "updated_at"))
    return movement, True

@transaction.atomic
def consume_order_inventory(order, actor=None, allow_negative=False):
    """Apply recipe consumption once per order item and ingredient.

    Call only after the order has passed tenant authorization. A repeated call is
    safe because each movement has a deterministic reference key.
    """
    movements = []
    for item in order.items.select_related("product").all():
        if not item.product_id:
            continue
        recipes = RecipeItem.objects.filter(product=item.product, ingredient__cafe=order.cafe).select_related("ingredient")
        for recipe in recipes:
            quantity = -(recipe.quantity * item.quantity)
            ref = f"order:{order.pk}:item:{item.pk}:ingredient:{recipe.ingredient_id}"
            movement, created = record_stock_movement(
                location_id=order.branch.stock_locations.order_by("id").values_list("id", flat=True).first(),
                ingredient_id=recipe.ingredient_id, kind=InventoryMovement.Kind.CONSUMPTION,
                quantity_delta=quantity, reference_key=ref, actor=actor, allow_negative=allow_negative,
            )
            if created:
                movements.append(movement)
    return movements
