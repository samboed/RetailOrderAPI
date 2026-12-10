from django.contrib.auth.models import User
from django.db import models


class Shop(models.Model):
    name = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Name'
    )
    url = models.URLField(
        null=False,
        unique=True,
        verbose_name='URL'
    )

    def __str__(self) -> str:
        return self.name


class Category(models.Model):
    name = models.CharField(
        max_length=60,
        null=False,
        unique=True,
        verbose_name='Name'
    )

    shops = models.ManyToManyField(
        Shop,
        related_name='categories',
        verbose_name='Shops'
    )

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    name = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Name'
    )
    created_at = models.DateTimeField(
        null=False,
        auto_now_add=True,
        verbose_name='Created at'
    )
    updated_at = models.DateTimeField(
        null=False,
        auto_now=True,
        verbose_name='Updated_at'
    )

    category = models.ForeignKey(
        Category,
        null=True,
        on_delete=models.SET_NULL,
        verbose_name='Category'
    )

    def __str__(self) -> str:
        return self.name


class Parameter(models.Model):
    name = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Name'
    )

    unit = models.CharField(
        max_length=20,
        null=False,
        verbose_name='Unit'
    )

    value = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Value'
    )

    def __str__(self):
        return self.name


class ProductInfo(models.Model):
    model = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Model'
    )
    quantity = models.PositiveIntegerField(
        null=False,
        default=0,
        verbose_name='Quantity'
    )
    price_opt = models.DecimalField(
        null=False,
        max_digits=12,
        decimal_places=2,
        verbose_name='Wholesale Price'

    )
    price_rcc = models.DecimalField(
        null=False,
        max_digits=12,
        decimal_places=2,
        verbose_name='Recommended Retail Price'
    )

    parameter = models.ManyToManyField(
        Parameter,
        related_name='product_infos'
    )
    product = models.ForeignKey(
        Product,
        null=False,
        on_delete=models.CASCADE,
        verbose_name='Product'
    )
    shop = models.ForeignKey(
        Shop,
        null=False,
        on_delete=models.CASCADE,
        verbose_name='Shop'
    )

    def __str__(self) -> str:
        return self.model





class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        SHIPPED = 'shipped', 'Shipped'
        DELIVERED = 'delivered', 'Delivered'
        ON_HOLD = 'on_hold', 'On hold'
        CANCELED = 'canceled', 'Canceled'
        RETURN_REQUESTED = 'return_requested', 'Return requested',
        RETURNED = 'returned', 'Returned'

    created_at = models.DateTimeField(
        null=False,
        auto_now_add=True,
        verbose_name='Created at'
    )
    updated_at = models.DateTimeField(
        null=False,
        auto_now=True,
        verbose_name='Updated_at'
    )
    status = models.CharField(
        max_length=20,
        null=False,
        choices=Status,
        default=Status.PENDING,
        verbose_name='Status'
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='User'
    )

    def __str__(self) -> str:
        return str(self.created_at)


class OrderItem(models.Model):
    pk = models.CompositePrimaryKey(
        "order", "product", "shop"
    )

    quantity = models.PositiveIntegerField(
        null=False,
        default=1,
        verbose_name='Quantity'
    )

    order= models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='order_items',
        verbose_name='Order'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='order_items',
        verbose_name='Product'
    )
    shop = models.ForeignKey(
        Shop,
        on_delete=models.CASCADE,
        related_name='order_items',
        verbose_name='Shop'
    )


class UserAddress(models.Model):
    ADDRESS_FIELDS = (
        'country', 'region', 'city', 'street',
        'house', 'structure', 'building', 'apartment'
    )

    country = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Country'
    )
    region = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Region'
    )
    city = models.CharField(
        max_length=100,
        null=False,
        verbose_name='City'
    )
    street = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Street'
    )
    house = models.CharField(
        max_length=20,
        null=False,
        verbose_name='House'
    ),
    structure = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='House'
    ),
    building = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='House'
    ),
    apartment = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='Apartment'
    ),
    postal_code = models.CharField(
        max_length=20,
        null=False,
        verbose_name='Postal Code'
    )


    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='addresses',
        verbose_name='User'
    )

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return value.lower() if isinstance(value, str) else value

    def __str__(self) -> str:
        parts = [
            str(val).capitalize()
            for part in self.ADDRESS_FIELDS
            if (val := getattr(self, part))
        ]
        return ','.join(parts)


class UserContact(models.Model):
    phone = models.CharField(
        max_length=20,
        null=False,
        verbose_name='Phone Number'
    )
    email = models.EmailField(
        max_length=254,
        null=False,
        verbose_name='Email Address'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='contacts',
        verbose_name='User'
    )


