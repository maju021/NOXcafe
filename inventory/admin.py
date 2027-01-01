from django.contrib import admin
from .models import InventoryPolicy, Ingredient, StockLocation, StockBalance, RecipeItem, InventoryMovement

@admin.register(InventoryMovement)
class InventoryMovementAdmin(admin.ModelAdmin):
    list_display = ("ingredient", "location", "kind", "quantity_delta", "unit_cost_toman", "created_at")
    list_filter = ("kind", "location")
    readonly_fields = tuple(field.name for field in InventoryMovement._meta.fields)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

admin.site.register(InventoryPolicy)
admin.site.register(Ingredient)
admin.site.register(StockLocation)
admin.site.register(StockBalance)
admin.site.register(RecipeItem)
