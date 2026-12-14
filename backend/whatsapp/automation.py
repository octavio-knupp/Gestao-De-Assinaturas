from datetime import timedelta

from clients.models import Client
from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .services import get_status_and_message, normalize_phone


def send_due_reminders(owner, send, on_error):
    if settings.DEMO_MODE:
        return
    today = timezone.localdate()
    clients = Client.objects.filter(
        owner=owner,
        owner__whatsapp_automation__active=True,
        due_date__lte=today + timedelta(days=3),
    ).filter(Q(last_whatsapp_sent__isnull=True) | Q(last_whatsapp_sent__lt=today))
    for client in clients.iterator(chunk_size=100):
        _, message = get_status_and_message(client, today)
        try:
            send(f"+{normalize_phone(client.phone)}", message)
        except Exception:
            on_error(client.pk)
        else:
            Client.objects.filter(pk=client.pk).update(last_whatsapp_sent=today)
