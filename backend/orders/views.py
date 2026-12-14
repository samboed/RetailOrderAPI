import openpyxl

from django.db import transaction
from rest_framework.exceptions import NotFound
from rest_framework.generics import (
    ListAPIView, RetrieveUpdateAPIView,
    CreateAPIView, RetrieveAPIView, DestroyAPIView, ListCreateAPIView
)
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from .models import Category, Product, ProductInfo, ProductParameter, OrderItem, Order, UserAddress, UserContact
from authentication.models import Shop
from .serializers import ProductInfoImportCSVSerializer, CatalogSerializer, ShopSerializer, \
    OrderItemsOutSerializer, CartItemInChangeQuantitySerializer, OrderSerializer, \
    OrderShortModelSerializer, OrderModelSerializer, CartInSerializer, SellerPriceListSerializer


class PriceListView(ListAPIView, CreateAPIView, DestroyAPIView):
    serializer_class = SellerPriceListSerializer
    parser_classes = [MultiPartParser]

    def get_queryset(self):
        return Product.objects.filter(shop=self.request.user.shop).all()

    def create(self, request, *args, **kwargs):
        if not request.user.shop:
            return Response({'status': False, 'message': 'Only for sellers'}, status=403)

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


class ProductListView(ListAPIView):
    queryset = Product.objects.all()
    serializer_class = CatalogSerializer


class ProductRetrieveView(RetrieveAPIView):
    queryset = Product.objects.all()
    serializer_class = CatalogSerializer


class ShopView(CreateAPIView, RetrieveUpdateAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer

    def get_object(self):
        shop = self.request.user.shop
        if not shop:
            raise NotFound({'message': 'Not found shop'})

        return shop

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

        valid_data = serializer.validated_data

        shop = serializer.create(valid_data)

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

        return Response(
            {'data': serializer.data}
        )


class ShopListView(ListAPIView):
    queryset = Shop.objects.all()
    serializer_class = ShopSerializer


class CartItemView(CreateAPIView, DestroyAPIView):
    queryset = OrderItem.objects.all()
    serializer_class = CartItemInChangeQuantitySerializer

    def create(self, request, product_id, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order, _ = Order.objects.get_or_create(user=request.user, status=Order.Status.BASKET)

        quantity = serializer.data['quantity']
        item = OrderItem.objects.filter(order=order, product_id=product_id).first()
        if quantity >= 0:
            if not item:
                OrderItem.objects.create(order=order, product_id=product_id, quantity=quantity)
            else:
                item.quantity += quantity
                item.save()

        order_items = OrderItem.objects.filter(order=order).all()

        page = self.paginate_queryset(order_items)

        serializer_order_item = OrderItemsOutSerializer(page)

        return self.get_paginated_response(serializer_order_item.data)

    def delete(self, request, product_id, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order, _ = Order.objects.get_or_create(user=request.user, status=Order.Status.BASKET)

        quantity = serializer.data['quantity']
        item = OrderItem.objects.filter(order=order, product_id=product_id).first()
        if item:
            new_quantity = item.quantity - quantity
            if new_quantity <= 0:
                item.delete()
            else:
                item.quantity = new_quantity
                item.save()

        order_items = OrderItem.objects.filter(order=order).all()

        page = self.paginate_queryset(order_items)

        serializer_order_item = OrderItemsOutSerializer(page)

        return self.get_paginated_response(serializer_order_item.data)


class CartItemsView(ListCreateAPIView, DestroyAPIView):
    serializer_class = OrderItemsOutSerializer

    def list(self, request, *args, **kwargs):
        order = Order.objects.filter(user=request.user, status=Order.Status.BASKET).first()

        if order:
            order_items = OrderItem.objects.filter(order=order).all()
        else:
            order_items = OrderItem.objects.none()

        page = self.paginate_queryset(order_items)
        if page is not None:
            out_serializer = self.get_serializer(page)
            return self.get_paginated_response(out_serializer.data)

        out_serializer = self.get_serializer(order_items)
        return Response(out_serializer.data)

    def create(self, request, *args, **kwargs):
        serializer = CartInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order, _ = Order.objects.get_or_create(user=request.user, status=Order.Status.BASKET)

        items = serializer.data['items']
        for item_data in items:
            product_id = item_data["product_id"]
            quantity = item_data["quantity"]

            item = OrderItem.objects.filter(order=order, product_id=product_id).first()
            if quantity >= 0:
                if not item:
                    OrderItem.objects.create(order=order, product_id=product_id, quantity=quantity)
                else:
                    item.quantity += quantity
                    item.save()

        order_items = OrderItem.objects.filter(order=order).all()

        page = self.paginate_queryset(order_items)
        if page is not None:
            out_serializer = self.get_serializer(page)
            return self.get_paginated_response(out_serializer.data)

        out_serializer = self.get_serializer(order_items)
        return Response(out_serializer.data)


    def delete(self, request, *args, **kwargs):
        serializer = CartInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order, _ = Order.objects.get_or_create(user=request.user, status=Order.Status.BASKET)

        items = serializer.data['items']
        for item_data in items:
            product_id = item_data["product_id"]
            quantity = item_data["quantity"]

            item = OrderItem.objects.filter(order=order, product_id=product_id).first()
            if item:
                new_quantity = item.quantity - quantity
                if new_quantity <= 0:
                    item.delete()
                else:
                    item.quantity = new_quantity
                    item.save()

        order_items = OrderItem.objects.filter(order=order).all()

        page = self.paginate_queryset(order_items)
        if page is not None:
            out_serializer = self.get_serializer(page)
            return self.get_paginated_response(out_serializer.data)

        out_serializer = self.get_serializer(order_items)
        return Response(out_serializer.data)


class OrderView(RetrieveAPIView, DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderModelSerializer


class OrdersView(ListAPIView, CreateAPIView):
    serializer_class = OrderSerializer

    def list(self, request, *args, **kwargs):
        orders = Order.objects.filter(user=request.user).exclude(status=Order.Status.BASKET).all()

        serializer = OrderShortModelSerializer(orders, many=True)

        self.paginate_queryset(orders)

        return self.get_paginated_response(serializer.data)

    def create(self, request, *args, **kwargs):
        in_serializer = self.get_serializer(data=request.data)
        in_serializer.is_valid(raise_exception=True)

        order, _ = Order.objects.get_or_create(user=request.user, status=Order.Status.BASKET)

        have_items = OrderItem.objects.filter(order=order).exists()
        if have_items:
            address_data = in_serializer.data['address']

            address = UserAddress.objects.create(
                country=address_data.get('country'),
                region=address_data.get('region'),
                city=address_data.get('city'),
                street=address_data.get('street'),
                house=address_data.get('house'),
                structure=address_data.get('structure'),
                building=address_data.get('building'),
                apartment=address_data.get('apartment'),
                postal_code=address_data.get('postal_code'),
                user=request.user
            )

            contact_data = in_serializer.data['contact']
            contact = UserContact.objects.create(
                phone=contact_data.get('phone'),
                email=contact_data.get('email'),
                user=request.user
            )

            order.address = address
            order.contact = contact
            order.status = Order.Status.PENDING
            order.save()
        else:
            return Response(
                {
                    "status": False,
                    "message": 'Cart is empty'
                }
            )

        out_serializer = OrderModelSerializer(order)

        return Response(
            {
                "data": out_serializer.data
            }
        )
