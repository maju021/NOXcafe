from django.contrib import admin
from .models import Order, OrderItem, OrderEvent

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "product_name_snapshot", "unit_price_toman", "quantity", "line_total_toman")

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "cafe", "branch", "status", "payment_status", "total_toman", "created_at")
    list_filter = ("status", "payment_status", "cafe", "branch")
    search_fields = ("idempotency_key", "guest_phone", "guest_name")
    readonly_fields = (
        "id", "order_number", "idempotency_key", "request_fingerprint", "status", "payment_status",
        "subtotal_toman", "discount_toman", "total_toman", "created_at", "updated_at",
    )
    inlines = (OrderItemInline,)

admin.site.register(OrderEvent)
