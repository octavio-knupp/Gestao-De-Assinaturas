from datetime import timedelta
from unittest.mock import Mock, patch

from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.management import CommandError, call_command
from django.test import Client as Browser
from django.test import TestCase, override_settings
from django.utils import timezone
from payments.models import Payment
from whatsapp.automation import send_due_reminders

from .models import Client


@override_settings(DEMO_MODE=True)
class DemoTests(TestCase):
    def start(self, browser):
        self.assertRedirects(browser.post("/demo/"), "/dashboard/")
        return User.objects.get(pk=browser.session["_auth_user_id"])

    def test_private_visits(self):
        self.assertContains(self.client.get("/login/"), "Acessar demonstração")
        self.assertEqual(self.client.post("/create/").status_code, 404)
        a = self.start(self.client)
        other = Browser()
        b = self.start(other)
        self.assertNotEqual(a, b)
        self.assertEqual(a.client_set.count(), 20)
        self.assertEqual(a.subscription.payment_set.count(), 3)
        item = a.client_set.first()
        for path in ("clients/update", "clients/delete", "whatsapp/send"):
            self.assertEqual(other.post(f"/{path}/{item.pk}/").status_code, 404)
        self.client.post(f"/clients/delete/{item.pk}/")
        self.assertEqual(a.client_set.count(), 19)
        self.assertRedirects(self.client.post("/demo/reset/"), "/dashboard/")
        self.assertEqual(a.client_set.count(), 20)
        self.assertFalse(Client.objects.filter(pk=item.pk).exists())
        self.assertEqual(b.client_set.count(), 20)

    @override_settings(STRIPE_SECRET_KEY="dummy", STRIPE_WEBHOOK_SECRET="dummy")
    @patch("payments.views.stripe.checkout.Session.create")
    @patch("payments.views.stripe.Webhook.construct_event")
    @patch("whatsapp.views.conversation_url")
    def test_no_external_calls(self, url, event, checkout):
        user = self.start(self.client)
        response = self.client.post(
            "/payments/create-checkout-session/", {"plan": "Gold"}, follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(user.subscription.plan.name, "Gold")
        self.assertEqual(self.client.post("/payments/webhook/").status_code, 404)
        item = user.client_set.order_by("due_date").first()
        self.assertContains(
            self.client.post(f"/whatsapp/send/{item.pk}/", follow=True), "Simulação"
        )
        self.client.post(
            "/whatsapp/toggle-whatsapp-automation/",
            {"active": True},
            content_type="application/json",
        )
        send = Mock()
        send_due_reminders(user, send, Mock())
        with self.assertRaises(CommandError):
            call_command("send_whatsapp_reminders", username=user.username)
        for mock in (send, url, event, checkout):
            mock.assert_not_called()

    def test_management_and_limits(self):
        user = self.start(self.client)
        data = dict(
            first_name="Teste",
            last_name="Demo",
            phone="12345678901",
            gender="O",
            monthly_fee="25.50",
            due_date="2020-01-01",
        )
        self.assertRedirects(self.client.post("/clients/cadastro/", data), "/clients/cadastro/")
        item = user.client_set.get(first_name="Teste")
        self.assertEqual(item.phone, "00000000000")
        data["first_name"] = "Exemplo"
        self.assertRedirects(self.client.post(f"/clients/update/{item.pk}/", data), "/clients/")
        response = self.client.get("/clients/?pesquisa=Exemplo&status=vencido")
        self.assertEqual(response.context["clients_status"].paginator.count, 1)
        self.assertContains(self.client.get("/payments/pagamentos/"), "Pagamentos simulados")
        self.assertContains(self.client.get("/config/"), "Reiniciar demonstração")
        with patch("clients.demo.MAX_VISITS", 1):
            self.assertEqual(Browser().post("/demo/").status_code, 429)
        plan = user.subscription.plan
        plan.max_clients = 21
        plan.save()
        self.assertContains(self.client.post("/clients/cadastro/", data), "Limite de clientes")
        self.assertEqual(user.client_set.count(), 21)

    @override_settings(DEMO_MODE=False)
    def test_disabled(self):
        self.assertNotContains(self.client.get("/login/"), "Acessar demonstração")
        self.assertEqual(self.client.post("/demo/").status_code, 404)
        self.assertFalse(User.objects.exists())

    @override_settings(PYTHONANYWHERE=False)
    def test_throttle(self):
        with patch("clients.demo.MAX_STARTS", 1):
            self.start(self.client)
            self.assertEqual(Browser().post("/demo/", HTTP_X_REAL_IP="192.0.2.1").status_code, 429)
            with override_settings(PYTHONANYWHERE=True):
                self.assertEqual(
                    Browser().post("/demo/", HTTP_X_REAL_IP="192.0.2.2").status_code, 302
                )
                self.assertEqual(
                    Browser().post("/demo/", HTTP_X_REAL_IP="192.0.2.2").status_code, 429
                )
            with patch(
                "django.utils.timezone.now", return_value=timezone.now() + timedelta(minutes=11)
            ):
                self.start(Browser())

    def test_visitor_boundaries(self):
        csrf = Browser(enforce_csrf_checks=True)
        self.assertEqual(csrf.post("/demo/").status_code, 403)
        self.start(self.client)
        other = Browser()
        self.start(other)
        self.assertContains(self.client.get("/dashboard/"), "<strong>5</strong>", html=True)
        result = self.client.post("/payments/create-checkout-session/", {"plan": "Gold"})
        self.assertEqual(other.get(result.url).status_code, 404)
        self.assertEqual(other.get("/payments/pagamentos/").context["history"].count(), 3)
        self.assertNotContains(
            self.client.get("/clients/", {"pesquisa": "<b>Teste</b>"}), "<b>Teste</b>"
        )
        self.assertEqual(self.client.get("/demo/reset/").status_code, 405)
        self.assertEqual(self.client.get("/payments/create-checkout-session/").status_code, 405)

    def test_expiry(self):
        user = self.start(self.client)
        deadline = user.date_joined + timedelta(hours=1)
        self.client.post("/demo/reset/")
        self.assertEqual(Session.objects.get().expire_date, deadline)
        with patch("django.utils.timezone.now", return_value=deadline + timedelta(seconds=1)):
            self.assertEqual(self.client.get("/dashboard/").status_code, 302)
            self.start(Browser())
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        self.assertEqual(Payment.objects.count(), 3)
        self.assertEqual(Session.objects.count(), 1)
