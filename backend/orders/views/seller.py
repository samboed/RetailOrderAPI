import openpyxl
from django.db import transaction
from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.generics import ListAPIView, CreateAPIView, DestroyAPIView, RetrieveUpdateAPIView
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from orders.models.shop import Shop
from orders.models import Product, Category, ProductInfo, ProductParameter, OrderItem, Order
from orders.serializers import (
    SellerPriceListSerializer,
    ProductInfoImportCSVSerializer,
    ShopSerializer, OrderOutSerializer
)


class IsSeller(BasePermission):
    message = 'Only for sellers'

    def has_permission(self, request, view):
        return request.user and request.user.shop


class PriceListView(ListAPIView, CreateAPIView, DestroyAPIView):
    serializer_class = SellerPriceListSerializer
    parser_classes = [MultiPartParser]
    permission_classes = [IsSeller]

    def get_queryset(self):
        return Product.objects.filter(shop=self.request.user.shop)

    def create(self, request, *args, **kwargs):
        xlsx_file = request.FILES.get('file')
        if not xlsx_file:
            return Response({'status': False, 'message': 'No file'}, status=400)

        if not xlsx_file.name.endswith('.xlsx'):
            return Response({'status': False, 'message': 'Incorrect format'}, status=400)

        workbook = openpyxl.load_workbook(filename=xlsx_file, data_only=True)

        base_fields = {'sku', 'name', 'model', 'price_opt', 'price_rrc', 'quantity'}

        error_details = []
        for sheet_name in workbook.sheetnames:
            if sheet_name.lower() == 'instruction':
                continue

            sheet = workbook[sheet_name]

            headers = tuple(next(sheet.iter_rows(min_row=1, values_only=True)))

            if not headers or not base_fields.issubset(headers):
                error_details.append({f'Required columns are missed: {base_fields} in sheet {sheet_name!r}'})

            try:
                with transaction.atomic():
                    for row_num, row in enumerate(
                            sheet.iter_rows(min_row=2, values_only=True), start=2):
                        data = dict(zip(headers, row))
                        data.update({'category': sheet_name})
                        serializer = ProductInfoImportCSVSerializer(data=data)
                        if not serializer.is_valid():
                            error_details.append(f'Error on row {row_num} in sheet {sheet_name!r}: {serializer.errors}')
                            continue

                        valid_data = serializer.validated_data

                        category, _ = Category.objects.get_or_create(name=valid_data['category'])
                        category.shops.add(request.user.shop.id)

                        product_info = ProductInfo.objects.create(
                            model=valid_data['model'],
                            price_opt=valid_data['price_opt'],
                            price_rrc=valid_data['price_rrc'],
                            quantity=valid_data['quantity'],

                        )

                        for key in serializer.fields:
                            data.pop(key)

                        parameter_ids = []
                        for key, value in data.items():
                            if key not in base_fields and value and str(value).strip():
                                parameter, _ = ProductParameter.objects.update_or_create(
                                    name=key.strip(),
                                    value=str(value).strip()
                                )
                                parameter_ids.append(parameter.id)

                        product_info.parameters.set(parameter_ids)

                        product, _ = Product.objects.update_or_create(
                            shop=request.user.shop,
                            sku=valid_data['sku'],
                            defaults={
                                'name': valid_data['name'],
                                'category': category,
                                'product_info': product_info
                            }
                        )

            except ValueError as e:
                error_details.append(str(e))

        if error_details:
            return Response({'status': False, 'errors': error_details})

        return Response({'status': True})

    def destroy(self, request, *args, **kwargs):
        ...


class ShopView(CreateAPIView, RetrieveUpdateAPIView, DestroyAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer

    def get_object(self):
        shop = self.request.user.shop
        if not shop:
            raise NotFound({'message': 'Not found shop'})

        return shop

    def get_permissions(self):
        base_permissions = super().get_permissions()

        if self.request.method == 'POST':
            return base_permissions

        return [*base_permissions, IsSeller()]

    def retrieve(self, request, *args, **kwargs):
        shop = self.get_object()

        serializer = self.get_serializer(shop)

        return Response(
            {'data': serializer.data}
        )

    def create(self, request, *args, **kwargs):
        if request.user.shop:
            return Response(
                {'message': f'Shop is exist'}, status=400
            )

        serializer = ShopSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {'message': f'{serializer.errors}'}, status=409
            )

        shop = serializer.save()

        request.user.shop = shop
        request.user.save()

        return Response(
            {'data': serializer.data}
        )

    def update(self, request, *args, **kwargs):
        shop = Shop.objects.get(id=request.user.shop.id)
        serializer = ShopSerializer(shop, data=request.data, partial=True)

        if not serializer.is_valid(raise_exception=False):
            return Response(
                {'message': f'{serializer.errors}'}, status=409
            )

        serializer.save()

        return Response(
            {'data': serializer.data}
        )

    def destroy(self, request, *args, **kwargs):
        shop = Shop.objects.get(id=request.user.shop.id)

        serializer = ShopSerializer(shop)

        if serializer.instance:
            serializer.instance.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)


class ShopListView(ListAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ('name', )
    ordering_fields = ('name', )


class OrderListView(ListAPIView):
    serializer_class = OrderOutSerializer
    filter_backends = (DjangoFilterBackend, OrderingFilter,)
    filterset_fields = ('status',)
    ordering_fields = ('created_at', 'updated_at',)
    ordering = ('-created_at',)

    def get_queryset(self):
        shop = self.request.user.shop

        order_items_queryset = (
            OrderItem.objects.
            select_related('product').
            filter(product__shop=shop)
        )

        return (
            Order.objects
            .filter(id__in=order_items_queryset.values('order_id'))
            .prefetch_related(Prefetch("order_items", queryset=order_items_queryset))
            .exclude(status=Order.Status.BASKET)
        )
