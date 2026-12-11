from datetime import timedelta

from django.contrib.auth.models import User
from django.test import Client as Browser
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from plans.models import Plan
from subscriptions.models import Subscription

from .models import Client


class AccountTests(TestCase):
    def test_registration_and_login(self):
        response = self.client.post(
            reverse("create_client"),
            {
                "first_name": "Ana",
                "last_name": "Silva",
                "email": "ANA@example.com",
                "phone": "(11) 99999-1234",
                "password": "Vela-Chuva-48!lua",
                "confirm_password": "Vela-Chuva-48!lua",
            },
        )
        self.assertRedirects(response, reverse("login_client"))
        user = User.objects.get(username="ana@example.com")
        self.assertTrue(user.check_password("Vela-Chuva-48!lua"))
        self.assertEqual(user.subscription.plan.name, "Bronze")
        self.assertEqual(user.profile.phone, "(11) 99999-1234")
        self.assertRedirects(
            self.client.post(
                reverse("login_client"),
                {
                    "email": "ANA@example.com",
                    "password": "Vela-Chuva-48!lua",
                },
            ),
            reverse("dashboard_client"),
        )

    def test_invalid_registration_does_not_create_account(self):
        response = self.client.post(reverse("create_client"), {"email": "invalid"})
        self.assertTrue(response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_logout_requires_post_and_csrf(self):
        browser = Browser(enforce_csrf_checks=True)
        browser.force_login(User.objects.create_user("owner"))
        endpoint = reverse("logout_client")
        self.assertEqual(browser.get(endpoint).status_code, 405)
        self.assertEqual(browser.post(endpoint).status_code, 403)
        browser.get(reverse("home_client"))
        self.assertRedirects(
            browser.post(
                endpoint,
                {
                    "csrfmiddlewaretoken": browser.cookies["csrftoken"].value,
                },
            ),
            reverse("login_client"),
        )


class ClientTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner")
        self.other = User.objects.create_user("other")
        self.plan = Plan.objects.get(name="Bronze")
        Subscription.objects.create(user=self.owner, plan=self.plan)
        self.today = timezone.localdate()
        self.data = {
            "first_name": "Cliente",
            "last_name": "Demonstração",
            "phone": "11999991234",
            "gender": "O",
            "due_date": self.today.isoformat(),
            "monthly_fee": "15.50",
        }
        self.client.force_login(self.owner)

    def test_crud_validation_capacity_and_isolation(self):
        create_url = reverse("cadastro_client")
        invalid = self.client.post(
            create_url, {**self.data, "monthly_fee": "-10", "due_date": "invalid"}
        )
        self.assertEqual(set(invalid.context["form"].errors), {"monthly_fee", "due_date"})
        self.assertFalse(Client.objects.exists())
        self.plan.max_clients = 1
        self.plan.save(update_fields=["max_clients"])
        self.assertRedirects(self.client.post(create_url, self.data), create_url)
        record = Client.objects.get()
        self.assertEqual(record.owner, self.owner)
        self.assertTrue(self.client.post(create_url, self.data).context["form"].non_field_errors())
        update_url = reverse("update_client", args=[record.pk])
        delete_url = reverse("delete_client", args=[record.pk])
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(update_url, self.data).status_code, 404)
        self.assertEqual(self.client.post(delete_url).status_code, 404)
        self.client.force_login(self.owner)
        self.assertRedirects(
            self.client.post(
                update_url,
                {
                    **self.data,
                    "first_name": "Atualizado",
                },
            ),
            reverse("list_clients"),
        )
        record.refresh_from_db()
        self.assertEqual(record.first_name, "Atualizado")
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertRedirects(self.client.post(delete_url), reverse("list_clients"))
        self.assertFalse(Client.objects.exists())

    def test_report_and_list_scope_and_pagination(self):
        Client.objects.bulk_create(
            [Client(owner=self.owner, **{**self.data, "due_date": self.today}) for _ in range(16)]
        )
        Client.objects.create(owner=self.other, **self.data)
        Client.objects.create(
            owner=self.owner, **{**self.data, "due_date": self.today - timedelta(days=1)}
        )
        response = self.client.get(reverse("list_clients"), {"status": "vence_hoje", "page": 2})
        page = response.context["clients_status"]
        self.assertEqual(page.paginator.count, 16)
        self.assertEqual(len(page), 1)
        dashboard = self.client.get(reverse("dashboard_client"))
        self.assertEqual(dashboard.context["total_clients"], 17)
        self.assertEqual(dashboard.context["clients_vence_hoje"], 16)
        self.assertEqual(dashboard.context["clients_vencido"], 1)
        self.assertEqual(dashboard.context["valor_vencido"], 15.50)
