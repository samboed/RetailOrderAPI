from celery import shared_task
from django.core.mail import send_mail


@shared_task
def send_email(recipient_email:str, subject: str, message:str):
    send_mail(
        subject=subject,
        message=message,
        from_email=None,
        recipient_list=[recipient_email],
        fail_silently=False
    )
