from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Sum
from django.http import JsonResponse
import json
from .models import Product, Ingredient, Sale, SaleItem, IngredientUsage, RecipeIngredient
from .forms import QuickSaleForm, IngredientRestockForm


# ── Auth ──────────────────────────────────────────────
def login_view(request):
    if request.user.is_authenticated:
        return redirect('pos')
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect(request.GET.get('next', 'pos'))
        error = 'Invalid username or password.'
    return render(request, 'inventory/login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')


# ── Point of Sale ──────────────────────────────────────
@login_required
def pos(request):
    products = Product.objects.filter(is_active=True).order_by("category", "name")
    if request.method == 'POST':
        # Multi-item cart: cart_data is JSON string
        cart_json = request.POST.get('cart_data', '')
        try:
            cart = json.loads(cart_json)
        except (json.JSONDecodeError, ValueError):
            cart = []

        if not cart:
            messages.warning(request, "No items in cart.")
            return redirect('pos')

        sale = Sale.objects.create()
        total = 0
        item_summary = []
        for entry in cart:
            product = get_object_or_404(Product, pk=entry['product_id'], is_active=True)
            qty = max(1, int(entry.get('quantity', 1)))
            SaleItem.objects.create(sale=sale, product=product, quantity=qty, unit_price=product.price)
            subtotal = float(product.price) * qty
            total += subtotal
            item_summary.append(f"{qty}× {product.name}")

        messages.success(request, f"✅ Sale recorded: {', '.join(item_summary)} — Total ₱{total:.2f}")
        return redirect('pos')

    return render(request, 'inventory/pos.html', {
        'products': products,
        'recent_orders': Sale.objects.prefetch_related('items__product').order_by('-created_at')[:20],
    })


# ── Inventory ──────────────────────────────────────────
@login_required
def inventory_view(request):
    ingredients = Ingredient.objects.all().order_by("category", "name")
    return render(request, 'inventory/inventory.html', {'ingredients': ingredients})


@login_required
def restock(request, pk):
    ingredient = get_object_or_404(Ingredient, pk=pk)
    if request.method == 'POST':
        qty = float(request.POST.get('quantity', 0))
        if qty > 0:
            ingredient.stock += qty
            ingredient.save(update_fields=['stock'])
            messages.success(request, f"✅ Restocked {ingredient.name} by {qty}{ingredient.unit}")
        return redirect('inventory')
    return render(request, 'inventory/restock.html', {'ingredient': ingredient})


# ── Products ───────────────────────────────────────────
@login_required
def products_view(request):
    products = Product.objects.filter(is_active=True).order_by("category", "name")
    all_ingredients = Ingredient.objects.all().order_by("name")
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            name = request.POST.get('name', '').strip()
            price = request.POST.get('price', '0')
            emoji = request.POST.get('emoji', '☕').strip() or '☕'
            category = request.POST.get('category', 'drinks')
            color = request.POST.get('color', '#b5702a')
            if name:
                Product.objects.get_or_create(name=name, defaults={
                    'price': price, 'emoji': emoji, 'category': category, 'color': color,
                })
                messages.success(request, f"✅ Product '{name}' added.")
            else:
                messages.warning(request, "Product name is required.")
        elif action == 'delete':
            pk = request.POST.get('pk')
            p = get_object_or_404(Product, pk=pk)
            p.is_active = False
            p.save()
            messages.success(request, f"🗑️ '{p.name}' removed from menu.")
        return redirect('products')
    return render(request, 'inventory/products.html', {
        'products': products,
        'all_ingredients': all_ingredients,
    })


