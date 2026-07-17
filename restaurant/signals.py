from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .email_notifications import (
    send_contact_message_notifications,
    send_reservation_notifications,
)
from .models import ContactMessage, Reservation


@receiver(post_save, sender=Reservation, dispatch_uid='reservation_email_notification')
def reservation_created(sender, instance, created, **kwargs):
    if created:
        reservation_id = instance.pk
        transaction.on_commit(
            lambda: send_reservation_notifications(reservation_id)
        )


@receiver(post_save, sender=ContactMessage, dispatch_uid='contact_email_notification')
def contact_message_created(sender, instance, created, **kwargs):
    if created:
        message_id = instance.pk
        transaction.on_commit(
            lambda: send_contact_message_notifications(message_id)
        )
