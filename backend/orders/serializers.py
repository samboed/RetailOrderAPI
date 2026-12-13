from rest_framework import serializers

from .models import Product, Category, ProductInfo, ProductParameter, Order, OrderItem, UserAddress, UserContact
from authentication.models import Shop


class CSVFileImportSerializer(serializers.Serializer):
    file = serializers.FileField(read_only=True)


class ProductInfoImportCSVSerializer(serializers.Serializer):
    category = serializers.CharField(
        max_length=60,
    )
    name = serializers.CharField(
        max_length=100,
    )
    model = serializers.CharField(
        max_length=100,
    )
    quantity = serializers.IntegerField(
        min_value=0,
    )
    price_opt = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0
    )
    price_rrc = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0
    )
