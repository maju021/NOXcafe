from django.contrib import admin
from .models import CashShift, CustomerPayment, CashMovement, CashAdjustment

@admin.register(CashShift)
class CashShiftAdmin(admin.ModelAdmin):
    list_display = ("branch", "opened_by", "opened_at", "closed_at", "expected_cash_toman", "counted_cash_toman")
    readonly_fields = ("opened_at", "closed_at", "expected_cash_toman", "expected_card_toman")

@admin.register(CustomerPayment)
class CustomerPaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "amount_toman", "method", "recorded_by", "created_at")
    readonly_fields = tuple(field.name for field in CustomerPayment._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(CashMovement)
class CashMovementAdmin(admin.ModelAdmin):
    list_display = ("shift", "direction", "method", "amount_toman", "reference_key", "created_at")
    readonly_fields = tuple(field.name for field in CashMovement._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(CashAdjustment)
class CashAdjustmentAdmin(admin.ModelAdmin):
    list_display = ("shift", "direction", "method", "amount_toman", "reason", "actor", "created_at")
    readonly_fields = tuple(field.name for field in CashAdjustment._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
