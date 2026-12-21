import uuid

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password, password_changed
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str
from django.urls import reverse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework.response import Response

from .exceptions import InvalidTokenError, PasswordValidationError
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    AccountRecoverySerializer,
    ChangePasswordSerializer
)
from .models import User
from backend.tasks import send_email



class RegisterView(GenericAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        user = serializer.create(**serializer.validated_data)
        uid = urlsafe_base64_encode(force_bytes(user.id))
        confirm_token = default_token_generator.make_token(user)

        activation_link = request.build_absolute_uri(
            reverse(
                'verify-email',
                kwargs={'uidb64': uid, 'token': confirm_token}
            )
        )

        send_registration_confirm_email.delay(user.email, activation_link)

        return Response(status=200)


@api_view(['GET'])
@permission_classes([AllowAny])
def confirm_email(request, uidb64: str, token: str):
    user_id = urlsafe_base64_decode(uidb64)

    user = User.objects.get(id=user_id)
    if not user:
        return Response(status=400)

    if not default_token_generator.check_token(user, token):
        return Response(status=400)

    user.email_verified = True
    user.save()

    return Response(status=200)


class LoginView(GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        email = validated_data.get('email')
        password = validated_data.get('password')

        user = User.objects.filter(email=email).first()
        if not user or not user.check_password(password):
            return Response(status=401)

        if not user.email_verified:
            return Response(
                {"message": "Account is not activated"},
                status=401
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response({'token': token.key}, status=200)


class LogoutView(APIView):

    def post(self, request, *args, **kwargs):
        request.user.auth_token.delete()

        return Response(status=200)
        return Response(
            {
                'detail': 'Successfully logged out.'
            },
            status=status.HTTP_200_OK
        )

