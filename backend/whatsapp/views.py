import json

from clients.models import Client
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST, require_safe

from .models import WhatsAppAutomation
from .services import conversation_url, get_status_and_message


@login_required
@require_POST
def send_whatsapp_client(request, client_id):
    client = get_object_or_404(Client, pk=client_id, owner=request.user)
    _, message = get_status_and_message(client)
    if settings.DEMO_MODE and message:
        messages.info(request, f"Simulação de WhatsApp — {message}")
        return redirect("list_clients")
    if message:
        try:
            return redirect(conversation_url(client.phone, message))
        except ValueError:
            messages.error(request, "Confira o telefone do cliente antes de enviar.")
    else:
        messages.info(request, "Este cliente está em dia.")
    return redirect("list_clients")


@login_required
@require_POST
def toggle_whatsapp_automation(request):
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeError):
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("active"), bool):
        return JsonResponse({"error": "Informe um valor booleano em active."}, status=400)

    automation, _ = WhatsAppAutomation.objects.update_or_create(
        owner=request.user,
        defaults={"active": data["active"]},
    )
    return JsonResponse({"active": automation.active})


@login_required
@require_safe
def get_whatsapp_automation_status(request):
    active = WhatsAppAutomation.objects.filter(owner=request.user, active=True).exists()
    return JsonResponse({"active": active})
