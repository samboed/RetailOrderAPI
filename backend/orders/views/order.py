from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from rest_framework.generics import RetrieveAPIView, DestroyAPIView, ListAPIView, CreateAPIView
from rest_framework.response import Response

from orders.models import Order, OrderItem, UserAddress, UserContact
from orders.serializers import OrderModelSerializer, OrderSerializer, OrderShortModelSerializer


class OrderView(RetrieveAPIView, DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderModelSerializer


class OrdersView(ListAPIView, CreateAPIView):
    serializer_class = OrderSerializer
    filter_backends = (DjangoFilterBackend, OrderingFilter, )
    filterset_class = ('status', )
    ordering_fields = ('created_at', 'updated_at', )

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
