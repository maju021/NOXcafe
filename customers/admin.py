from django.contrib import admin
from .models import CustomerProfile, LoyaltyProgram, LoyaltyAccount, LoyaltyLedger, Discount, DiscountRedemption

@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "cafe", "sms_consent", "created_at")
    list_filter = ("cafe", "sms_consent")
    search_fields = ("full_name", "phone")

@admin.register(LoyaltyLedger)
class LoyaltyLedgerAdmin(admin.ModelAdmin):
    list_display = ("customer", "delta_points", "event_type", "reference_key", "created_at")
    readonly_fields = tuple(field.name for field in LoyaltyLedger._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

admin.site.register(LoyaltyProgram)
admin.site.register(LoyaltyAccount)
admin.site.register(Discount)
admin.site.register(DiscountRedemption)
