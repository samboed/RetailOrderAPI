from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.filters import OrderingFilter
from rest_framework.generics import RetrieveAPIView, DestroyAPIView, ListAPIView, CreateAPIView
from rest_framework.response import Response

from orders.models import Order, OrderItem, UserAddress, UserContact
from orders.serializers import OrderOutSerializer, OrderInSerializer, OrderShortOutSerializer
from backend.tasks import send_email


class OrderView(RetrieveAPIView, DestroyAPIView):
    queryset = Order.objects.all()
    serializer_class = OrderOutSerializer


class OrdersView(ListAPIView, CreateAPIView):
    serializer_class = OrderShortOutSerializer
    filter_backends = (DjangoFilterBackend, OrderingFilter, )
    filterset_fields = ('status', )
    ordering_fields = ('created_at', 'updated_at', )
    ordering = ('-created_at', )

    def get_queryset(self):
        return Order.objects.filter(
            user=self.request.user
        ).exclude(status=Order.Status.BASKET)

    def create(self, request, *args, **kwargs):
        in_serializer = OrderInSerializer(data=request.data)
        in_serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            order, _ = Order.objects.get_or_create(user=request.user, status=Order.Status.BASKET)

            order_items = (
                OrderItem.objects
                .select_related(
                    'product__shop',
                    'product__product_info',
                    'product__shop__user'
                )
                .filter(order=order)
            )

            if order_items:
                error_product_ids= []

                for order_item in order_items:
                    if (order_item.product.shop.is_accepting_orders is False or
                        order_item.product.product_info.quantity < order_item.quantity):
                        error_product_ids.append(order_item.product.id)

                if error_product_ids:
                    OrderItem.objects.filter(order=order, product_id__in=error_product_ids).delete()
                    return Response({
                        'status': False,
                        'message': f'Products with ids -{error_product_ids} cannot be ordered '
                                   f'and have been removed from your cart'
                    }, status=status.HTTP_400_BAD_REQUEST)

                for order_item in order_items:
                    order_item.product.product_info.quantity -= order_item.quantity
                    order_item.save()

                address_data = in_serializer.validated_data['address']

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

                contact_data = in_serializer.validated_data['contact']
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

            out_serializer = OrderOutSerializer(order)

        order_id = order.id

        seller_email = order_items[0].product.shop.user.email
        seller_mail_subject = f"New order № {order_id}"
        seller_mail_message = f"New order № {order_id}, client is waiting for a response"
        send_email.delay(seller_email, seller_mail_subject, seller_mail_message)

        shop_name = order_items[0].product.shop.name
        client_email = request.user.email
        client_first_name = request.user.first_name
        client_mail_subject = f"Your order № {order_id} was accepted"
        client_mail_message = (f"{client_first_name}, waiting for a response "
                               f"from the {shop_name!r} regarding order № {order_id}")
        send_email.delay(client_email, client_mail_subject, client_mail_message)

        return Response(
            {
                "data": out_serializer.data
            }
        )
