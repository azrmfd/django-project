from django.contrib import admin
from .models import Ingredient, Product, RecipeIngredient, Sale, SaleItem, IngredientUsage


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'emoji', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['name']


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'stock', 'unit', 'reorder_point', 'status']
    list_filter = ['category']
    search_fields = ['name']

    def status(self, obj):
        return obj.status


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ['product', 'ingredient', 'quantity']


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ['pk', 'created_at', 'total']
    list_filter = ['created_at']


@admin.register(SaleItem)
class SaleItemAdmin(admin.ModelAdmin):
    list_display = ['sale', 'product', 'quantity', 'unit_price']


@admin.register(IngredientUsage)
class IngredientUsageAdmin(admin.ModelAdmin):
    list_display = ['ingredient', 'quantity_used', 'sale', 'recorded_at']
