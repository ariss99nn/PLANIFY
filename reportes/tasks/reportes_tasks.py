# reportes/tasks/reportes_tasks.py
import logging

from django.core.files.base import ContentFile

logger = logging.getLogger(__name__)

# Retención en días para reportes generados (PDF/Excel) antes de purgarse.
RETENCION_DIAS_REPORTES = 90


def generar_reporte(reporte_id: int):
    """
    Genera PDF y Excel para un ReporteGenerado ya creado en BD.
    El registro se crea en la vista (estado=PENDIENTE); esta función se
    invoca directamente y de forma síncrona desde ahí (sin Celery/broker,
    siguiendo el patrón del resto del proyecto: cron externo + comandos de
    management para todo lo periódico, y llamada directa para lo que se
    dispara bajo demanda dentro del propio request).
    """
    from reportes.models.reporte_generado_model import ReporteGenerado
    from reportes.services.reporte_factory import ReporteFactory

    try:
        reporte = ReporteGenerado.objects.get(pk=reporte_id)
    except ReporteGenerado.DoesNotExist:
        return

    reporte.estado = ReporteGenerado.EstadoReporte.PROCESANDO
    reporte.save(update_fields=['estado', 'updated_at'])

    try:
        generador = ReporteFactory.crear(reporte.tipo, reporte.filtros)

        pdf_bytes = generador.generar_pdf()
        excel_bytes = generador.generar_excel()

        nombre_base = f"{reporte.tipo.lower()}_{reporte.pk}"
        reporte.archivo_pdf.save(
            f"{nombre_base}.pdf", ContentFile(pdf_bytes), save=False,
        )
        reporte.archivo_excel.save(
            f"{nombre_base}.xlsx", ContentFile(excel_bytes), save=False,
        )
        reporte.estado = ReporteGenerado.EstadoReporte.LISTO
        reporte.error_mensaje = ''
        reporte.save(update_fields=[
            'estado', 'archivo_pdf', 'archivo_excel',
            'error_mensaje', 'updated_at',
        ])
    except Exception as exc:
        reporte.estado = ReporteGenerado.EstadoReporte.ERROR
        reporte.error_mensaje = str(exc)
        reporte.save(update_fields=['estado', 'error_mensaje', 'updated_at'])


def limpiar_reportes_antiguos():
    """
    Purga archivos (PDF/Excel) de reportes con más de
    RETENCION_DIAS_REPORTES días de antigüedad y elimina el registro.

    Esta tarea estaba referenciada en CELERY_BEAT_SCHEDULE
    ('reportes.tasks.limpiar_reportes_antiguos') pero nunca se había
    implementado — si Celery Beat llegara a correr, esa entrada fallaba
    porque la tarea no existía. Ahora sí existe y además es invocable
    directamente (sin broker) desde un management command / Cron Job.
    """
    from django.utils import timezone
    from datetime import timedelta

    from reportes.models.reporte_generado_model import ReporteGenerado

    limite = timezone.now() - timedelta(days=RETENCION_DIAS_REPORTES)
    antiguos = ReporteGenerado.objects.filter(created_at__lt=limite)

    total = antiguos.count()
    eliminados = 0

    for reporte in antiguos.iterator():
        try:
            if reporte.archivo_pdf:
                reporte.archivo_pdf.delete(save=False)
            if reporte.archivo_excel:
                reporte.archivo_excel.delete(save=False)
            reporte.delete()
            eliminados += 1
        except Exception as exc:
            logger.error('No se pudo purgar reporte #%s: %s', reporte.pk, exc)

    logger.info(
        'Limpieza de reportes: %d/%d eliminados (retención: %d días).',
        eliminados, total, RETENCION_DIAS_REPORTES,
    )
    return eliminados