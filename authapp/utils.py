from twilio.rest import Client
from django.core.mail import send_mail
from django.conf import settings
import random
from django.core.mail import send_mail
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from .tokens import *
from datetime import timedelta
from django.utils import timezone

def generate_otp():
    return str(random.randint(100000, 999999))

def is_otp_valid(user, expiry_minutes=10):
    if user.otp_created:
        return timezone.now() <= user.otp_created + timedelta(minutes=expiry_minutes)
    return False

def send_otp_via_sms(phone_number, otp):
    account_sid = settings.TWILIO_ACCOUNT_SID
    auth_token = settings.TWILIO_AUTH_TOKEN
    from_number = settings.TWILIO_PHONE_NUMBER

    client = Client(account_sid, auth_token)
    message = client.messages.create(
        body=f"Your OTP is {otp}",
        from_=from_number,
        to=phone_number
    )
    return message.sid

def send_otp_via_email(email, otp):
    subject = "Your OTP Code"
    message = f"Your OTP is {otp}"
    from_email = settings.DEFAULT_FROM_EMAIL
    send_mail(subject, message, from_email, [email])


def send_sms(phone_number, message):
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=message,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=phone_number
        )
        print(f"SMS sent to {phone_number}: SID {message.sid}")
    except Exception as e:
        print(f"Failed to send SMS to {phone_number}: {e}")


def send_verification_email(request, user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)
    verify_url = reverse('email-verify', kwargs={'uidb64': uid, 'token': token})
    full_url = f"http://{request.get_host()}{verify_url}"

    send_mail(
        subject='Verify your email',
        message=f'Click this link to verify your email: {full_url}',
        from_email='noreply@example.com',
        recipient_list=[user.email],
        fail_silently=False,
    )
