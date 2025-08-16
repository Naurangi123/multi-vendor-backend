from django.core.mail import send_mail
from twilio.rest import Client
from django.conf import settings

def send_email_notification(to_email, subject, message):
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [to_email],
        fail_silently=False,
    )

def send_sms_notification(to_number, message):
    try:
        print(f"Sending SMS to {to_number}")
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        print("client",client)
        msg = client.messages.create(
            body=message,
            from_=settings.TWILIO_PHONE_NUMBER,
            to=to_number
        )
        print("msg",msg)
        print("SMS sent successfully. SID:", msg.sid)
    except Exception as e:
        print("SMS failed:", e)



from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile
import os

# def resize_image(image_file, size=(800, 800)):
#     """
#     Resize the image to the specified size, preserving original format.
#     Returns a ContentFile with the resized image.
#     """
#     img = Image.open(image_file)
#     img = img.convert('RGB') if img.mode != 'RGB' else img
#     img.thumbnail(size, Image.ANTIALIAS)

#     # Get the original format (default to JPEG if unrecognized)
#     original_format = img.format if img.format else 'JPEG'
#     extension = os.path.splitext(image_file.name)[-1] or '.jpg'
#     if original_format.upper() not in ['JPEG', 'PNG', 'WEBP']:
#         original_format = 'JPEG'
#         extension = '.jpg'

#     buffer = BytesIO()
#     img.save(buffer, format=original_format)
#     resized_image = ContentFile(buffer.getvalue())
#     resized_image.name = os.path.splitext(image_file.name)[0] + extension

#     return resized_image


def resize_image(image_file, size=(400, 400)):
    img = Image.open(image_file)

    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGBA')

    img.thumbnail(size, Image.Resampling.LANCZOS)

    buffer = BytesIO()
    img.save(buffer, format='PNG')

    original_name = os.path.splitext(image_file.name)[0]
    new_name = f"{original_name}.png"

    return ContentFile(buffer.getvalue(), name=new_name)


 