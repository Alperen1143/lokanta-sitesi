import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import ContactMessage, Reservation, RestaurantProfile
from .site_content import build_site_content

logger = logging.getLogger('restaurant.email')


def _restaurant_name():
    return (
        RestaurantProfile.objects.values_list('restaurant_name', flat=True).first()
        or 'Lokanta'
    )


def _safe_send(*, subject, recipient, text_template, html_template, context, event):
    if not recipient:
        logger.warning('%s e-postası gönderilmedi: alıcı adresi tanımlı değil.', event)
        return False
    try:
        email = EmailMultiAlternatives(
            subject=subject.replace('\r', ' ').replace('\n', ' '),
            body=render_to_string(text_template, context),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )
        email.attach_alternative(render_to_string(html_template, context), 'text/html')
        email.send(fail_silently=False)
        return True
    except Exception:
        logger.exception('%s e-postası gönderilemedi.', event)
        return False


def send_reservation_notifications(reservation_id):
    try:
        reservation = Reservation.objects.get(pk=reservation_id)
    except Reservation.DoesNotExist:
        logger.warning('Rezervasyon bildirimi atlandı: kayıt bulunamadı (id=%s).', reservation_id)
        return

    profile = RestaurantProfile.objects.first()
    content = build_site_content(profile)
    context = {
        'reservation': reservation,
        'restaurant_name': content['restaurant_name'],
        'site_content': content,
    }
    _safe_send(
        subject=f'Yeni rezervasyon talebi #{reservation.pk}',
        recipient=settings.RESTAURANT_NOTIFICATION_EMAIL,
        text_template='restaurant/emails/reservation_owner.txt',
        html_template='restaurant/emails/reservation_owner.html',
        context=context,
        event='Rezervasyon işletme bildirimi',
    )
    if reservation.email:
        _safe_send(
            subject=f'{content["reservation_email_subject"]} — {context["restaurant_name"]}',
            recipient=reservation.email,
            text_template='restaurant/emails/reservation_customer.txt',
            html_template='restaurant/emails/reservation_customer.html',
            context=context,
            event='Rezervasyon kullanıcı bilgilendirmesi',
        )


def send_contact_message_notifications(message_id):
    try:
        contact_message = ContactMessage.objects.get(pk=message_id)
    except ContactMessage.DoesNotExist:
        logger.warning('İletişim bildirimi atlandı: kayıt bulunamadı (id=%s).', message_id)
        return

    context = {
        'contact_message': contact_message,
        'restaurant_name': _restaurant_name(),
    }
    _safe_send(
        subject=f'Yeni iletişim mesajı #{contact_message.pk}',
        recipient=settings.RESTAURANT_NOTIFICATION_EMAIL,
        text_template='restaurant/emails/contact_owner.txt',
        html_template='restaurant/emails/contact_owner.html',
        context=context,
        event='İletişim işletme bildirimi',
    )
