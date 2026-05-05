from django.db import models
from django.utils import timezone


class Ingredient(models.Model):
    """Raw ingredient tracked in inventory."""
    CATEGORY_CHOICES = [
        ('dairy', 'Dairy'),
        ('syrups', 'Syrups & Sweeteners'),
        ('powders', 'Powders & Dry Goods'),
        ('coffee', 'Coffee & Espresso'),
        ('fruits', 'Fruits & Purees'),
        ('other', 'Other'),
    ]
    name = models.CharField(max_length=100, unique=True)
    unit = models.CharField(max_length=20)          # g, ml, etc.
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    stock = models.FloatField(default=0)
    reorder_point = models.FloatField(default=0)    # alert threshold
    reorder_qty = models.FloatField(default=0)      # suggested restock amount
    cost_per_unit = models.DecimalField(max_digits=8, decimal_places=4, default=0)

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} ({self.stock}{self.unit})"

    @property
    def status(self):
        if self.stock <= self.reorder_point * 0.5:
            return 'critical'
        if self.stock <= self.reorder_point:
            return 'low'
        return 'ok'

    @property
    def days_until_empty(self):
        """Estimate based on last 7 days of usage."""
        from django.utils import timezone
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        usage = IngredientUsage.objects.filter(
            sale__created_at__gte=week_ago,
            ingredient=self
        ).aggregate(total=models.Sum('quantity_used'))['total'] or 0
        daily_avg = usage / 7
        if daily_avg == 0:
            return None
        return round(self.stock / daily_avg, 1)


class Product(models.Model):
    """A drink/product sold at the café."""
    CATEGORY_CHOICES = [
        ('drinks', 'Drinks'),
        ('pastries', 'Pastries'),
        ('cakes', 'Cakes'),
        ('cookies', 'Cookies'),
    ]
    name = models.CharField(max_length=100, unique=True)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    emoji = models.CharField(max_length=10, default='☕')
    color = models.CharField(max_length=7, default='#4fbbae')  # hex
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='drinks')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return self.name

    @property
    def total_sold_today(self):
        today = timezone.now().date()
        return self.sale_items.filter(sale__created_at__date=today).aggregate(
            total=models.Sum('quantity')
        )['total'] or 0

    @property
    def total_revenue_today(self):
        today = timezone.now().date()
        items = self.sale_items.filter(sale__created_at__date=today)
        return sum(i.quantity * i.unit_price for i in items)


class RecipeIngredient(models.Model):
    """How much of each ingredient goes into one serving of a product."""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='recipe_ingredients')
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name='used_in_recipes')
    quantity = models.FloatField()  # per single serving

    class Meta:
        unique_together = ('product', 'ingredient')

    def __str__(self):
        return f"{self.product.name} → {self.quantity}{self.ingredient.unit} {self.ingredient.name}"


class Sale(models.Model):
    """A single transaction (one or more items sold together)."""
    created_at = models.DateTimeField(default=timezone.now)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Sale #{self.pk} at {self.created_at:%Y-%m-%d %H:%M}"

    @property
    def total(self):
        return sum(item.subtotal for item in self.items.all())

    @property
    def hour_label(self):
        h = self.created_at.hour
        return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


class SaleItem(models.Model):
    """One line in a sale — a product and quantity."""
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='sale_items')
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=6, decimal_places=2)

    def __str__(self):
        return f"{self.quantity}× {self.product.name}"

    @property
    def subtotal(self):
        return self.quantity * self.unit_price

    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.product.price
        super().save(*args, **kwargs)
        self._deduct_inventory()

    def _deduct_inventory(self):
        """Deduct ingredients from stock and log usage."""
        for ri in self.product.recipe_ingredients.all():
            used = ri.quantity * self.quantity
            ri.ingredient.stock = max(0, ri.ingredient.stock - used)
            ri.ingredient.save(update_fields=['stock'])
            IngredientUsage.objects.create(
                sale=self.sale,
                ingredient=ri.ingredient,
                quantity_used=used,
            )


class IngredientUsage(models.Model):
    """Audit log of ingredient consumption per sale."""
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='ingredient_usages')
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE, related_name='usages')
    quantity_used = models.FloatField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-recorded_at']

    def __str__(self):
        return f"{self.quantity_used}{self.ingredient.unit} {self.ingredient.name} (Sale #{self.sale_id})"
