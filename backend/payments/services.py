from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from subscriptions.models import Subscription

from .models import Payment


@transaction.atomic
def confirm_payment(session):
    payment = (
        Payment.objects.select_for_update()
        .filter(
            stripe_checkout_session_id=session["id"],
        )
        .first()
    )
    if payment is None:
        return "missing"
    if (
        session.get("currency") != "brl"
        or session.get("amount_total") != int(payment.amount * 100)
        or not session.get("payment_intent")
    ):
        return "invalid"
    # The conditional write also guards against duplicate delivery on SQLite.
    updated = Payment.objects.filter(pk=payment.pk, status="pending").update(
        status="paid",
        stripe_payment_intent_id=session["payment_intent"],
    )
    if updated:
        changes = {
            "status": "active",
            "next_due_date": timezone.localdate() + timedelta(days=30),
        }
        # Legacy pending payments predate the plan snapshot.
        if payment.plan_id:
            changes["plan_id"] = payment.plan_id
        Subscription.objects.filter(pk=payment.subscription_id).update(**changes)
    return "accepted"
