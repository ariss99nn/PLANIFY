"""
Reemplazo del CELERY_BEAT_SCHEDULE['novedades-sobrecarga-docentes'].

Configurar en Render como Cron Job, horario sugerido: 30 6 * * * (6:30am)
Comando: python manage.py detectar_sobrecarga
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Detecta docentes sobrecargados y genera novedades.'

    def handle(self, *args, **options):
        from docentes.tasks.docentes_task import detectar_docentes_sobrecargados

        creadas = detectar_docentes_sobrecargados()
        self.stdout.write(self.style.SUCCESS(f'Novedades de sobrecarga docente creadas: {creadas}.'))
