# ☕ CafeTrack — Django Inventory Management System

A full-stack café inventory system built with Django + Django REST Framework.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run migrations
```bash
python manage.py makemigrations inventory
python manage.py migrate
```

### 3. Seed demo data (products, ingredients, sample sales)
```bash
python manage.py seed_data
```

### 4. Create admin user
```bash
python manage.py createsuperuser
```

### 5. Start the server
```bash
python manage.py runserver
```

Visit **http://127.0.0.1:8000** 🎉

---

## 📱 Pages

| URL | Description |
|-----|-------------|
| `/` | Dashboard — revenue, best sellers, peak hours, alerts |
| `/pos/` | Point of Sale — record sales with one click |
| `/inventory/` | Ingredient stock levels, status, days-to-empty |
| `/inventory/restock/<id>/` | Restock an ingredient |
| `/recipes/` | Recipe book — ingredients per drink |
| `/report/` | End-of-day sales report |
| `/admin/` | Django admin panel |

---

## 🔌 REST API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/` | API browser (DRF) |
| GET/POST | `/api/products/` | List / create products |
| GET | `/api/products/performance/` | Today's sales per product |
| GET/POST | `/api/ingredients/` | List / create ingredients |
| GET | `/api/ingredients/low_stock/` | Ingredients at/below reorder point |
| POST | `/api/ingredients/<id>/restock/` | Add stock to ingredient |
| GET/POST | `/api/sales/` | List / create sales |
| POST | `/api/quick-sale/` | Quick sale: `{"product_id": 1, "quantity": 2}` |
| GET | `/api/report/?date=YYYY-MM-DD` | Daily report JSON |
| GET | `/api/dashboard/` | Full dashboard data JSON |

### Quick Sale Example
```bash
curl -X POST http://127.0.0.1:8000/api/quick-sale/ \
  -H "Content-Type: application/json" \
  -d '{"product_id": 1, "quantity": 2}'
```

---

## 🏗️ Project Structure

```
cafetrack/
├── manage.py
├── requirements.txt
├── cafetrack/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── inventory/
    ├── models.py          # Ingredient, Product, Recipe, Sale, SaleItem, IngredientUsage
    ├── views.py           # HTML page views
    ├── api_views.py       # DRF API views
    ├── serializers.py     # DRF serializers
    ├── urls.py            # Web routes
    ├── api_urls.py        # API routes
    ├── admin.py           # Admin config
    ├── forms.py           # Django forms
    ├── management/
    │   └── commands/
    │       └── seed_data.py   # Demo data seeder
    └── templates/inventory/
        ├── base.html
        ├── dashboard.html
        ├── pos.html
        ├── inventory.html
        ├── restock.html
        ├── recipes.html
        └── report.html
```

---

## 🗄️ Key Models

- **Ingredient** — raw stock with reorder points + cost tracking
- **Product** — drinks with price, emoji, color
- **RecipeIngredient** — maps product → ingredient + quantity per serving
- **Sale** — a transaction (timestamp, notes)
- **SaleItem** — line item; auto-deducts ingredients on save via `_deduct_inventory()`
- **IngredientUsage** — full audit log of every deduction

---

## ✨ Features

- ✅ Recipe-based automatic inventory deduction on every sale
- ✅ Low-stock alerts with status badges (OK / Low / Critical)
- ✅ Days-until-empty prediction based on 7-day rolling average
- ✅ Peak hours chart on dashboard
- ✅ End-of-day report (revenue, top sellers, ingredients used)
- ✅ Full REST API with DRF browsable interface
- ✅ Django admin with inline recipe editor
- ✅ One-click restock from inventory or dashboard
- ✅ Demo data seeder for instant testing
