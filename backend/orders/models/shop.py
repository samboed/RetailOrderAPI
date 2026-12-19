from django.db import models


class Shop(models.Model):
    name = models.CharField(
        max_length=100,
        null=False,
        verbose_name='Name'
    )
    url = models.URLField(
        null=True,
        unique=True,
        verbose_name='URL'
    )
    is_accepting_orders = models.BooleanField(
        null=False,
        default=True,
        verbose_name='Accepting Orders'
    )

    def __str__(self) -> str:
        return self.name
