from django.db import models


class WhatsAppAutomation(models.Model):
    owner = models.OneToOneField(
        "auth.User",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="whatsapp_automation",
    )

    active = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):

        return f"Automação ativa: {self.active}"
