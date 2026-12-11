from unittest.mock import Mock

from clients.models import Client
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .automation import send_due_reminders
from .models import WhatsAppAutomation


class WhatsAppTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner")
        self.other = User.objects.create_user("other")
        self.record = self.make_client(self.owner)
        self.make_client(self.other)

    def make_client(self, owner):
        return Client.objects.create(
            owner=owner,
            first_name="Ana",
            last_name="Silva",
            phone="11999991234",
            due_date=timezone.localdate(),
            gender="O",
        )

    def test_toggle_auth_validation_and_scope(self):
        toggle = reverse("toggle_whatsapp_automation")
        status = reverse("get_whatsapp_automation_status")
        self.assertEqual(
            self.client.post(toggle, {}, content_type="application/json").status_code, 302
        )
        self.client.force_login(self.owner)
        for payload in ("{", "[]", '{"active":"false"}'):
            self.assertEqual(
                self.client.post(toggle, payload, content_type="application/json").status_code, 400
            )
        self.assertEqual(
            self.client.post(toggle, {"active": True}, content_type="application/json").json(),
            {"active": True},
        )
        self.assertEqual(self.client.get(status).json(), {"active": True})
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(status).json(), {"active": False})

    def test_reminders_retry_failures_and_skip_other_accounts(self):
        WhatsAppAutomation.objects.create(owner=self.owner, active=True)
        failures = Mock()
        sender = Mock(side_effect=RuntimeError)
        send_due_reminders(self.owner, sender, failures)
        failures.assert_called_once_with(self.record.pk)
        self.record.refresh_from_db()
        self.assertIsNone(self.record.last_whatsapp_sent)
        sender.reset_mock(side_effect=True)
        send_due_reminders(self.owner, sender, failures)
        send_due_reminders(self.owner, sender, failures)
        sender.assert_called_once()
        self.record.refresh_from_db()
        self.assertEqual(self.record.last_whatsapp_sent, timezone.localdate())

    def test_manual_requires_post_and_client_ownership(self):
        endpoint = reverse("send_whatsapp_client", args=[self.record.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(endpoint).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(endpoint).status_code, 405)
        self.assertTrue(
            self.client.post(endpoint).url.startswith("https://wa.me/5511999991234?text=")
        )
