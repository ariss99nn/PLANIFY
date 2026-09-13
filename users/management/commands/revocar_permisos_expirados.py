"""
Reemplazo del CELERY_BEAT_SCHEDULE['revocar-permisos'] (ver
core/views/cron_view.py — el proyecto no usa Celery Beat en producción).

Configurar en el scheduler externo (GitHub Actions / cron-job.org) con
una frecuencia razonable, por ejemplo cada hora: 0 * * * *
Comando: python manage.py revocar_permisos_expirados
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        'Revoca automáticamente las asignaciones de permisos temporales '
        'que ya vencieron (fecha_expiracion en el pasado).'
    )

    def handle(self, *args, **options):
        from users.tasks.permisos_task import revocar_permisos_expirados

        resultado = revocar_permisos_expirados()
        self.stdout.write(self.style.SUCCESS(
            f"Permisos revocados: {resultado['revocadas']}. "
            f"Errores: {resultado['errores']}."
        ))
