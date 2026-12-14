from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    *([] if settings.DEMO_MODE else [path("admin/", admin.site.urls)]),
    path("", include("clients.urls")),
    path("whatsapp/", include("whatsapp.urls")),
    path("payments/", include("payments.urls")),
]
