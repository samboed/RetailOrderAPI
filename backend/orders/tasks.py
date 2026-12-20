from celery import shared_task
from django.core.mail import send_mail


@shared_task
def send_email(user_email:str, subject: str, message:str,):
    send_mail(
        subject=subject,
        message=message,
        from_email=None,
        recipient_list=[user_email],
        fail_silently=False
    )