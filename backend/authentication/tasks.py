import datetime

from celery import shared_task
from django.utils import timezone

from .models import User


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
