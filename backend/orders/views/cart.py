from rest_framework.generics import CreateAPIView, DestroyAPIView, ListCreateAPIView
from rest_framework.response import Response

from orders.models import OrderItem, Order, Product
from orders.serializers import CartItemInChangeQuantitySerializer, OrderItemsOutSerializer, CartInSerializer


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
            order_items = OrderItem.objects.filter(order=order).order_by('product_id').all()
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

            if quantity >= 0:
                product = (
                    Product.objects
                    .select_related('shop', 'product_info')
                    .filter(id=product_id).first()
                )
                if (product and
                        product.product_info.quantity > 0 and
                        product.shop.is_accepting_orders):
                    order_item, created = OrderItem.objects.get_or_create(
                        order=order, product=product, quantity=quantity)

                    if not created:
                        order_item.quantity += quantity
                        order_item.save()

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
