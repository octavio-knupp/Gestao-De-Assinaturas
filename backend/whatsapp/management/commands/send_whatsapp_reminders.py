from contextlib import chdir
from tempfile import TemporaryDirectory

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from whatsapp.automation import send_due_reminders


class Command(BaseCommand):
    help = "Envia lembretes de uma conta em uma sessão gráfica com WhatsApp Web conectado."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Identificador da conta de gestão.")

    def handle(self, *args, **options):
        if settings.DEMO_MODE:
            raise CommandError("Envio bloqueado na demonstração.")
        owner = User.objects.filter(username=options["username"]).first()
        if owner is None:
            raise CommandError("Conta não encontrada.")
        try:
            from pywhatkit import sendwhatmsg_instantly
        except ImportError as error:
            raise CommandError(
                "Instale requirements-whatsapp.txt em uma sessão gráfica."
            ) from error

        failures = 0

        def send(phone, message):
            sendwhatmsg_instantly(phone, message, wait_time=30, tab_close=True)

        def on_error(client_id):
            nonlocal failures
            failures += 1
            self.stderr.write(f"Falha ao acionar WhatsApp para cliente #{client_id}.")

        # PyWhatKit writes a local history containing recipient and message text.
        with TemporaryDirectory() as temp, chdir(temp):
            send_due_reminders(owner, send, on_error)
        if failures:
            raise CommandError(f"{failures} lembrete(s) com falha.")
