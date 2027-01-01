from django.contrib import admin
from .models import BusinessHours, BusinessClosure, Reservation, ReservationEvent

class BusinessHoursInline(admin.TabularInline):
    model = BusinessHours
    extra = 0

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("guest_name", "guest_phone", "branch", "party_size", "starts_at", "status")
    list_filter = ("status", "branch")
    search_fields = ("guest_name", "guest_phone")
    readonly_fields = ("created_at",)

admin.site.register(BusinessHours)
admin.site.register(BusinessClosure)
admin.site.register(ReservationEvent)
