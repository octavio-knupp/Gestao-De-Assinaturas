from datetime import timedelta
from uuid import uuid4

from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.http import require_POST
from payments.models import Payment
from plans.models import Plan
from subscriptions.models import Subscription
from whatsapp.models import WhatsAppAutomation

from .models import Client

LIFETIME = timedelta(hours=1)
MAX_VISITS = 100
MAX_STARTS = 5
START_WINDOW = timedelta(minutes=10)
NAMES = (
    "Ana Lima",
    "Caio Prado",
    "Bia Luz",
    "Davi Campos",
    "Eva Melo",
    "Hugo Alves",
    "Iara Costa",
    "Igor Dias",
    "Júlia Reis",
    "Léo Ramos",
    "Lia Martins",
    "Luís Rosa",
    "Maya Leal",
    "Noah Vale",
    "Rita Silva",
    "Rui Souza",
    "Sara Lopes",
    "Theo Pires",
    "Vera Cruz",
    "Yuri Rocha",
)


def context(request):
    return {"demo_mode": settings.DEMO_MODE}


def seed(user):
    today = timezone.localdate()
    plan = Plan.objects.get(name="Bronze")
    sub = Subscription.objects.create(
        user=user, plan=plan, status="active", next_due_date=today + timedelta(days=20)
    )
    for days in (70, 40, 10):
        payment = Payment.objects.create(
            subscription=sub, plan=plan, amount=plan.price, status="paid", payment_method="demo"
        )
        Payment.objects.filter(pk=payment.pk).update(
            payment_date=timezone.now() - timedelta(days=days)
        )
    clients = []
    for index, name in enumerate(NAMES):
        first, last = name.split()
        clients.append(
            Client(
                owner=user,
                first_name=first,
                last_name=last,
                gender="FM"[index % 2],
                phone=f"000000000{index:02d}",
                monthly_fee=49 + 15 * (index % 6),
                due_date=today + timedelta(days=index - 5),
            )
        )
    Client.objects.bulk_create(clients)


@require_POST
@transaction.atomic
def start(request):
    if not settings.DEMO_MODE:
        raise Http404
    if request.user.is_authenticated:
        return redirect("dashboard_client")
    now = timezone.now()
    visitors = User.objects.filter(username__startswith="demo-", is_staff=False, is_superuser=False)
    expired = list(
        visitors.filter(date_joined__lte=now - LIFETIME).values_list("pk", flat=True)[:10]
    )
    visitors.filter(pk__in=expired).delete()
    Session.objects.filter(expire_date__lte=now).delete()
    # Only PythonAnywhere's load balancer supplies a trusted X-Real-IP.
    peer = request.META.get("REMOTE_ADDR", "")
    if settings.PYTHONANYWHERE:
        peer = request.META.get("HTTP_X_REAL_IP") or peer
    digest = salted_hmac("demo-start", peer, algorithm="sha256").hexdigest()[:24]
    prefix = f"demo-{digest}-"
    recent = visitors.filter(username__startswith=prefix, date_joined__gt=now - START_WINDOW)
    if recent.count() >= MAX_STARTS or visitors.count() >= MAX_VISITS:
        return render(request, "login_client.html", {"busy": True}, status=429)
    user = User.objects.create_user(
        username=f"{prefix}{uuid4().hex}", first_name="Visitante", last_name="Demo", date_joined=now
    )
    seed(user)
    login(request, user)
    request.session.set_expiry(now + LIFETIME)
    return redirect("dashboard_client")


@require_POST
@transaction.atomic
@login_required
def reset(request):
    user = request.user
    if not settings.DEMO_MODE or not user.username.startswith("demo-") or user.is_staff:
        raise Http404
    # Keep the initial deadline and bound the cost of repeated reseeding.
    if request.session.get("resets", 0) >= 10:
        return render(request, "login_client.html", {"reset_limit": True}, status=429)
    Client.objects.filter(owner=user).delete()
    Subscription.objects.filter(user=user).delete()
    WhatsAppAutomation.objects.filter(owner=user).delete()
    seed(user)
    request.session["resets"] = request.session.get("resets", 0) + 1
    # Persist before releasing SQLite's write lock, even for simultaneous reset requests.
    request.session.save()
    request.session.modified = False
    return redirect("dashboard_client")
