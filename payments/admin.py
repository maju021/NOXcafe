from django.contrib import admin
from .models import CashShift, CustomerPayment, CashMovement, CashAdjustment

@admin.register(CashShift)
class CashShiftAdmin(admin.ModelAdmin):
    list_display = ("branch", "opened_by", "opened_at", "closed_at", "expected_cash_toman", "counted_cash_toman")
    readonly_fields = ("opened_at", "closed_at", "expected_cash_toman", "expected_card_toman")

@admin.register(CustomerPayment)
class CustomerPaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "amount_toman", "method", "recorded_by", "created_at")
    readonly_fields = ("created_at",)

admin.site.register(CashMovement)
admin.site.register(CashAdjustment)
