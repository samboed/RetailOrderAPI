from django.http.response import JsonResponse
from rest_framework import status
from rest_framework.views import APIView

from .models import Product


class ProductCreateView(APIView):
    def post(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse(
                {
                    'status': False,
                    'message': ""
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if request.user.