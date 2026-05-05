"""
Management command: python manage.py seed_data
Seeds the database with products, ingredients, recipes, and sample sales.
"""
import random
from django.core.management.base import BaseCommand
from django.utils import timezone
from inventory.models import Ingredient, Product, RecipeIngredient, Sale, SaleItem


INGREDIENTS = [
    # name, unit, stock, reorder, reorder_qty, cost, category
    ("Matcha Powder",     "g",  500,  150, 500,  0.05,   "powders"),
    ("Biscoff Powder",    "g",  400,  120, 400,  0.04,   "powders"),
    ("Milk",              "ml", 8000, 2000, 5000, 0.002,  "dairy"),
    ("Sugar Syrup",       "ml", 1200, 300, 1000, 0.003,  "syrups"),
    ("Espresso",          "ml", 2000, 500, 2000, 0.01,   "coffee"),
    ("Vanilla Syrup",     "ml", 600,  150, 500,  0.004,  "syrups"),
    ("Strawberry Puree",  "ml", 800,  200, 600,  0.006,  "fruits"),
    ("Brown Sugar Syrup", "ml", 700,  200, 600,  0.004,  "syrups"),
    ("Taro Powder",       "g",  350,  100, 350,  0.045,  "powders"),
    ("Ice",               "g",  5000, 1000, 3000, 0.0001, "other"),
    # Pastry/Bakery ingredients
    ("All-Purpose Flour", "g",  3000, 800, 2000, 0.001,  "powders"),
    ("Butter",            "g",  1500, 400, 1000, 0.008,  "dairy"),
    ("Eggs",              "g",  2000, 500, 1500, 0.005,  "dairy"),
    ("Cocoa Powder",      "g",  500,  150, 400,  0.03,   "powders"),
    ("Cream Cheese",      "g",  800,  200, 600,  0.012,  "dairy"),
]

PRODUCTS = [
    # name, price, emoji, color, recipe, category
    ("Matcha Latte",        6.50,  "🍵", "#4a7c59",
     {"Matcha Powder": 8, "Milk": 200, "Sugar Syrup": 15, "Ice": 100}, "drinks"),
    ("Biscoff Coffee",      7.00,  "🍪", "#c8702a",
     {"Biscoff Powder": 12, "Espresso": 30, "Milk": 180, "Sugar Syrup": 10}, "drinks"),
    ("Vanilla Latte",       6.00,  "☕", "#d4a853",
     {"Vanilla Syrup": 20, "Espresso": 30, "Milk": 200}, "drinks"),
    ("Strawberry Matcha",   7.50,  "🍓", "#e85d7c",
     {"Matcha Powder": 6, "Strawberry Puree": 40, "Milk": 180, "Sugar Syrup": 10}, "drinks"),
    ("Brown Sugar Latte",   6.50,  "🤎", "#8b5e3c",
     {"Brown Sugar Syrup": 25, "Espresso": 30, "Milk": 200}, "drinks"),
    ("Taro Milk Tea",       6.00,  "🫐", "#7b5ea7",
     {"Taro Powder": 15, "Milk": 200, "Sugar Syrup": 15, "Ice": 120}, "drinks"),
    # Pastries
    ("Butter Croissant",    3.50,  "🥐", "#e8b84b",
     {"All-Purpose Flour": 80, "Butter": 50, "Eggs": 20}, "pastries"),
    ("Cinnamon Roll",       4.00,  "🌀", "#c47a3a",
     {"All-Purpose Flour": 100, "Butter": 40, "Sugar Syrup": 20}, "pastries"),
    # Cakes
    ("Chocolate Slice",     4.50,  "🍫", "#5c3317",
     {"All-Purpose Flour": 60, "Cocoa Powder": 20, "Butter": 30, "Eggs": 40}, "cakes"),
    ("Cheesecake Slice",    5.00,  "🍰", "#f5deb3",
     {"Cream Cheese": 80, "Butter": 20, "Eggs": 30, "Sugar Syrup": 25}, "cakes"),
    # Cookies
    ("Choco Chip Cookie",   2.50,  "🍪", "#b5651d",
     {"All-Purpose Flour": 50, "Butter": 30, "Cocoa Powder": 10, "Eggs": 20}, "cookies"),
    ("Matcha Cookie",       2.50,  "🟢", "#4a7c59",
     {"All-Purpose Flour": 50, "Butter": 30, "Matcha Powder": 8, "Eggs": 20}, "cookies"),
]

HOUR_WEIGHTS = {8: 1, 9: 2, 10: 4, 11: 5, 12: 8, 13: 10, 14: 9, 15: 7, 16: 6, 17: 5, 18: 4, 19: 3, 20: 2}


class Command(BaseCommand):
    help = 'Seed database with demo data'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data first')

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            Sale.objects.all().delete()
            Product.objects.all().delete()
            Ingredient.objects.all().delete()

        self.stdout.write('Creating ingredients...')
        ing_map = {}
        for name, unit, stock, reorder, reorder_qty, cost, category in INGREDIENTS:
            obj, _ = Ingredient.objects.get_or_create(name=name, defaults={
                'unit': unit, 'stock': stock, 'reorder_point': reorder,
                'reorder_qty': reorder_qty, 'cost_per_unit': cost, 'category': category,
            })
            ing_map[name] = obj

        self.stdout.write('Creating products and recipes...')
        prod_list = []
        for name, price, emoji, color, recipe, category in PRODUCTS:
            prod, _ = Product.objects.get_or_create(name=name, defaults={
                'price': price, 'emoji': emoji, 'color': color, 'category': category,
            })
            for ing_name, qty in recipe.items():
                RecipeIngredient.objects.get_or_create(
                    product=prod, ingredient=ing_map[ing_name],
                    defaults={'quantity': qty},
                )
            prod_list.append(prod)

        self.stdout.write('Generating sample sales for today...')
        today = timezone.now().date()
        # Only seed if no sales today
        if not Sale.objects.filter(created_at__date=today).exists():
            for hour, weight in HOUR_WEIGHTS.items():
                n_sales = max(0, int(weight * random.uniform(0.6, 1.4)))
                for _ in range(n_sales):
                    minute = random.randint(0, 59)
                    sale_time = timezone.now().replace(
                        hour=hour, minute=minute, second=0, microsecond=0
                    )
                    product = random.choice(prod_list)
                    sale = Sale.objects.create(created_at=sale_time)
                    SaleItem.objects.create(
                        sale=sale, product=product,
                        quantity=1, unit_price=product.price,
                    )

        self.stdout.write(self.style.SUCCESS('✅ Seed complete!'))
        self.stdout.write(f'   Products: {Product.objects.count()}')
        self.stdout.write(f'   Ingredients: {Ingredient.objects.count()}')
        self.stdout.write(f'   Sales today: {Sale.objects.filter(created_at__date=today).count()}')
