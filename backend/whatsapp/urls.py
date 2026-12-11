from django.urls import path
from payments.views import pagamentos

from . import views

urlpatterns = [
    path("send/<int:client_id>/", views.send_whatsapp_client, name="send_whatsapp_client"),
    path(
        "toggle-whatsapp-automation/",
        views.toggle_whatsapp_automation,
        name="toggle_whatsapp_automation",
    ),
    path(
        "get-whatsapp-automation-status/",
        views.get_whatsapp_automation_status,
        name="get_whatsapp_automation_status",
    ),
    path("pagamentos/", pagamentos),
]
