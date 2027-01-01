from django.contrib import admin
from .models import Category, Product, ProductBranchAvailability

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "cafe", "is_active", "sort_order")
    list_filter = ("cafe", "is_active")
    search_fields = ("name", "slug")

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "cafe", "price_toman", "is_active", "is_available")
    list_filter = ("cafe", "is_active", "is_available")
    search_fields = ("name", "slug")

admin.site.register(ProductBranchAvailability)
