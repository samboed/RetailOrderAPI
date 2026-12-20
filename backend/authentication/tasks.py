import datetime

from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone

from .models import User


@shared_task
def send_registration_confirm_email(user_email:str, activation_link: str):
    send_mail(
        subject="Confirm your email address",
        message=f"Confirm your email address - {activation_link}",
        from_email=None,
        recipient_list=[user_email],
        fail_silently=False
    )


@shared_task
def delete_unverified_user():
    deadline = timezone.now() - datetime.timedelta(hours=1)
    deleted_count, _ = User.objects.filter(
        email_verified=False,
        date_joined__lt=deadline,
        is_staff=False,
        is_superuser=False
    ).delete()
    return f"Deleted {deleted_count} unverified users"
