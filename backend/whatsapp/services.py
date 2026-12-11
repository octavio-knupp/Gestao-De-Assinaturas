import re
from urllib.parse import urlencode

from clients.status import due_status
from django.utils import timezone

REMINDERS = {
    "vencido": "Sua assinatura está vencida. Regularize o pagamento para reativar o serviço.",
    "vence_hoje": "Sua assinatura vence hoje. Evite a suspensão e renove agora.",
    "vence_breve": "Sua assinatura irá vencer em breve. Renove antecipadamente para evitar interrupções.",
}


def get_status_and_message(client, today=None):
    status = due_status(client.due_date, today or timezone.localdate())
    reminder = REMINDERS.get(status)
    return status, f"Olá {client.first_name},\n\n{reminder}" if reminder else None


def normalize_phone(phone):
    digits = re.sub(r"[^0-9]", "", phone)
    if phone.strip().startswith("+") and 8 <= len(digits) <= 15:
        return digits
    if len(digits) in (10, 11):
        return f"55{digits}"
    if digits.startswith("55") and len(digits) in (12, 13):
        return digits
    raise ValueError("Telefone inválido.")


def conversation_url(phone, message):
    return f"https://wa.me/{normalize_phone(phone)}?{urlencode({'text': message})}"
