from django.contrib import admin
from .models import Plan, PlanEntitlement, CafeSubscription, SubscriptionPayment, SubscriptionEvent

class EntitlementInline(admin.TabularInline):
    model = PlanEntitlement
    extra = 0

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "price_toman", "duration_days", "is_active")
    list_filter = ("is_active",)
    inlines = (EntitlementInline,)

@admin.register(CafeSubscription)
class CafeSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("cafe", "plan", "status", "starts_at", "ends_at")
    list_filter = ("status", "plan")
    readonly_fields = ("price_snapshot_toman", "duration_snapshot_days", "entitlements_snapshot", "created_at")

@admin.register(SubscriptionPayment)
class SubscriptionPaymentAdmin(admin.ModelAdmin):
    list_display = ("subscription", "amount_toman", "method", "status", "created_at")
    list_filter = ("status", "method")
    readonly_fields = ("created_at", "reviewed_at")

admin.site.register(SubscriptionEvent)
