import logging
from uuid import uuid4

import stripe
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe
from plans.models import Plan
from subscriptions.models import Subscription

from .models import Payment
from .services import confirm_payment

logger = logging.getLogger(__name__)


@login_required
@require_safe
def pagamentos(request):
    history = (
        Payment.objects.filter(subscription__user=request.user).order_by("-payment_date")
        if settings.DEMO_MODE
        else None
    )
    return render(
        request, "pagamentos.html", {"plans": Plan.objects.order_by("price"), "history": history}
    )


@login_required
@require_POST
def create_checkout_session(request):
    def error(message, status):
        return render(
            request,
            "pagamentos.html",
            {
                "plans": Plan.objects.order_by("price"),
                "checkout_error": message,
            },
            status=status,
        )

    if not settings.DEMO_MODE and (
        not settings.STRIPE_SECRET_KEY or not settings.STRIPE_WEBHOOK_SECRET
    ):
        return error("Checkout indisponível no momento.", 503)

    selection = request.POST.get("plan", "").strip()
    if selection.isascii() and selection.isdigit() and len(selection) <= 9:
        plan = Plan.objects.filter(pk=int(selection)).first()
    else:
        plan = Plan.objects.filter(name__iexact=selection[:100]).first()
    if plan is None or plan.price <= 0:
        return error("Selecione um plano válido.", 400)

    subscription = Subscription.objects.filter(user=request.user).first()
    if subscription is None:
        return error("Assinatura indisponível para esta conta.", 409)

    if settings.DEMO_MODE:
        with transaction.atomic():
            if subscription.payment_set.count() >= 30:
                return error("Limite de simulações atingido. Reinicie a demonstração.", 429)
            token = f"demo-{uuid4().hex}"
            Payment.objects.create(
                subscription=subscription,
                plan=plan,
                amount=plan.price,
                payment_method="demo",
                stripe_checkout_session_id=token,
            )
            confirm_payment(
                {
                    "id": token,
                    "currency": "brl",
                    "amount_total": int(plan.price * 100),
                    "payment_intent": token,
                }
            )
        return redirect(reverse("payment_success") + "?session_id=" + token)

    try:
        session = stripe.checkout.Session.create(
            api_key=settings.STRIPE_SECRET_KEY,
            payment_method_types=["card"],
            mode="payment",
            line_items=[
                {
                    "price_data": {
                        "currency": "brl",
                        "product_data": {"name": f"Plano {plan.name}"},
                        "unit_amount": int(plan.price * 100),
                    },
                    "quantity": 1,
                }
            ],
            metadata={"application": "gestao-assinaturas"},
            success_url=request.build_absolute_uri(reverse("payment_success"))
            + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=request.build_absolute_uri(reverse("payment_cancel")),
        )
    except stripe.StripeError:
        logger.warning("Falha ao iniciar checkout Stripe")
        return error("Não foi possível abrir o checkout. Tente novamente.", 502)

    Payment.objects.create(
        subscription=subscription,
        plan=plan,
        amount=plan.price,
        stripe_checkout_session_id=session.id,
    )
    return redirect(session.url)


@csrf_exempt
@require_POST
def stripe_webhook(request):
    if settings.DEMO_MODE:
        raise Http404
    if not settings.STRIPE_WEBHOOK_SECRET:
        return HttpResponse(status=503)
    try:
        event = stripe.Webhook.construct_event(
            request.body,
            request.headers.get("Stripe-Signature", ""),
            settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] in {
        "checkout.session.completed",
        "checkout.session.async_payment_succeeded",
    }:
        session = event["data"]["object"]
        if session.get("payment_status") == "paid":
            result = confirm_payment(session)
            if (
                result == "missing"
                and session.get("metadata", {}).get("application") == "gestao-assinaturas"
            ):
                return HttpResponse(status=503)
            if result == "invalid":
                return JsonResponse({"error": "Pagamento incompatível."}, status=400)
    return HttpResponse(status=204)


@login_required
@require_safe
def payment_success(request):
    payment = Payment.objects.filter(
        subscription__user=request.user,
        stripe_checkout_session_id=request.GET.get("session_id", ""),
    ).first()
    if payment is None:
        raise Http404
    return render(request, "payment_success.html", {"confirmed": payment.status == "paid"})


@login_required
@require_safe
def payment_cancel(request):
    return render(request, "payment_cancel.html")
