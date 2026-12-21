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


def create_token_link(request: Request, user: User, view_name: str) -> str:
    uid = urlsafe_base64_encode(force_bytes(user.id))
    token = default_token_generator.make_token(user)

    return request.build_absolute_uri(
        reverse(
            view_name,
            kwargs={'uidb64': uid, 'token': token}
        )
    )


def validate_user_password(password: str, user: User | None = None):
    try:
        validate_password(password, user)
    except ValidationError as ex:
        raise PasswordValidationError({'password': list(ex.messages)})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request, *args, **kwargs):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validate_user_password(serializer.validated_data['password'])

        user = serializer.save()

        verify_link = create_token_link(request, user, view_name='verify-email')

        subject = "Confirm your email address"
        message = f"Confirm your email address - {verify_link}"
        send_email.delay(user.email, subject, message)

        return Response(
            {
                'id': user.id,
                'email': user.email,
                'detail': 'Account created. Please check your email to confirm your address.'
            },
            status=status.HTTP_201_CREATED
        )


class ConfirmEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request, uidb64: str, token: str, *args, **kwargs):
        try:
            user_id = uuid.UUID(force_str(urlsafe_base64_decode(uidb64)))
        except (TypeError, ValueError, UnicodeDecodeError):
            raise InvalidTokenError()

        user = User.objects.filter(id=user_id).first()
        if not user:
            raise InvalidTokenError()

        if user.email_verified:
            return Response(
                {
                    'detail': 'Email is already verified.'
                },
                status=status.HTTP_200_OK
            )

        if not default_token_generator.check_token(user, token):
            raise InvalidTokenError()

        user.email_verified = True
        user.save()

        return Response(
            {
                'detail': 'Email successfully verified.'
            },
            status=status.HTTP_200_OK
        )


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


class AccountRecoveryView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request, *args, **kwargs):
        serializer = AccountRecoverySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_email = serializer.validated_data['email']

        user = User.objects.filter(email=user_email).first()
        if user:
            confirm_link = create_token_link(request, user, view_name='change-password')

            subject = "Password change confirmation"
            message = f"Follow the link to change your password - {confirm_link}"
            send_email.delay(user.email, subject, message)

        return Response(
            {
                'detail': 'Password reset e-mail has been sent.'
            },
            status=status.HTTP_200_OK
        )


class ChangePasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request, uidb64: str, token: str, *args, **kwargs):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user_id = uuid.UUID(force_str(urlsafe_base64_decode(uidb64)))
        except (TypeError, ValueError, UnicodeDecodeError):
            raise InvalidTokenError()

        user = User.objects.filter(id=user_id).first()
        if not user:
            raise InvalidTokenError()

        if not default_token_generator.check_token(user, token):
            raise InvalidTokenError()

        new_user_password = serializer.validated_data['password']

        validate_user_password(new_user_password, user)

        user.set_password(new_user_password)
        user.save()

        Token.objects.filter(user=user).delete()
        password_changed(new_user_password, user)

        subject = "Your password has been changed"
        message = (f"Hello, {user.first_name.capitalize()}\n\n"
                   f"The password for your account {user.email} was recently changed.\n\n"
                   f"If you made this change, you can safely ignore this email.\n"
                   f"If you did not change your password, please reset it "
                   f"immediately or contact our support team.")
        send_email.delay(user.email, subject, message)

        return Response(
            {
                'detail': 'Password has been reset with the new password.'
            },
            status=status.HTTP_200_OK
        )
