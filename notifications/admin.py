from django.contrib import admin
from .models import InAppNotification, SMSOutbox

@admin.register(InAppNotification)
class InAppNotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "cafe", "recipient", "kind", "read_at", "created_at")
    list_filter = ("kind", "cafe")

@admin.register(SMSOutbox)
class SMSOutboxAdmin(admin.ModelAdmin):
    list_display = ("customer", "phone_snapshot", "status", "attempts", "created_at", "sent_at")
    list_filter = ("status",)
    readonly_fields = tuple(field.name for field in SMSOutbox._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
