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

    )

    def __str__(self):
        return self.name
