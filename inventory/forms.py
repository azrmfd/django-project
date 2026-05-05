from django import forms
from .models import Ingredient, Product, SaleItem


class QuickSaleForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.filter(is_active=True))
    quantity = forms.IntegerField(min_value=1, max_value=50, initial=1)


class IngredientRestockForm(forms.Form):
    quantity = forms.FloatField(min_value=0.1, label='Quantity to add')


class IngredientForm(forms.ModelForm):
    class Meta:
        model = Ingredient
        fields = ['name', 'unit', 'stock', 'reorder_point', 'reorder_qty', 'cost_per_unit']
