from django.db import models

from orders.models.shop import Shop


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


class ProductParameter(models.Model):
    name = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Name'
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
    price_rrc = models.DecimalField(
        null=False,
        max_digits=12,
        decimal_places=2,
        verbose_name='Recommended Retail Price'
    )

    parameters = models.ManyToManyField(
        ProductParameter,
        related_name='product_info'
    )

    def __str__(self) -> str:
        return self.model


class Product(models.Model):
    name = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Name'
    )
    sku = models.CharField(
        max_length=64,
        null=False,
        verbose_name='Stock Keeping Unit'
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

    product_info = models.ForeignKey(
        ProductInfo,
        null=False,
        on_delete=models.CASCADE,
        related_name='product',
        verbose_name='Product'
    )
    category = models.ForeignKey(
        Category,
        null=True,
        on_delete=models.SET_NULL,
        verbose_name='Category'
    )
    shop = models.ForeignKey(
        Shop,
        null=False,
        on_delete=models.CASCADE,
        verbose_name='Shop'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['shop', 'sku'],
                name='unique_shop_sku'
            )
        ]

    def __str__(self) -> str:
        return ''
