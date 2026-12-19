from rest_framework import serializers

from .models import Product, Category, ProductInfo, ProductParameter, Order, OrderItem, UserAddress, UserContact
from .models.shop import Shop


class CSVFileImportSerializer(serializers.Serializer):
    file = serializers.FileField(read_only=True)


class ProductInfoImportCSVSerializer(serializers.Serializer):
    sku = serializers.CharField(
        max_length=64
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
    price_rrc = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0
    )


class ShopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shop
        fields = ['name', 'url', 'is_accepting_orders']


class ParameterSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductParameter
        fields = '__all__'


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class ProductInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductInfo
        fields = '__all__'

    parameters = ParameterSerializer(many=True)


class CatalogSerializer(serializers.ModelSerializer):
    product_info = ProductInfoSerializer()

    class Meta:
        model = Product
        fields = ['id', 'name', 'product_info', 'category', 'shop']

    shop = ShopSerializer()
    category = CategorySerializer()


class SellerPriceListSerializer(serializers.ModelSerializer):
    product_info = ProductInfoSerializer()

    class Meta:
        model = Product
        fields = ['id', 'sku', 'name', 'product_info', 'category']

    category = CategorySerializer()


class CartItemInChangeQuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(
        min_value=1,
        default=1
    )


class OrderItemOutSerializer(serializers.Serializer):
    product = CatalogSerializer()
    quantity = serializers.IntegerField(
        min_value=1,
        default=1
    )


class OrderItemsOutSerializer(serializers.Serializer):
    items = OrderItemOutSerializer(
        source='*',
        many=True,
        allow_empty=False
    )
    total_amount = serializers.SerializerMethodField()
    total_price_rrc = serializers.SerializerMethodField()
    total_price_opt = serializers.SerializerMethodField()

    def get_total_amount(self, obj):
        return sum(
            item.quantity
            for item in obj
        )

    def get_total_price_rrc(self, obj):
        return sum(
            item.product.product_info.price_rrc * item.quantity
            for item in obj
        )

    def get_total_price_opt(self, obj):
        return sum(
            item.product.product_info.price_opt * item.quantity
            for item in obj
        )


class CartItemInSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(
        min_value=1,
        default=1
    )
    quantity = serializers.IntegerField(
        min_value=1,
        default=1
    )


class CartInSerializer(serializers.Serializer):
    items = CartItemInSerializer(
        many=True,
        allow_empty=False
    )


class UserAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAddress
        exclude = ('user', )


class UserContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserContact
        exclude = ('user', )


class OrderInSerializer(serializers.Serializer):
    address = UserAddressSerializer()
    contact = UserContactSerializer()


class OrderShortOutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ('id', 'status', 'created_at', 'address', 'contact', )

    address = UserAddressSerializer()
    contact = UserContactSerializer()


class OrderOutSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ('id', 'status', 'created_at', 'address',
                  'contact', 'items', 'total_amount', 'total_price_rrc',
                  'total_price_opt')

    address = UserAddressSerializer()
    contact = UserContactSerializer()
    items = OrderItemOutSerializer(
        source='order_items',
        many=True,
        allow_empty=False
    )
    total_amount = serializers.SerializerMethodField()
    total_price_rrc = serializers.SerializerMethodField()
    total_price_opt = serializers.SerializerMethodField()

    def get_total_amount(self, obj):
        return sum(
            item.quantity
            for item in obj.order_items.all()
        )

    def get_total_price_rrc(self, obj):
        return sum(
            item.product.product_info.price_rrc * item.quantity
            for item in obj.order_items.all()
        )

    def get_total_price_opt(self, obj):
        return sum(
            item.product.product_info.price_opt * item.quantity
            for item in obj.order_items.all()
        )
