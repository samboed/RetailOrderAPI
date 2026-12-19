from django.db import models

from backend import settings
from .product import Product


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
    )
    structure = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='House'
    )
    building = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='House'
    )
    apartment = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        verbose_name='Apartment'
    )
    postal_code = models.CharField(
        max_length=20,
        null=False,
        verbose_name='Postal Code'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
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
        return ', '.join(parts)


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
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='contacts',
        verbose_name='User'
    )

    def __str__(self):
        return f'phone number: {self.phone} | e-mail: {self.email}'


class Order(models.Model):
    class Status(models.TextChoices):
        BASKET = 'basket', 'Basket'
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
        default=Status.BASKET,
        verbose_name='Status'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='User'
    )
    contact = models.ForeignKey(
        UserContact,
        null=True,
        on_delete=models.DO_NOTHING,
        related_name='orders',
        verbose_name='User Contact'
    )
    address = models.ForeignKey(
        UserAddress,
        null=True,
        on_delete=models.DO_NOTHING,
        related_name='orders',
        verbose_name='User Address'
    )


class OrderItem(models.Model):
    pk = models.CompositePrimaryKey(
        "order", "product"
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

    def __str__(self):
        return self.product.__str__()



