from django.contrib import admin
from .models import Cafe, Branch, TenantDomain, Role, CafeMembership

class BranchInline(admin.TabularInline):
    model = Branch
    extra = 0

class DomainInline(admin.TabularInline):
    model = TenantDomain
    extra = 0

@admin.register(Cafe)
class CafeAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "status", "timezone", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "slug", "phone")
    prepopulated_fields = {"slug": ("name",)}
    inlines = (BranchInline, DomainInline)

@admin.register(CafeMembership)
class CafeMembershipAdmin(admin.ModelAdmin):
    list_display = ("cafe", "user", "role", "status")
    list_filter = ("status", "cafe")
    search_fields = ("user__phone", "cafe__name")

admin.site.register(Role)
admin.site.register(Branch)
admin.site.register(TenantDomain)
