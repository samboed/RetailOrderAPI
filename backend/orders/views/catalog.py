import django_filters

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter
from rest_framework.generics import ListAPIView, RetrieveAPIView

from orders.models import Product
from orders.serializers import CatalogSerializer


class ProductFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(method='noop')
    shop = django_filters.CharFilter(method='noop')

    price_opt = django_filters.RangeFilter(method='noop')
    price_rrc = django_filters.RangeFilter(method='noop')

    class Meta:
        model = Product
        fields = [
            'category',
            'shop',
            'price_opt',
            'price_rrc'
        ]

    def noop(self, queryset, name, value):
        return queryset

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        data = self.form.cleaned_data

        conditions = {
            'shop__is_accepting_orders': True,
            'product_info__quantity__gt': 0
        }

        category_name = data.get('category')
        if category_name:
            conditions['category__name'] = category_name

        shop_name = data.get('shop')
        if shop_name:
            conditions['shop__name__icontains'] = shop_name

        price_opt = data.get('price_opt')
        if price_opt:
            if price_opt.start is not None:
                conditions['product_info__price_opt__gte'] = price_opt.start
            if price_opt.stop is not None:
                conditions['product_info__price_opt__lte'] = price_opt.stop

        price_rrc = data.get('price_rrc')
        if price_rrc:
            if price_rrc.start is not None:
                conditions['product_info__price_rrc__gte'] = price_rrc.start
            if price_rrc.stop is not None:
                conditions['product_info__price_rrc__lte'] = price_rrc.stop

        return queryset.filter(**conditions).distinct()


class ProductListView(ListAPIView):
    queryset = (
        Product.objects
        .select_related('shop', 'category')
        .order_by('id')
    )
    serializer_class = CatalogSerializer
    filter_backends = (DjangoFilterBackend, SearchFilter, )
    filterset_class = ProductFilter
    search_fields = ('name', )


class ProductRetrieveView(RetrieveAPIView):
    queryset = (
        Product.objects
        .filter(
            shop__is_accepting_orders=True,
            product_info__quantity__gt=0
        )
        .select_related('shop', 'category')
        .distinct()
    )
    serializer_class = CatalogSerializer
