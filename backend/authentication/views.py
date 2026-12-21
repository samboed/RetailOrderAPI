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


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request, *args, **kwargs):
        serializer = LoginSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        user = authenticate(request, **validated_data)
        if not user:
            return Response(
                {
                    'detail': 'Email or password is incorrect.'
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.email_verified:
            return Response(
                {
                    "detail": "Email address is not verified."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                'user_id': user.id,
                'email': user.email,
                'token': token.key
            },
            status=status.HTTP_200_OK
        )


class LogoutView(APIView):

    def post(self, request, *args, **kwargs):
        request.user.auth_token.delete()

        return Response(
            {
                'detail': 'Successfully logged out.'
            },
            status=status.HTTP_200_OK
        )

