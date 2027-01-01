import uuid
import qrcode
from django.http import HttpResponse
from django.contrib import messages
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from django.core.exceptions import ValidationError
from django.db.models import Prefetch
from tenants.models import Cafe, Branch
from subscriptions.models import CafeSubscription
from orders.models import Order
from orders.services import create_order
from .models import Product, ProductBranchAvailability
from .services import products_for_branch

def _online_orders_enabled(cafe):
    subscription = CafeSubscription.objects.filter(
        cafe=cafe, status=CafeSubscription.Status.ACTIVE
    ).order_by("-ends_at").first()
    if not subscription or not subscription.is_current:
        return False
    feature = subscription.entitlements_snapshot.get("features.online_orders")
    return feature is True or (isinstance(feature, dict) and feature.get("enabled") is True)

@require_http_methods(["GET", "POST"])
def public_menu(request, cafe_slug, branch_code):
    cafe = get_object_or_404(Cafe, slug=cafe_slug, status=Cafe.Status.ACTIVE)
    branch = get_object_or_404(Branch, cafe=cafe, code=branch_code, is_active=True)
    products = list(products_for_branch(cafe, branch).select_related("category").prefetch_related(
        Prefetch("branch_settings", queryset=ProductBranchAvailability.objects.filter(branch=branch), to_attr="current_branch_settings")
    ).order_by("category__sort_order", "category__name", "sort_order", "name"))
    for product in products:
        settings_for_branch = product.current_branch_settings
        override = settings_for_branch[0].price_override_toman if settings_for_branch else None
        product.display_price_toman = override if override is not None else product.price_toman
    if request.method == "POST":
        if not _online_orders_enabled(cafe):
            return HttpResponseForbidden("ثبت سفارش آنلاین در اشتراک فعلی فعال نیست.")
        items = []
        try:
            for product in products:
                raw_quantity = request.POST.get(f"qty_{product.pk}", "0")
                if raw_quantity in ("", "0"):
                    continue
                try:
                    quantity = int(raw_quantity)
                except (TypeError, ValueError) as exc:
                    raise ValidationError("تعداد محصول نامعتبر است.") from exc
                items.append({"product_id": product.pk, "quantity": quantity})
            order, _created = create_order(
                cafe=cafe, branch_id=branch.pk,
                idempotency_key=request.POST.get("idempotency_key", ""),
                items=items,
                guest_name=request.POST.get("guest_name", ""),
                guest_phone=request.POST.get("guest_phone", ""),
                table_label=request.POST.get("table_label", ""),
            )
            return redirect("catalog:order_confirmation", cafe_slug=cafe.slug, order_id=order.pk)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
    return render(request, "catalog/public_menu.html", {
        "cafe": cafe, "branch": branch, "products": products,
        "idempotency_key": uuid.uuid4(),
        "ordering_enabled": _online_orders_enabled(cafe),
    })

def order_confirmation(request, cafe_slug, order_id):
    cafe = get_object_or_404(Cafe, slug=cafe_slug, status=Cafe.Status.ACTIVE)
    order = get_object_or_404(Order, cafe=cafe, pk=order_id)
    return render(request, "catalog/order_confirmation.html", {"cafe": cafe, "order": order})

def public_menu_qr(request, cafe_slug, branch_code):
    cafe = get_object_or_404(Cafe, slug=cafe_slug, status=Cafe.Status.ACTIVE)
    branch = get_object_or_404(Branch, cafe=cafe, code=branch_code, is_active=True)
    menu_url = request.build_absolute_uri(
        reverse("catalog:public_menu", kwargs={"cafe_slug": cafe.slug, "branch_code": branch.code})
    )
    image = qrcode.make(menu_url)
    response = HttpResponse(content_type="image/png")
    image.save(response, format="PNG")
    return response
