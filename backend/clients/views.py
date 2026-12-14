from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from plans.models import Plan
from subscriptions.models import Subscription

from .forms import ClientForm, RegistrationForm
from .models import Client, UserProfile
from .status import due_status, due_status_filters


@require_http_methods(["GET", "HEAD", "POST"])
def create_client(request):
    if settings.DEMO_MODE:
        raise Http404
    data = request.POST if request.method == "POST" else None
    if data is not None and not data.get("phone") and data.get("telefone"):
        data = data.copy()
        data["phone"] = data["telefone"]
    form = RegistrationForm(data)
    if form.is_valid():
        plan = Plan.objects.filter(name__iexact="Bronze").first()
        if plan is None:
            form.add_error(None, "Cadastro temporariamente indisponível.")
        else:
            cleaned = form.cleaned_data
            try:
                with transaction.atomic():
                    user = User.objects.create_user(
                        username=cleaned["email"],
                        email=cleaned["email"],
                        password=cleaned["password"],
                        first_name=cleaned["first_name"],
                        last_name=cleaned["last_name"],
                    )
                    UserProfile.objects.create(user=user, phone=cleaned["phone"])
                    Subscription.objects.create(
                        user=user,
                        plan=plan,
                        next_due_date=timezone.localdate() + timedelta(days=30),
                    )
            except IntegrityError:
                if not User.objects.filter(username__iexact=cleaned["email"]).exists():
                    raise
                form.add_error("email", "Este email já está cadastrado.")
            else:
                messages.success(request, "Conta criada. Entre para continuar.")
                return redirect("login_client")
    return render(request, "create_client.html", {"form": form})


@require_http_methods(["GET", "HEAD", "POST"])
def login_client(request):
    if settings.DEMO_MODE:
        if request.user.is_authenticated:
            return redirect("dashboard_client")
        return render(request, "login_client.html")
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        if len(email) <= 150 and len(password) <= 4096:
            legacy_username = User.objects.filter(username__iexact=email).values_list(
                "username",
                flat=True,
            )[:2]
            candidates = list(legacy_username)
            username = candidates[0] if len(candidates) == 1 else email
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect("dashboard_client")
        return render(request, "login_client.html", {"erro": "Email ou senha inválidos."})
    return render(request, "login_client.html")


@login_required
@require_POST
def logout_client(request):
    logout(request)
    return redirect("login_client")


def capacity_context(user, total_clients):
    subscription = Subscription.objects.select_related("plan").filter(user=user).first()
    plan = subscription.plan if subscription else None
    max_clients = plan.max_clients if plan else None
    if settings.DEMO_MODE and plan:
        max_clients = min(max_clients or 100, 100)
    percentage = min(total_clients * 100 // max_clients, 100) if max_clients else 0
    return {
        "subscription": subscription,
        "plan": plan,
        "total_clients": total_clients,
        "max_clients": max_clients,
        "percentage": percentage,
    }


@login_required
@require_safe
def home_client(request):
    total = Client.objects.filter(owner=request.user).count()
    return render(request, "home_client.html", capacity_context(request.user, total))


@login_required
@require_safe
def dashboard_client(request):
    today = timezone.localdate()
    clients = Client.objects.filter(owner=request.user)
    filters = due_status_filters(today)
    metrics = clients.aggregate(
        total_clients=Count("pk"),
        faturamento_mensal=Sum("monthly_fee", default=Decimal("0.00")),
        valor_vencido=Sum("monthly_fee", filter=filters["vencido"], default=Decimal("0.00")),
        **{f"clients_{status}": Count("pk", filter=query) for status, query in filters.items()},
    )
    return render(
        request,
        "dashboard_client.html",
        {
            **metrics,
            **capacity_context(request.user, metrics["total_clients"]),
            "ultimos_clientes": clients.order_by("-created_at", "-pk")[:5],
            "proximos_vencimentos": clients.filter(due_date__gte=today).order_by("due_date", "pk")[
                :5
            ],
        },
    )


@login_required
@require_safe
def list_clients(request):
    today = timezone.localdate()
    search = request.GET.get("pesquisa", "").strip()[:100]
    filters = due_status_filters(today)
    status = request.GET.get("status", "todos")
    clients = Client.objects.filter(owner=request.user).order_by("pk")
    if search:
        clients = clients.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(phone__icontains=search),
        )
    if status in filters:
        clients = clients.filter(filters[status])
    else:
        status = "todos"

    page = Paginator(clients, 15).get_page(request.GET.get("page"))
    page.object_list = [
        {"client": client, "status": due_status(client.due_date, today)} for client in page
    ]
    return render(
        request,
        "list_client.html",
        {
            "clients_status": page,
            "status_selected": status,
            "pesquisa": search,
        },
    )


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def cadastro_client(request):
    form = ClientForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        with transaction.atomic():
            subscription = (
                Subscription.objects.select_for_update().filter(user=request.user).first()
            )
            if subscription is None:
                form.add_error(None, "Usuário sem assinatura.")
            else:
                limit = subscription.plan.max_clients
                if settings.DEMO_MODE:
                    limit = min(limit or 100, 100)
                if limit is not None and Client.objects.filter(owner=request.user).count() >= limit:
                    form.add_error(None, "Limite de clientes atingido para seu plano.")
                else:
                    client = form.save(commit=False)
                    client.owner = request.user
                    client.save()
                    messages.success(request, "Cliente cadastrado.")
                    return redirect("cadastro_client")
    return render(request, "cadastro_client.html", {"form": form})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def update_client(request, client_id):
    client = get_object_or_404(Client, pk=client_id, owner=request.user)
    form = ClientForm(request.POST if request.method == "POST" else None, instance=client)
    if form.is_valid():
        Client.objects.filter(pk=client.pk, owner=request.user).update(**form.cleaned_data)
        messages.success(request, "Cliente atualizado.")
        return redirect("list_clients")
    return render(request, "update_client.html", {"form": form})


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def delete_client(request, client_id):
    client = get_object_or_404(Client, pk=client_id, owner=request.user)
    if request.method == "POST":
        client.delete()
        messages.success(request, "Cliente excluído.")
        return redirect("list_clients")
    return render(request, "delete_client.html", {"client": client})


@login_required
@require_safe
def config_client(request):
    subscription = Subscription.objects.select_related("plan").filter(user=request.user).first()
    profile = getattr(request.user, "profile", None)
    return render(
        request,
        "config.html",
        {
            "subscription": subscription,
            "plan": subscription.plan if subscription else None,
            "phone": (profile.phone if profile else None) or "Não informado",
            "status_active": bool(
                subscription and subscription.status.lower() in {"ativo", "active"}
            ),
        },
    )
