"""
Reemplazo del CELERY_BEAT_SCHEDULE['novedades-planificacion'].

Configurar en Render como Cron Job, horario sugerido: 0 6 * * * (6am)
Comando: python manage.py generar_novedades_planificacion
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Genera novedades automáticas sobre el estado de la planificación trimestral.'

    def handle(self, *args, **options):
        from planificacion.tasks.planificacion_task import generar_novedades_planificacion

        resultado = generar_novedades_planificacion()
        self.stdout.write(self.style.SUCCESS(f'Novedades de planificación generadas: {resultado}.'))
