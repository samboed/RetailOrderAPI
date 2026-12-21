from django.urls import path

from .views import (
    RegisterView,
    ConfirmEmailView,
    LoginView,
    LogoutView,
    AccountRecoveryView,
    ChangePasswordView
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('verify-email/<str:uidb64>/<str:token>', ConfirmEmailView.as_view(), name='verify-email'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('account-recovery/', AccountRecoveryView.as_view(), name='account-recovery'),
    path('change-password/<str:uidb64>/<str:token>', ChangePasswordView.as_view(), name='change-password')
]
