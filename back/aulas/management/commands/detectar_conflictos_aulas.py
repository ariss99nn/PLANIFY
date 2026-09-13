"""
Reemplazo del CELERY_BEAT_SCHEDULE['novedades-aulas-conflicto'].

Configurar en Render como Cron Job, horario sugerido: 0 7 * * * (7am)
Comando: python manage.py detectar_conflictos_aulas
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Detecta aulas en mantenimiento con bloques de horario asignados y genera novedades.'

    def handle(self, *args, **options):
        from aulas.tasks.aulas_task import detectar_aulas_con_conflicto

        creadas = detectar_aulas_con_conflicto()
        self.stdout.write(self.style.SUCCESS(f'Novedades de conflicto de aulas creadas: {creadas}.'))
