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
        verbose_name='Name'
    )

    shops = models.ManyToManyField(
        Shop
    )

    def __str__(self):
        return self.name
