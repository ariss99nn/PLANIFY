"""
Reemplazo del CELERY_BEAT_SCHEDULE['snapshot-diario'] para entornos sin
worker de Celery (ej. Render con un solo Web Service).

Configurar en Render como Cron Job, horario sugerido: 0 2 * * * (2am)
Comando: python manage.py generar_snapshot
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Genera el snapshot diario de analítica (equivalente a analitica.tasks.generar_snapshot_diario).'

    def handle(self, *args, **options):
        from analitica.tasks.analitica_task import generar_snapshot_diario

        # Los @shared_task de Celery son funciones normales de Python:
        # llamarlas directo (sin .delay()) las ejecuta en el proceso actual,
        # sin necesitar broker ni worker.
        snapshot_id = generar_snapshot_diario()

        if snapshot_id:
            self.stdout.write(self.style.SUCCESS(f'Snapshot generado (id={snapshot_id}).'))
        else:
            self.stdout.write(self.style.WARNING('Snapshot omitido (ya existía uno para hoy).'))
