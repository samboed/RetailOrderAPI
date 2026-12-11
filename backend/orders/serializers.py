from rest_framework import serializers

class CSVFileImportSerializer(serializers.Serializer):
    file = serializers.FileField(read_only=True)


class ProductImportCSVSerializer(serializers.Serializer):
    shop = serializers.CharField(
        max_length=100,
    )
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
    price_rcc = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0
    )