# ── Recipes ────────────────────────────────────────────
@login_required
def recipes_view(request):
    products = Product.objects.prefetch_related(
        'recipe_ingredients__ingredient'
    ).filter(is_active=True).order_by("category", "name")
    all_ingredients = Ingredient.objects.all().order_by("name")

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_ingredient':
            product_pk = request.POST.get('product_pk')
            ing_pk = request.POST.get('ingredient_pk')
            qty = request.POST.get('quantity', '0')
            product = get_object_or_404(Product, pk=product_pk)
            ingredient = get_object_or_404(Ingredient, pk=ing_pk)
            ri, created = RecipeIngredient.objects.get_or_create(
                product=product, ingredient=ingredient,
                defaults={'quantity': float(qty)}
            )
            if not created:
                ri.quantity = float(qty)
                ri.save()
            messages.success(request, f"✅ Added {ingredient.name} to {product.name} recipe.")
        elif action == 'remove_ingredient':
            ri_pk = request.POST.get('ri_pk')
            ri = get_object_or_404(RecipeIngredient, pk=ri_pk)
            product_name = ri.product.name
            ing_name = ri.ingredient.name
            ri.delete()
            messages.success(request, f"🗑️ Removed {ing_name} from {product_name} recipe.")
        return redirect('recipes')

    return render(request, 'inventory/recipes.html', {
        'products': products,
        'all_ingredients': all_ingredients,
    })


# ── Report ─────────────────────────────────────────────
@login_required
def report_view(request):
    today = timezone.now().date()
    all_items = SaleItem.objects.filter(sale__created_at__date=today).select_related('product')
    total_revenue = float(sum(i.subtotal for i in all_items))
    total_drinks = all_items.aggregate(t=Sum('quantity'))['t'] or 0

    product_stats = {}
    for item in all_items:
        pname = item.product.name
        if pname not in product_stats:
            product_stats[pname] = {'emoji': item.product.emoji, 'color': item.product.color, 'qty': 0, 'rev': 0.0}
        product_stats[pname]['qty'] += item.quantity
        product_stats[pname]['rev'] += float(item.subtotal)

    sorted_products = sorted(product_stats.items(), key=lambda x: x[1]['qty'], reverse=True)

    usage_qs = IngredientUsage.objects.filter(sale__created_at__date=today) \
        .values('ingredient__name', 'ingredient__unit') \
        .annotate(total=Sum('quantity_used')) \
        .order_by('-total')

    low_stock = [i for i in Ingredient.objects.all() if i.status in ('low', 'critical')]

    return render(request, 'inventory/report.html', {
        'today': today,
        'total_revenue': total_revenue,
        'total_drinks': total_drinks,
        'sorted_products': sorted_products,
        'usage_qs': usage_qs,
        'low_stock': low_stock,
        'avg_order': total_revenue / total_drinks if total_drinks else 0,
    })


# ── Tutorial ───────────────────────────────────────────
@login_required
def tutorial_view(request):
    sections = [
        ('pos', '🛒', 'Point of Sale'),
        ('products', '🏷️', 'Products'),
        ('inventory', '📦', 'Inventory'),
        ('recipes', '📋', 'Recipes'),
        ('report', '📄', 'Report'),
        ('admin', '⚙️', 'Admin Panel'),
    ]
    return render(request, 'inventory/tutorial.html', {'sections': sections})


# ── Sale Detail ────────────────────────────────────────
@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(Sale, pk=pk)
    return render(request, 'inventory/sale_detail.html', {'sale': sale})


# ── Delete Sale ────────────────────────────────────────
@login_required
def delete_sale(request, pk):
    if request.method == 'POST':
        sale = get_object_or_404(Sale, pk=pk)
        sale.delete()
        return JsonResponse({'ok': True})
    return JsonResponse({'ok': False}, status=405)


# ── Sales History ──────────────────────────────────────
@login_required
def sales_history(request):
    selected_date = request.GET.get('date', '')
    sales_qs = Sale.objects.prefetch_related('items__product').order_by('-created_at')
    if selected_date:
        try:
            from datetime import date as dt
            d = dt.fromisoformat(selected_date)
            sales_qs = sales_qs.filter(created_at__date=d)
        except ValueError:
            selected_date = ''

    all_items = SaleItem.objects.filter(sale__in=sales_qs)
    total_revenue = float(sum(i.subtotal for i in all_items))
    total_items = all_items.aggregate(t=Sum('quantity'))['t'] or 0

    return render(request, 'inventory/sales_history.html', {
        'sales': sales_qs,
        'selected_date': selected_date,
        'total_orders': sales_qs.count(),
        'total_items': total_items,
        'total_revenue': total_revenue,
    })
