from django.urls import path
from . import views

urlpatterns = [
    path('', views.pos, name='pos'),
    path('products/', views.products_view, name='products'),
    path('inventory/', views.inventory_view, name='inventory'),
    path('inventory/restock/<int:pk>/', views.restock, name='restock'),
    path('recipes/', views.recipes_view, name='recipes'),
    path('report/', views.report_view, name='report'),
    path('tutorial/', views.tutorial_view, name='tutorial'),
    path('sales/<int:pk>/', views.sale_detail, name='sale_detail'),
    path('sales/<int:pk>/delete/', views.delete_sale, name='delete_sale'),
    path('history/', views.sales_history, name='sales_history'),
]
