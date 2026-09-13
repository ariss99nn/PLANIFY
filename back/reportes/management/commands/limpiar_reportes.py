"""
Reemplazo del CELERY_BEAT_SCHEDULE['limpiar-reportes'].

Configurar en Render como Cron Job, horario sugerido: 0 3 * * * (3am)
Comando: python manage.py limpiar_reportes
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Purga reportes (PDF/Excel) antiguos según la política de retención.'

    def handle(self, *args, **options):
        from reportes.tasks.reportes_tasks import limpiar_reportes_antiguos

        eliminados = limpiar_reportes_antiguos()
        self.stdout.write(self.style.SUCCESS(f'Reportes eliminados: {eliminados}.'))
