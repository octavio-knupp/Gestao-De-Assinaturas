import hashlib
import hmac
import json
import time
from datetime import timedelta
from unittest.mock import patch

import stripe
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from plans.models import Plan
from subscriptions.models import Subscription

from .models import Payment

TEST_SIGNING_KEY = "fixture-stripe-signing-key"


@override_settings(
    STRIPE_SECRET_KEY="fixture-stripe-api-key", STRIPE_WEBHOOK_SECRET=TEST_SIGNING_KEY
)
class PaymentTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner")
        self.plan = Plan.objects.get(name="Gold")
        self.subscription = Subscription.objects.create(
            user=self.owner,
            plan=Plan.objects.get(name="Bronze"),
        )
        self.client.force_login(self.owner)

    def test_checkout_leaves_existing_subscription_intact(self):
        with patch("payments.views.stripe.checkout.Session.create") as create:
            create.return_value.id = "cs_fixture"
            create.return_value.url = "https://checkout.stripe.com/example"
            response = self.client.post(reverse("create_checkout_session"), {"plan": self.plan.pk})
        self.assertRedirects(response, create.return_value.url, fetch_redirect_response=False)
        self.assertEqual(
            create.call_args.kwargs["line_items"][0]["price_data"]["unit_amount"], 7990
        )
        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.plan.name, "Bronze")
        self.assertEqual(self.subscription.status, "active")
        self.assertEqual(Payment.objects.get().plan, self.plan)
        self.assertContains(
            self.client.get(
                reverse("payment_success"),
                {
                    "session_id": "cs_fixture",
                },
            ),
            "Aguardando confirmação",
        )

    def test_provider_error_leaves_no_payment(self):
        with patch("payments.views.stripe.checkout.Session.create", side_effect=stripe.StripeError):
            response = self.client.post(reverse("create_checkout_session"), {"plan": self.plan.pk})
        self.assertEqual(response.status_code, 502)
        self.assertFalse(Payment.objects.exists())

    def webhook(self, signature_valid=True, **data):
        payload = json.dumps(
            {
                "id": "evt_fixture",
                "object": "event",
                "type": "checkout.session.completed",
                "data": {
                    "object": {
                        "id": "cs_fixture",
                        "object": "checkout.session",
                        "payment_status": "paid",
                        "currency": "brl",
                        "amount_total": 7990,
                        "payment_intent": "pi_fixture",
                        **data,
                    }
                },
            }
        )
        timestamp = int(time.time())
        key = TEST_SIGNING_KEY if signature_valid else "wrong-fixture-key"
        signature = hmac.new(
            key.encode(), f"{timestamp}.{payload}".encode(), hashlib.sha256
        ).hexdigest()
        return self.client.post(
            reverse("stripe_webhook"),
            payload,
            content_type="application/json",
            headers={"Stripe-Signature": f"t={timestamp},v1={signature}"},
        )

    def test_signed_payment_is_idempotent_and_private(self):
        payment = Payment.objects.create(
            subscription=self.subscription,
            plan=self.plan,
            amount=self.plan.price,
            stripe_checkout_session_id="cs_fixture",
        )
        self.assertEqual(self.webhook(signature_valid=False).status_code, 400)
        self.assertEqual(self.webhook(amount_total=1).status_code, 400)
        self.assertEqual(self.webhook(payment_status="unpaid").status_code, 204)
        payment.refresh_from_db()
        self.assertEqual(payment.status, "pending")
        self.assertEqual(self.webhook().status_code, 204)
        self.subscription.refresh_from_db()
        payment.refresh_from_db()
        self.assertEqual(payment.status, "paid")
        self.assertEqual(self.subscription.plan, self.plan)
        self.assertEqual(self.subscription.next_due_date, timezone.localdate() + timedelta(days=30))
        original_due_date = timezone.localdate() + timedelta(days=35)
        Subscription.objects.filter(pk=self.subscription.pk).update(next_due_date=original_due_date)
        self.assertEqual(self.webhook().status_code, 204)
        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.next_due_date, original_due_date)
        endpoint = reverse("payment_success") + "?session_id=cs_fixture"
        self.assertContains(self.client.get(endpoint), "Pagamento aprovado")
        self.client.force_login(User.objects.create_user("other"))
        self.assertEqual(self.client.get(endpoint).status_code, 404)

    def test_webhook_retries_when_local_payment_is_not_yet_visible(self):
        self.assertEqual(
            self.webhook(metadata={"application": "gestao-assinaturas"}).status_code, 503
        )
        self.assertEqual(self.webhook().status_code, 204)
