"""
Reemplazo del CELERY_BEAT_SCHEDULE['avanzar-fichas'] (ver
core/views/cron_view.py — el proyecto no usa Celery Beat en producción).

Configurar en el scheduler externo con horario diario, por ejemplo
0 6 * * * (6am). Comando: python manage.py avanzar_fichas
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        'Avanza automáticamente el trimestre de las fichas activas cuyo '
        'periodo actual ya terminó, y transiciona a etapa Productiva las '
        'que ya cumplieron toda la etapa lectiva.'
    )

    def handle(self, *args, **options):
        from ficha.tasks.ficha_task import avanzar_fichas_automaticamente

        resultado = avanzar_fichas_automaticamente()
        self.stdout.write(self.style.SUCCESS(
            f"Fichas avanzadas de trimestre: {resultado['avanzadas']}. "
            f"Transicionadas a Productiva: {resultado['transicionadas']}. "
            f"Errores: {resultado['errores']}."
        ))
