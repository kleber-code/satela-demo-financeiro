"""Reset diário da demonstração: apaga sessões vencidas e recria os dados (seed_demo --reset).

Uso: python manage.py reset_diario             # roda uma vez, agora
     python manage.py reset_diario --agendar   # fica no ar e roda todo dia às 04:00 (processo `cron` do Procfile)

Só age com DEMO_MODE=1. Rode uma única réplica do processo `cron`.
"""
import logging
import signal
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import close_old_connections, transaction


FUSO = ZoneInfo("America/Sao_Paulo")
HORA = 4
log = logging.getLogger(__name__)


def proxima_execucao(agora):
    """Próximas 04:00 de São Paulo depois de `agora` (datetime com fuso)."""
    local = agora.astimezone(FUSO)
    alvo = local.replace(hour=HORA, minute=0, second=0, microsecond=0)
    return alvo if alvo > local else alvo + timedelta(days=1)


class Command(BaseCommand):
    help = "Limpa sessões vencidas e recria os dados da demonstração (só com DEMO_MODE=1)."

    def add_arguments(self, parser):
        parser.add_argument("--agendar", action="store_true", help="Fica no ar e roda todo dia às 04:00 (São Paulo).")

    def handle(self, *args, **opts):
        if not opts["agendar"]:
            self.resetar()
            return
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # a troca de versão encerra o processo na hora
        while True:
            alvo = proxima_execucao(datetime.now(FUSO))
            self.avisar(f"reset_diario agendado: próxima execução em {alvo:%d/%m/%Y %H:%M} (America/Sao_Paulo).")
            while (falta := (alvo - datetime.now(FUSO)).total_seconds()) > 0:
                time.sleep(min(falta, 60))
            close_old_connections()
            try:
                self.resetar()
            except Exception:  # uma noite com erro não pode parar as próximas
                log.exception("reset_diario falhou")
            close_old_connections()

    def resetar(self):
        if not settings.DEMO_MODE:
            self.avisar("DEMO_MODE desligado: nada foi apagado.")
            return
        call_command("clearsessions")
        with transaction.atomic():  # se o seed falhar, os dados de antes continuam
            call_command("seed_demo", reset=True, stdout=self.stdout)
        self.avisar(f"reset_diario concluído em {datetime.now(FUSO):%d/%m/%Y %H:%M}.")

    def avisar(self, texto):
        self.stdout.write(texto)
        self.stdout.flush()
