from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CafeUserAdmin(UserAdmin):
    ordering = ("phone",)
    list_display = ("phone", "display_name", "is_staff", "is_active")
    search_fields = ("phone", "display_name")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("اطلاعات کاربر", {"fields": ("display_name", "email")}),
        ("دسترسی‌ها", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("تاریخ‌ها", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("phone", "display_name", "password1", "password2")}),
    )
    filter_horizontal = ("groups", "user_permissions")
