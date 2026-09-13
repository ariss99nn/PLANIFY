"""
Reemplaza el despacho ASÍNCRONO por evento de Celery (`.delay()`) que hoy
usan `reportes.tasks.generar_reporte` y el envío de `Notificacion`.

Diferencia clave con las otras tareas programadas: estas no corren "una
vez al día", corren cada pocos minutos, procesando lo que se haya
acumulado como PENDIENTE en la base de datos desde la última corrida.
Es, en la práctica, una cola de trabajos respaldada por Postgres en vez
de Redis — y tus modelos (`ReporteGenerado.estado`, `Notificacion.estado`)
ya estaban diseñados exactamente para esto.

Configurar en Render como Cron Job, horario sugerido: cada 1-2 minutos
(*/2 * * * *). Comando: python manage.py procesar_pendientes

Nota sobre latencia: con Celery, un reporte pedido por un usuario se
genera casi al instante. Con este esquema, tarda como máximo el
intervalo del Cron Job (ej. hasta 2 minutos). Para reportes y
notificaciones por email/SMS esa espera es imperceptible en la práctica.

Nota sobre concurrencia: select_for_update(skip_locked=True) evita que,
si en el futuro corres dos instancias del cron a la vez, ambas procesen
el mismo registro dos veces.
"""
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = 'Procesa reportes y notificaciones pendientes (reemplaza el despacho async de Celery).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limite-reportes', type=int, default=20,
            help='Máximo de reportes PENDIENTE a procesar en esta corrida.',
        )
        parser.add_argument(
            '--limite-notificaciones', type=int, default=200,
            help='Máximo de notificaciones PENDIENTE a procesar en esta corrida.',
        )

    def handle(self, *args, **options):
        total_reportes = self._procesar_reportes(options['limite_reportes'])
        resumen_notif = self._procesar_notificaciones(options['limite_notificaciones'])

        self.stdout.write(self.style.SUCCESS(
            f"Reportes procesados: {total_reportes} | "
            f"Notificaciones — enviadas: {resumen_notif['enviadas']}, "
            f"fallidas: {resumen_notif['fallidas']}, "
            f"omitidas: {resumen_notif['omitidas']}"
        ))

    def _procesar_reportes(self, limite: int) -> int:
        from reportes.models.reporte_generado_model import ReporteGenerado
        from reportes.tasks.reportes_tasks import generar_reporte

        procesados = 0
        with transaction.atomic():
            pendientes = list(
                ReporteGenerado.objects
                .select_for_update(skip_locked=True)
                .filter(estado=ReporteGenerado.EstadoReporte.PENDIENTE)
                .order_by('created_at')[:limite]
            )
            # Marcamos PROCESANDO dentro de la misma transacción para que
            # ningún otro proceso concurrente lo tome también.
            ids = [r.pk for r in pendientes]
            if ids:
                ReporteGenerado.objects.filter(pk__in=ids).update(
                    estado=ReporteGenerado.EstadoReporte.PROCESANDO,
                )

        for reporte_id in ids if pendientes else []:
            try:
                generar_reporte(reporte_id)
                procesados += 1
            except Exception as exc:
                self.stderr.write(self.style.ERROR(
                    f'Error generando reporte #{reporte_id}: {exc}'
                ))

        return procesados

    def _procesar_notificaciones(self, limite: int) -> dict:
        from notificaciones.tasks.notificaciones_tasks import despachar_notificaciones_pendientes

        return despachar_notificaciones_pendientes(limite=limite)
