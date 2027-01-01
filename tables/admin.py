from django.contrib import admin
from .models import CafeTable, TableSession

@admin.register(CafeTable)
class CafeTableAdmin(admin.ModelAdmin):
    list_display = ("table_number", "branch", "capacity", "is_active")
    list_filter = ("branch", "is_active")

@admin.register(TableSession)
class TableSessionAdmin(admin.ModelAdmin):
    list_display = ("table", "opened_at", "closed_at")
    readonly_fields = ("opened_at",)
