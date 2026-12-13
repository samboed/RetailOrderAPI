from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.core.mail import send_mail
from django.urls import reverse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework.response import Response

from .serializers import RegisterSerializer, LoginSerializer
from .models import User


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

        send_mail(
            subject="Confirm your email address",
            message=f"Confirm your email address - {activation_link}",
            from_email=None,
            recipient_list=[user.email],
            fail_silently=False
        )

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

        user = User.objects.get(email=email)
        if not user:
            return Response(status=401)

        if not user.check_password(password):
            return Response(status=401)

        if not user.email_verified:
            return Response(
                {"message": "Account is not activated"},
                status=401
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response({'token': token.key}, status=200)


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        if not request.user.is_anonymous:
            request.user.auth_token.delete()

        return Response(status=200)
